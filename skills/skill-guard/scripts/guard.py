#!/usr/bin/env python3
"""SkillSpector security gate wrapper for installing and authoring agent skills.

Subcommands:
  doctor         Verify skillspector CLI and detect LLM provider readiness.
  ensure         Install SkillSpector if missing/broken, or upgrade to latest.
  check-install  Pre-install security scan for external skills (hybrid LLM + static fallback).
  check-local    Fast static security scan for a local skill under development.
  check-repo     Batch scan all or git-changed skills in a skills collection.

Exit codes (gate commands):
  0  PASS  - SAFE, score <= 50, complete analysis, zero active findings
  1  WARN  - No CRITICAL/HIGH and score <= 50, but MEDIUM/LOW findings, CAUTION, or incomplete
  2  BLOCK - CRITICAL/HIGH findings, score > 50, DO_NOT_INSTALL, or execution failure
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCORE_BLOCK_THRESHOLD = 50
BLOCK_SEVERITIES = {"CRITICAL", "HIGH"}
BASELINE_FILENAME = ".skillspector-baseline.yaml"

# Provider env var names checked for presence only (values are never printed).
PROVIDER_ENV_HINTS: list[tuple[str, tuple[str, ...]]] = [
    ("openai", ("OPENAI_API_KEY",)),
    ("anthropic", ("ANTHROPIC_API_KEY",)),
    ("nv_build", ("NVIDIA_INFERENCE_KEY",)),
    ("minimax", ("MINIMAX_API_KEY",)),
    ("azure_openai", ("AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT")),
    ("anthropic_proxy", ("ANTHROPIC_PROXY_API_KEY", "ANTHROPIC_PROXY_ENDPOINT_URL")),
    ("openai_compatible", ("SKILLSPECTOR_COMPAT_API_KEY", "SKILLSPECTOR_COMPAT_BASE_URL")),
    ("gemini", ("GOOGLE_CLOUD_PROJECT",)),
]

SHORTHAND_RE = re.compile(
    r"^(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)(?:@(?P<skill>[A-Za-z0-9_.-]+))?$"
)
GITHUB_TREE_RE = re.compile(
    r"^https://github\.com/(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+)"
    r"/tree/(?P<ref>[^/]+)/(?P<subpath>.+?)/?$"
)
GITHUB_REPO_RE = re.compile(
    r"^https://github\.com/(?P<owner>[A-Za-z0-9_.-]+)/(?P<repo>[A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)
FRONTMATTER_NAME_RE = re.compile(r"^name:\s*['\"]?([^'\"\n#]+?)['\"]?\s*$", re.MULTILINE)


def run_cmd(
    argv: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int = 300,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )


def detect_llm_provider(explicit_provider: str | None = None) -> tuple[str | None, str]:
    """Detect whether an LLM provider is configured for SkillSpector."""
    if explicit_provider:
        return explicit_provider, f"cli:--provider={explicit_provider}"

    configured = os.environ.get("SKILLSPECTOR_PROVIDER", "").strip()
    if configured:
        return configured, f"env:SKILLSPECTOR_PROVIDER={configured}"

    for provider, required_vars in PROVIDER_ENV_HINTS:
        if all(bool(os.environ.get(var, "").strip()) for var in required_vars):
            return provider, f"env:{'+'.join(required_vars)}"

    return None, "none"


def find_skillspector_binary() -> str | None:
    binary = shutil.which("skillspector")
    if binary:
        return binary
    fallback = Path.home() / ".local" / "bin" / "skillspector"
    if fallback.is_file() and os.access(fallback, os.X_OK):
        return str(fallback)
    return None


def check_skillspector_binary() -> tuple[bool, str, str | None]:
    binary = find_skillspector_binary()
    if not binary:
        return False, "skillspector not found in PATH", None
    try:
        res = run_cmd([binary, "--version"], timeout=15)
    except OSError as exc:
        return False, f"failed to run skillspector: {exc}", binary
    except subprocess.TimeoutExpired:
        return False, "skillspector --version timed out", binary

    if res.returncode != 0:
        detail = (res.stderr or res.stdout).strip() or f"exit {res.returncode}"
        return False, detail, binary

    version = (res.stdout or res.stderr).strip()
    return True, version, binary


def ensure_skillspector(*, skip_update: bool = False) -> tuple[bool, dict[str, Any]]:
    """Ensure skillspector is installed and up to date before running scans."""
    ok, detail, binary = check_skillspector_binary()
    uv_bin = shutil.which("uv")
    pipx_bin = shutil.which("pipx")

    if not ok:
        if uv_bin:
            res = run_cmd(
                [uv_bin, "tool", "install", "--force", "--python", "3.13", "skillspector"],
                timeout=300,
            )
            installer = "uv"
        elif pipx_bin:
            res = run_cmd(
                [pipx_bin, "install", "--force", "--python", "python3.13", "skillspector"],
                timeout=300,
            )
            installer = "pipx"
        else:
            return False, {
                "binary": binary,
                "version": None,
                "action": "install_failed",
                "detail": (
                    f"skillspector unavailable ({detail}) and neither uv nor pipx is installed"
                ),
            }

        ok_after, detail_after, binary_after = check_skillspector_binary()
        if res.returncode != 0 or not ok_after:
            err = (res.stderr or res.stdout).strip()[:400] or detail_after
            return False, {
                "binary": binary_after,
                "version": None,
                "action": "install_failed",
                "detail": f"{installer} install failed: {err}",
            }
        return True, {
            "binary": binary_after,
            "version": detail_after,
            "action": "installed",
            "detail": f"installed via {installer} ({detail_after})",
        }

    if skip_update:
        return True, {
            "binary": binary,
            "version": detail,
            "action": "skipped",
            "detail": f"update skipped ({detail})",
        }

    if uv_bin:
        try:
            res = run_cmd([uv_bin, "tool", "upgrade", "skillspector"], timeout=180)
            combined = f"{res.stdout}\n{res.stderr}".strip()
            if res.returncode == 0:
                if "nothing to upgrade" in combined.lower():
                    return True, {
                        "binary": binary,
                        "version": detail,
                        "action": "up_to_date",
                        "detail": f"already latest ({detail})",
                    }
                ok_after, detail_after, binary_after = check_skillspector_binary()
                if ok_after:
                    return True, {
                        "binary": binary_after,
                        "version": detail_after,
                        "action": "upgraded",
                        "detail": f"upgraded via uv ({detail} -> {detail_after})",
                    }
                return False, {
                    "binary": binary_after,
                    "version": None,
                    "action": "upgrade_broken",
                    "detail": f"skillspector broken after upgrade: {detail_after}",
                }
            update_err = combined[:300]
        except (OSError, subprocess.TimeoutExpired) as exc:
            update_err = str(exc)
    elif pipx_bin:
        try:
            res = run_cmd([pipx_bin, "upgrade", "skillspector"], timeout=180)
            combined = f"{res.stdout}\n{res.stderr}".strip()
            if res.returncode == 0:
                ok_after, detail_after, binary_after = check_skillspector_binary()
                if ok_after:
                    action = "up_to_date" if detail_after == detail else "upgraded"
                    return True, {
                        "binary": binary_after,
                        "version": detail_after,
                        "action": action,
                        "detail": f"{action} via pipx ({detail_after})",
                    }
            update_err = combined[:300]
        except (OSError, subprocess.TimeoutExpired) as exc:
            update_err = str(exc)
    else:
        update_err = "neither uv nor pipx found for auto-upgrade"

    return True, {
        "binary": binary,
        "version": detail,
        "action": "update_skipped_using_existing",
        "detail": f"auto-upgrade failed ({update_err}); using existing {detail}",
    }


def extract_json_payload(stdout: str) -> dict[str, Any]:
    text = stdout.strip()
    if not text:
        raise ValueError("empty stdout from skillspector")
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        brace = text.find("{")
        if brace == -1:
            raise
        parsed = json.loads(text[brace:])
    if not isinstance(parsed, dict):
        raise ValueError("expected JSON object from skillspector")
    return parsed


def evaluate_report(
    report: dict[str, Any],
    returncode: int,
    *,
    scan_mode: str,
    fallback_reason: str | None = None,
) -> dict[str, Any]:
    exec_ok = report.get("execution_successful") is True
    ra = report.get("risk_assessment") if isinstance(report.get("risk_assessment"), dict) else {}
    ac = (
        report.get("analysis_completeness")
        if isinstance(report.get("analysis_completeness"), dict)
        else {}
    )
    meta = report.get("metadata") if isinstance(report.get("metadata"), dict) else {}
    issues = report.get("issues") if isinstance(report.get("issues"), list) else []

    score = ra.get("score")
    recommendation = str(ra.get("recommendation") or "UNKNOWN")
    severity = str(ra.get("severity") or "UNKNOWN")
    is_complete = ac.get("is_complete") is True
    coverage = ac.get("coverage_percent")

    counts: dict[str, int] = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
    summarized_issues: list[dict[str, Any]] = []
    for item in issues:
        if not isinstance(item, dict):
            continue
        sev = str(item.get("severity") or "UNKNOWN").upper()
        counts[sev] = counts.get(sev, 0) + 1
        loc = item.get("location") if isinstance(item.get("location"), dict) else {}
        file_path = loc.get("file") or ""
        line = loc.get("start_line")
        location_str = f"{file_path}:{line}" if file_path and line else str(file_path)
        summarized_issues.append(
            {
                "id": item.get("id") or "UNKNOWN",
                "severity": sev,
                "category": item.get("category") or "",
                "location": location_str,
                "summary": item.get("pattern") or item.get("finding") or "",
                "remediation": item.get("remediation") or "",
            }
        )

    reasons: list[str] = []
    if returncode not in (0, 1) or not exec_ok:
        verdict = "BLOCK"
        reasons.append(f"scanner execution did not complete cleanly (exit={returncode})")
    else:
        has_block_sev = any(counts.get(s, 0) > 0 for s in BLOCK_SEVERITIES)
        score_high = isinstance(score, (int, float)) and score > SCORE_BLOCK_THRESHOLD
        do_not_install = recommendation == "DO_NOT_INSTALL"

        if has_block_sev or score_high or do_not_install:
            verdict = "BLOCK"
            if counts.get("CRITICAL", 0) > 0:
                reasons.append(f"CRITICAL findings: {counts['CRITICAL']}")
            if counts.get("HIGH", 0) > 0:
                reasons.append(f"HIGH findings: {counts['HIGH']}")
            if score_high:
                reasons.append(f"risk_score {score} > {SCORE_BLOCK_THRESHOLD}")
            if do_not_install:
                reasons.append("recommendation is DO_NOT_INSTALL")
        elif len(summarized_issues) > 0 or recommendation != "SAFE" or not is_complete:
            verdict = "WARN"
            if len(summarized_issues) > 0:
                reasons.append(f"MEDIUM/LOW findings present ({len(summarized_issues)})")
            if recommendation != "SAFE":
                reasons.append(f"recommendation is {recommendation}")
            if not is_complete:
                reasons.append(f"analysis incomplete (coverage={coverage}%)")
        else:
            verdict = "PASS"
            reasons.append("SAFE with complete analysis and zero active findings")

    return {
        "verdict": verdict,
        "exit_code": {"PASS": 0, "WARN": 1, "BLOCK": 2}[verdict],
        "score": score,
        "severity": severity,
        "recommendation": recommendation,
        "is_complete": is_complete,
        "coverage_percent": coverage,
        "scan_mode": scan_mode,
        "fallback_reason": fallback_reason,
        "llm_requested": meta.get("llm_requested"),
        "llm_available": meta.get("llm_available"),
        "suppressed_count": report.get("suppressed_count", 0),
        "issue_counts": {k: v for k, v in counts.items() if v > 0},
        "total_issues": len(summarized_issues),
        "reasons": reasons,
        "issues": summarized_issues,
    }


def invoke_skillspector(
    target: str,
    *,
    binary: str = "skillspector",
    use_llm: bool,
    provider: str | None = None,
    baseline: Path | None = None,
    excludes: list[str] | None = None,
    sarif_out: Path | None = None,
    timeout: int = 300,
) -> tuple[dict[str, Any] | None, int, str]:
    argv = [binary, "scan", "--format", "json"]
    if not use_llm:
        argv.append("--no-llm")
    if baseline is not None:
        argv.extend(["--baseline", str(baseline)])
    for pattern in excludes or []:
        argv.extend(["--exclude", pattern])
    if sarif_out is not None:
        sarif_out.parent.mkdir(parents=True, exist_ok=True)
        argv.extend(["--report", f"sarif={sarif_out}"])
    argv.extend(["--", target])

    prev_provider = os.environ.get("SKILLSPECTOR_PROVIDER")
    changed_provider = False
    if use_llm and provider and prev_provider != provider:
        os.environ["SKILLSPECTOR_PROVIDER"] = provider
        changed_provider = True

    try:
        res = run_cmd(argv, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None, 2, f"skillspector timed out after {timeout}s"
    except OSError as exc:
        return None, 2, f"failed to invoke skillspector: {exc}"
    finally:
        if changed_provider:
            if prev_provider is None:
                os.environ.pop("SKILLSPECTOR_PROVIDER", None)
            else:
                os.environ["SKILLSPECTOR_PROVIDER"] = prev_provider

    try:
        report = extract_json_payload(res.stdout)
    except (ValueError, json.JSONDecodeError) as exc:
        err = (res.stderr or res.stdout).strip()[:400]
        return None, res.returncode or 2, f"invalid JSON output ({exc}): {err}"

    return report, res.returncode, res.stderr.strip()


def read_skill_name(skill_md: Path) -> str | None:
    try:
        head = skill_md.read_text(encoding="utf-8", errors="ignore")[:2048]
    except OSError:
        return None
    if not head.startswith("---"):
        return None
    end = head.find("\n---", 3)
    if end == -1:
        return None
    frontmatter = head[3:end]
    match = FRONTMATTER_NAME_RE.search(frontmatter)
    return match.group(1).strip() if match else None


def find_skill_in_checkout(repo_dir: Path, skill_name: str) -> Path | None:
    direct_candidates = [
        repo_dir / "skills" / skill_name,
        repo_dir / skill_name,
        repo_dir / ".claude" / "skills" / skill_name,
        repo_dir / ".agents" / "skills" / skill_name,
    ]
    for cand in direct_candidates:
        if cand.is_dir() and ((cand / "SKILL.md").is_file() or (cand / "skill.md").is_file()):
            return cand

    for manifest_name in ("SKILL.md", "skill.md"):
        for manifest in repo_dir.rglob(manifest_name):
            if ".git" in manifest.parts:
                continue
            parent = manifest.parent
            if parent.name == skill_name or read_skill_name(manifest) == skill_name:
                return parent
    return None


def clone_github_repo(
    owner: str,
    repo: str,
    dest: Path,
    *,
    ref: str | None = None,
    sparse_paths: list[str] | None = None,
) -> tuple[bool, str]:
    url = f"https://github.com/{owner}/{repo}.git"
    # Pass only minimal network/system env vars to git clone so unrelated secrets are not inherited.
    git_env: dict[str, str] = {"GIT_TERMINAL_PROMPT": "0"}
    for key in ("PATH", "HOME", "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "SSL_CERT_FILE", "GIT_SSL_CAINFO"):
        val = os.environ.get(key)
        if val is not None:
            git_env[key] = val

    base_args = ["git", "-c", "credential.helper=", "clone", "--depth", "1"]
    if ref:
        base_args.extend(["--branch", ref])

    if sparse_paths:
        sparse_args = [*base_args, "--filter=blob:none", "--sparse", "--", url, str(dest)]
        res = run_cmd(sparse_args, env=git_env, timeout=120)
        if res.returncode == 0:
            sp = run_cmd(
                ["git", "-C", str(dest), "sparse-checkout", "set", "--", *sparse_paths],
                env=git_env,
                timeout=60,
            )
            if sp.returncode == 0:
                return True, ""
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)

    full_args = [*base_args, "--", url, str(dest)]
    res = run_cmd(full_args, env=git_env, timeout=120)
    if res.returncode != 0:
        return False, (res.stderr or res.stdout).strip()[:400]
    return True, ""


def resolve_install_target(
    raw_target: str, tmp_dir: Path
) -> tuple[str | None, str, str | None]:
    """Resolve an external install target into a scan path or URL.

    Returns (scan_target, display_label, error_message).
    """
    local_path = Path(raw_target).expanduser()
    if local_path.exists():
        return str(local_path.resolve()), str(local_path), None

    shorthand = SHORTHAND_RE.match(raw_target)
    if shorthand:
        owner = shorthand.group("owner")
        repo = shorthand.group("repo")
        skill = shorthand.group("skill")
        checkout = tmp_dir / "repo"
        if skill:
            sparse = [
                f"skills/{skill}",
                skill,
                f".claude/skills/{skill}",
                f".agents/skills/{skill}",
            ]
            ok, err = clone_github_repo(owner, repo, checkout, sparse_paths=sparse)
            if not ok:
                return None, raw_target, f"git clone failed: {err}"
            found = find_skill_in_checkout(checkout, skill)
            if not found:
                # Sparse paths might have missed a nested skill layout; retry full shallow clone.
                shutil.rmtree(checkout, ignore_errors=True)
                ok, err = clone_github_repo(owner, repo, checkout)
                if not ok:
                    return None, raw_target, f"git clone failed: {err}"
                found = find_skill_in_checkout(checkout, skill)
            if not found:
                return (
                    None,
                    raw_target,
                    f"skill '{skill}' not found in {owner}/{repo}",
                )
            return str(found), raw_target, None

        ok, err = clone_github_repo(owner, repo, checkout)
        if not ok:
            return None, raw_target, f"git clone failed: {err}"
        return str(checkout), raw_target, None

    tree_match = GITHUB_TREE_RE.match(raw_target)
    if tree_match:
        owner = tree_match.group("owner")
        repo = tree_match.group("repo")
        ref = tree_match.group("ref")
        subpath = tree_match.group("subpath")
        checkout = tmp_dir / "repo"
        ok, err = clone_github_repo(owner, repo, checkout, ref=ref, sparse_paths=[subpath])
        if not ok:
            return None, raw_target, f"git clone failed: {err}"
        target_dir = (checkout / subpath).resolve()
        if not target_dir.is_relative_to(checkout.resolve()) or not target_dir.exists():
            return None, raw_target, f"subpath '{subpath}' not found in {owner}/{repo}@{ref}"
        return str(target_dir), raw_target, None

    repo_match = GITHUB_REPO_RE.match(raw_target)
    if repo_match:
        owner = repo_match.group("owner")
        repo = repo_match.group("repo")
        checkout = tmp_dir / "repo"
        ok, err = clone_github_repo(owner, repo, checkout)
        if not ok:
            return None, raw_target, f"git clone failed: {err}"
        return str(checkout), raw_target, None

    parsed = urlparse(raw_target)
    if parsed.scheme in ("https", "http"):
        return raw_target, raw_target, None

    return None, raw_target, f"unrecognized target (not a local path, owner/repo[@skill], or URL): {raw_target}"


def format_single_text(label: str, result: dict[str, Any]) -> str:
    lines = [
        f"Target: {label}",
        f"Verdict: {result['verdict']} (exit={result['exit_code']})",
        (
            f"Risk: score={result['score']} severity={result['severity']} "
            f"recommendation={result['recommendation']}"
        ),
        (
            f"Coverage: complete={result['is_complete']} "
            f"({result['coverage_percent']}%) | Mode: {result['scan_mode']}"
        ),
    ]
    if result.get("skillspector_update"):
        upd = result["skillspector_update"]
        lines.append(f"SkillSpector: {upd.get('action')} ({upd.get('detail')})")
    if result.get("suppressed_count"):
        lines.append(f"Suppressed (baseline): {result['suppressed_count']}")
    if result.get("fallback_reason"):
        lines.append(f"Note: {result['fallback_reason']}")
    if result.get("reasons"):
        lines.append("Reasons: " + "; ".join(result["reasons"]))

    issues = result.get("issues") or []
    if issues:
        lines.append(f"Findings ({len(issues)}):")
        for item in issues[:20]:
            loc = f" ({item['location']})" if item.get("location") else ""
            summary = item.get("summary") or item.get("category") or ""
            lines.append(f"  - [{item['severity']}] {item['id']}{loc}: {summary}")
        if len(issues) > 20:
            lines.append(f"  ... and {len(issues) - 20} more findings")
    return "\n".join(lines)


def cmd_doctor(args: argparse.Namespace) -> int:
    ok, detail, binary = check_skillspector_binary()
    provider, source = detect_llm_provider()
    payload = {
        "skillspector_ok": ok,
        "skillspector_binary": binary,
        "skillspector_detail": detail,
        "uv_available": shutil.which("uv") is not None,
        "git_available": shutil.which("git") is not None,
        "npx_available": shutil.which("npx") is not None,
        "llm_provider_detected": provider,
        "llm_provider_source": source,
        "install_command": "uv tool install --force --python 3.13 skillspector",
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        status = "OK" if ok else "ERROR"
        print(f"SkillSpector: {status} ({detail})")
        if binary:
            print(f"Binary: {binary}")
        print(
            f"Tools: uv={payload['uv_available']} "
            f"git={payload['git_available']} npx={payload['npx_available']}"
        )
        print(f"LLM Provider: {provider or 'not configured (static fallback)'} [{source}]")
        if not ok:
            print(f"Fix: {payload['install_command']}")
    return 0 if ok else 1


def cmd_ensure(args: argparse.Namespace) -> int:
    ok, info = ensure_skillspector(skip_update=args.skip_update)
    if args.json:
        print(json.dumps({"ok": ok, **info}, ensure_ascii=False, indent=2))
    else:
        status = "OK" if ok else "ERROR"
        print(f"SkillSpector Ensure: {status} [{info['action']}] {info['detail']}")
        if info.get("binary"):
            print(f"Binary: {info['binary']}")
    return 0 if ok else 2


def cmd_check_install(args: argparse.Namespace) -> int:
    ok, ensure_info = ensure_skillspector(skip_update=args.skip_update)
    if not ok:
        err_result = {
            "target": args.target,
            "verdict": "BLOCK",
            "exit_code": 2,
            "skillspector_update": ensure_info,
            "reasons": [f"skillspector unavailable: {ensure_info['detail']}"],
            "install_command": "uv tool install --force --python 3.13 skillspector",
        }
        print(json.dumps(err_result, ensure_ascii=False, indent=2) if args.json else format_single_text(args.target, {
            **err_result,
            "score": None,
            "severity": "UNKNOWN",
            "recommendation": "BLOCKED",
            "is_complete": False,
            "coverage_percent": 0,
            "scan_mode": "unavailable",
            "issues": [],
        }))
        return 2

    binary = str(ensure_info.get("binary") or "skillspector")

    with tempfile.TemporaryDirectory(prefix="skill-guard-") as tmp:
        scan_target, label, resolve_err = resolve_install_target(args.target, Path(tmp))
        if resolve_err or not scan_target:
            err_result = {
                "target": label,
                "verdict": "BLOCK",
                "exit_code": 2,
                "score": None,
                "severity": "UNKNOWN",
                "recommendation": "BLOCKED",
                "is_complete": False,
                "coverage_percent": 0,
                "scan_mode": "resolve_error",
                "reasons": [resolve_err or "failed to resolve target"],
                "issues": [],
            }
            print(json.dumps(err_result, ensure_ascii=False, indent=2) if args.json else format_single_text(label, err_result))
            return 2

        provider, provider_source = detect_llm_provider(args.provider)
        use_llm = not args.static_only and provider is not None
        fallback_reason: str | None = None

        if not args.static_only and provider is None:
            if args.require_llm:
                err_result = {
                    "target": label,
                    "verdict": "BLOCK",
                    "exit_code": 2,
                    "score": None,
                    "severity": "UNKNOWN",
                    "recommendation": "BLOCKED",
                    "is_complete": False,
                    "coverage_percent": 0,
                    "scan_mode": "llm_missing",
                    "reasons": [
                        "LLM analysis required (--require-llm) but no provider or API key is configured"
                    ],
                    "issues": [],
                }
                print(json.dumps(err_result, ensure_ascii=False, indent=2) if args.json else format_single_text(label, err_result))
                return 2
            fallback_reason = (
                "No LLM provider configured; fell back to static-only scan (--no-llm). "
                "Set SKILLSPECTOR_PROVIDER or an API key for semantic inspection."
            )
            scan_mode = "static_fallback"
        elif args.static_only:
            scan_mode = "static"
        else:
            scan_mode = f"hybrid_llm ({provider})"

        report, rc, stderr = invoke_skillspector(
            scan_target,
            binary=binary,
            use_llm=use_llm,
            provider=provider,
            timeout=args.timeout,
        )

        # Fallback to static scan if hybrid LLM call failed and --require-llm is not set.
        llm_failed = (
            use_llm
            and not args.require_llm
            and (
                report is None
                or report.get("execution_successful") is not True
                or (
                    isinstance(report.get("metadata"), dict)
                    and report["metadata"].get("llm_requested") is True
                    and report["metadata"].get("llm_available") is False
                )
            )
        )
        if llm_failed:
            llm_err = ""
            if isinstance(report, dict) and isinstance(report.get("metadata"), dict):
                llm_err = str(report["metadata"].get("llm_error") or "")
            fallback_reason = (
                f"LLM analysis failed ({llm_err or stderr or 'provider unavailable'}); "
                "fell back to static-only scan (--no-llm)."
            )
            scan_mode = "static_fallback"
            report, rc, stderr = invoke_skillspector(
                scan_target,
                binary=binary,
                use_llm=False,
                timeout=args.timeout,
            )

        if report is None:
            err_result = {
                "target": label,
                "verdict": "BLOCK",
                "exit_code": 2,
                "score": None,
                "severity": "UNKNOWN",
                "recommendation": "BLOCKED",
                "is_complete": False,
                "coverage_percent": 0,
                "scan_mode": scan_mode,
                "skillspector_update": ensure_info,
                "fallback_reason": fallback_reason,
                "reasons": [stderr or "skillspector returned no valid JSON report"],
                "issues": [],
            }
            print(json.dumps(err_result, ensure_ascii=False, indent=2) if args.json else format_single_text(label, err_result))
            return 2

        result = evaluate_report(
            report,
            rc,
            scan_mode=scan_mode,
            fallback_reason=fallback_reason,
        )
        result["target"] = label
        result["provider_source"] = provider_source
        result["skillspector_update"] = ensure_info

        # On external install with static fallback, surface a WARN if otherwise PASS so
        # the user knows semantic LLM inspection was skipped.
        if (
            scan_mode == "static_fallback"
            and result["verdict"] == "PASS"
            and not args.allow_static_pass
        ):
            result["verdict"] = "WARN"
            result["exit_code"] = 1
            result["reasons"].append(
                "external install scanned in static_fallback mode (LLM semantic check skipped)"
            )

        print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_single_text(label, result))
        return int(result["exit_code"])


def resolve_baseline_path(skill_path: Path, explicit: str | None, no_baseline: bool) -> Path | None:
    if no_baseline:
        return None
    if explicit:
        return Path(explicit).expanduser().resolve()
    if skill_path.is_dir():
        candidate = skill_path / BASELINE_FILENAME
        if candidate.is_file():
            return candidate
    return None


def cmd_check_local(args: argparse.Namespace) -> int:
    ok, ensure_info = ensure_skillspector(skip_update=args.skip_update)
    target_path = Path(args.path).expanduser().resolve()
    if not ok or not target_path.exists():
        reason = (
            f"skillspector unavailable: {ensure_info['detail']}"
            if not ok
            else f"path not found: {target_path}"
        )
        err_result = {
            "target": str(target_path),
            "verdict": "BLOCK",
            "exit_code": 2,
            "score": None,
            "severity": "UNKNOWN",
            "recommendation": "BLOCKED",
            "is_complete": False,
            "coverage_percent": 0,
            "scan_mode": "error",
            "skillspector_update": ensure_info,
            "reasons": [reason],
            "issues": [],
        }
        print(json.dumps(err_result, ensure_ascii=False, indent=2) if args.json else format_single_text(str(target_path), err_result))
        return 2

    binary = str(ensure_info.get("binary") or "skillspector")
    baseline = resolve_baseline_path(target_path, args.baseline, args.no_baseline)
    provider, _ = detect_llm_provider(args.provider) if args.llm else (None, "static")
    use_llm = bool(args.llm)
    scan_mode = f"llm ({provider or 'default'})" if use_llm else "static"
    sarif_out = Path(args.sarif).expanduser().resolve() if args.sarif else None

    report, rc, stderr = invoke_skillspector(
        str(target_path),
        binary=binary,
        use_llm=use_llm,
        provider=provider,
        baseline=baseline,
        excludes=args.exclude,
        sarif_out=sarif_out,
        timeout=args.timeout,
    )
    if report is None:
        err_result = {
            "target": str(target_path),
            "verdict": "BLOCK",
            "exit_code": 2,
            "score": None,
            "severity": "UNKNOWN",
            "recommendation": "BLOCKED",
            "is_complete": False,
            "coverage_percent": 0,
            "scan_mode": scan_mode,
            "skillspector_update": ensure_info,
            "reasons": [stderr or "skillspector returned no valid JSON report"],
            "issues": [],
        }
        print(json.dumps(err_result, ensure_ascii=False, indent=2) if args.json else format_single_text(str(target_path), err_result))
        return 2

    result = evaluate_report(report, rc, scan_mode=scan_mode)
    result["target"] = str(target_path)
    result["baseline"] = str(baseline) if baseline else None
    result["skillspector_update"] = ensure_info
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else format_single_text(str(target_path), result))
    return int(result["exit_code"])


def discover_skill_dirs(skills_root: Path) -> list[Path]:
    found: list[Path] = []
    for child in sorted(skills_root.iterdir()):
        if not child.is_dir() or child.name.startswith("."):
            continue
        if (child / "SKILL.md").is_file() or (child / "skill.md").is_file():
            found.append(child)
    return found


def filter_changed_skills(skills_root: Path, skill_dirs: list[Path], base_ref: str) -> list[Path]:
    res = run_cmd(
        ["git", "diff", "--name-only", f"{base_ref}...HEAD"],
        cwd=skills_root.parent,
        timeout=30,
    )
    if res.returncode != 0:
        res = run_cmd(
            ["git", "diff", "--name-only", f"{base_ref}..HEAD"],
            cwd=skills_root.parent,
            timeout=30,
        )
    if res.returncode != 0:
        return skill_dirs

    repo_root_res = run_cmd(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=skills_root.parent,
        timeout=15,
    )
    repo_root = (
        Path(repo_root_res.stdout.strip()).resolve()
        if repo_root_res.returncode == 0
        else skills_root.parent.resolve()
    )

    changed_paths = [
        (repo_root / line.strip()).resolve()
        for line in res.stdout.splitlines()
        if line.strip()
    ]
    selected: list[Path] = []
    for sdir in skill_dirs:
        sdir_resolved = sdir.resolve()
        if any(p == sdir_resolved or sdir_resolved in p.parents for p in changed_paths):
            selected.append(sdir)
    return selected


def render_repo_markdown(results: list[dict[str, Any]]) -> str:
    lines = [
        "## SkillSpector Security Gate Summary",
        "",
        "| Skill | Verdict | Score | Recommendation | Complete | Issues |",
        "| ----- | ------- | ----- | -------------- | -------- | ------ |",
    ]
    for r in results:
        counts = ", ".join(f"{k}:{v}" for k, v in (r.get("issue_counts") or {}).items()) or "0"
        lines.append(
            f"| `{r['skill']}` | **{r['verdict']}** | {r['score']} | "
            f"{r['recommendation']} | {r['is_complete']} | {counts} |"
        )
    blocked = [r for r in results if r["verdict"] == "BLOCK"]
    if blocked:
        lines.append("")
        lines.append("### Blocked Findings")
        for r in blocked:
            lines.append(f"\n#### `{r['skill']}` (score={r['score']})")
            for item in (r.get("issues") or [])[:15]:
                loc = f" (`{item['location']}`)" if item.get("location") else ""
                lines.append(
                    f"- **[{item['severity']}]** `{item['id']}`{loc}: {item.get('summary') or item.get('category')}"
                )
    return "\n".join(lines) + "\n"


def cmd_check_repo(args: argparse.Namespace) -> int:
    ok, ensure_info = ensure_skillspector(skip_update=args.skip_update)
    skills_root = Path(args.skills_root).expanduser().resolve()
    if not ok:
        print(f"ERROR: skillspector unavailable: {ensure_info['detail']}", file=sys.stderr)
        return 2
    binary = str(ensure_info.get("binary") or "skillspector")
    if not skills_root.is_dir():
        print(f"ERROR: skills root not found: {skills_root}", file=sys.stderr)
        return 2

    skill_dirs = discover_skill_dirs(skills_root)
    if args.changed_only:
        skill_dirs = filter_changed_skills(skills_root, skill_dirs, args.changed_only)

    if not skill_dirs:
        msg = "No matching skills to scan."
        if args.markdown_out:
            Path(args.markdown_out).write_text(f"## SkillSpector Security Gate Summary\n\n{msg}\n", encoding="utf-8")
        print(json.dumps({"results": [], "summary": msg, "skillspector_update": ensure_info}, indent=2) if args.json else msg)
        return 0

    sarif_dir = Path(args.sarif_dir).expanduser().resolve() if args.sarif_dir else None
    results: list[dict[str, Any]] = []
    any_block = False
    any_warn = False

    for sdir in skill_dirs:
        baseline = resolve_baseline_path(sdir, None, args.no_baseline)
        sarif_out = (sarif_dir / f"{sdir.name}.sarif") if sarif_dir else None
        report, rc, stderr = invoke_skillspector(
            str(sdir),
            binary=binary,
            use_llm=False,
            baseline=baseline,
            sarif_out=sarif_out,
            timeout=args.timeout,
        )
        if report is None:
            res = {
                "skill": sdir.name,
                "target": str(sdir),
                "verdict": "BLOCK",
                "exit_code": 2,
                "score": None,
                "severity": "UNKNOWN",
                "recommendation": "BLOCKED",
                "is_complete": False,
                "coverage_percent": 0,
                "scan_mode": "static",
                "issue_counts": {},
                "total_issues": 0,
                "reasons": [stderr or "no valid JSON report"],
                "issues": [],
            }
        else:
            res = evaluate_report(report, rc, scan_mode="static")
            res["skill"] = sdir.name
            res["target"] = str(sdir)
            res["baseline"] = str(baseline) if baseline else None

        if res["verdict"] == "BLOCK":
            any_block = True
        elif res["verdict"] == "WARN":
            any_warn = True
        results.append(res)

    md = render_repo_markdown(results)
    if args.markdown_out:
        out_path = Path(args.markdown_out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(md, encoding="utf-8")

    if args.json:
        print(json.dumps({"results": results}, ensure_ascii=False, indent=2))
    else:
        print(md)

    if any_block:
        return 2
    if any_warn and args.fail_on_warn:
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="guard.py",
        description="SkillSpector security gate for agent skills",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check skillspector installation and LLM readiness")
    p_doc.add_argument("--json", action="store_true", help="Emit JSON output")
    p_doc.set_defaults(func=cmd_doctor)

    p_ens = sub.add_parser(
        "ensure",
        help="Install skillspector if missing/broken, or upgrade to latest version",
    )
    p_ens.add_argument("--skip-update", action="store_true", help="Only install if missing; skip upgrade")
    p_ens.add_argument("--json", action="store_true", help="Emit JSON output")
    p_ens.set_defaults(func=cmd_ensure)

    p_inst = sub.add_parser(
        "check-install",
        help="Scan an external skill before installing (hybrid LLM + static fallback)",
    )
    p_inst.add_argument("target", help="owner/repo@skill, owner/repo, GitHub URL, or local path")
    p_inst.add_argument("--static-only", action="store_true", help="Force static scan (--no-llm)")
    p_inst.add_argument(
        "--require-llm",
        action="store_true",
        help="Fail instead of falling back to static if LLM is unavailable",
    )
    p_inst.add_argument(
        "--allow-static-pass",
        action="store_true",
        help="Allow PASS verdict even when falling back to static-only mode",
    )
    p_inst.add_argument("--provider", help="Override SKILLSPECTOR_PROVIDER")
    p_inst.add_argument("--skip-update", action="store_true", help="Skip automatic skillspector upgrade")
    p_inst.add_argument("--timeout", type=int, default=300, help="Scan timeout in seconds")
    p_inst.add_argument("--json", action="store_true", help="Emit JSON output")
    p_inst.set_defaults(func=cmd_check_install)

    p_loc = sub.add_parser(
        "check-local",
        help="Scan a local skill directory under development (static by default)",
    )
    p_loc.add_argument("path", help="Local skill directory or SKILL.md path")
    p_loc.add_argument("--llm", action="store_true", help="Enable LLM semantic analysis")
    p_loc.add_argument("--provider", help="Override SKILLSPECTOR_PROVIDER (with --llm)")
    p_loc.add_argument("--baseline", help="Explicit baseline YAML path")
    p_loc.add_argument("--no-baseline", action="store_true", help="Ignore local baseline file")
    p_loc.add_argument("--exclude", action="append", default=[], help="Exclude relative glob")
    p_loc.add_argument("--sarif", help="Write SARIF 2.1.0 report to path")
    p_loc.add_argument("--skip-update", action="store_true", help="Skip automatic skillspector upgrade")
    p_loc.add_argument("--timeout", type=int, default=300, help="Scan timeout in seconds")
    p_loc.add_argument("--json", action="store_true", help="Emit JSON output")
    p_loc.set_defaults(func=cmd_check_local)

    p_repo = sub.add_parser(
        "check-repo",
        help="Scan all or git-changed skills under a collection directory",
    )
    p_repo.add_argument("skills_root", help="Directory containing skill subdirectories")
    p_repo.add_argument("--changed-only", help="Scan only skills changed since git base ref")
    p_repo.add_argument("--no-baseline", action="store_true", help="Ignore per-skill baseline files")
    p_repo.add_argument("--sarif-dir", help="Write per-skill SARIF files into directory")
    p_repo.add_argument("--markdown-out", help="Write Markdown summary table to file")
    p_repo.add_argument("--fail-on-warn", action="store_true", help="Return exit 1 on WARN")
    p_repo.add_argument("--skip-update", action="store_true", help="Skip automatic skillspector upgrade")
    p_repo.add_argument("--timeout", type=int, default=300, help="Per-skill scan timeout")
    p_repo.add_argument("--json", action="store_true", help="Emit JSON output")
    p_repo.set_defaults(func=cmd_check_repo)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

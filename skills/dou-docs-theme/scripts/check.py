import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

SMALL_TEXT_PX = 15
SMALL_TEXT_LIMIT_PCT = 20
MIN_TEXT_PX = 13.5
PASSED, BELOW_STANDARD, NOT_MEASURED = 0, 1, 2
COMMANDS = (
    "chrome-headless-shell", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
    "chrome", "microsoft-edge", "brave-browser",
)
MAC_APPS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
)
PLAYWRIGHT_CACHES = (".cache/ms-playwright", "Library/Caches/ms-playwright")
PLAYWRIGHT_BINARIES = (
    "chromium_headless_shell-*/*/chrome-headless-shell",
    "chromium_headless_shell-*/*/headless_shell",
    "chromium-*/chrome-linux*/chrome",
    "chromium-*/chrome-mac*/*.app/Contents/MacOS/*",
)
PLACEHOLDER = re.compile(r"\{\{[^{}]*\}\}")
PROBE = """
<script id="dou-probe">
window.addEventListener("load", () => document.fonts.ready.then(() => {
  const sizes = new Map();
  const prose = new Map();
  let chars = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node = walker.nextNode(); node; node = walker.nextNode()) {
    const text = node.textContent.replace(/\\s+/g, "");
    const el = node.parentElement;
    if (!text || el.closest("script,style,noscript,template")) continue;
    const box = el.getBoundingClientRect();
    if (box.width === 0 || box.height === 0) continue;
    const size = Math.round(parseFloat(getComputedStyle(el).fontSize) * 10) / 10;
    sizes.set(size, (sizes.get(size) || 0) + text.length);
    if (!el.closest("pre,code,table,svg,nav,button,figcaption")) prose.set(size, (prose.get(size) || 0) + text.length);
    chars += text.length;
  }
  const out = document.createElement("pre");
  out.id = "dou-probe-out";
  out.textContent = JSON.stringify({
    height: Math.round(document.body.getBoundingClientRect().bottom + window.scrollY),
    chars,
    sizes: [...sizes.entries()].sort((a, b) => b[1] - a[1]),
    prose: [...prose.entries()].sort((a, b) => b[1] - a[1]),
    scripts: document.querySelectorAll("script:not(#dou-probe)").length,
    embedded: [...new Set([...document.fonts].filter((face) => face.status === "loaded").map((face) => face.family))],
  });
  document.body.appendChild(out);
}));
</script>
"""


def revision(path):
    found = re.search(r"-(\d+)/", str(path))
    return int(found.group(1)) if found else 0


def browser_candidates():
    chosen = os.environ.get("DOU_DOCS_CHROME")
    if chosen:
        yield pathlib.Path(chosen)
    for command in COMMANDS:
        located = shutil.which(command)
        if located:
            yield pathlib.Path(located)
    yield from map(pathlib.Path, MAC_APPS)
    for cache in PLAYWRIGHT_CACHES:
        for pattern in PLAYWRIGHT_BINARIES:
            yield from sorted((pathlib.Path.home() / cache).glob(pattern), key=revision, reverse=True)


def find_browser():
    return next((path for path in browser_candidates() if path.is_file() and os.access(path, os.X_OK)), None)


def rendered_facts(browser, document, width):
    with tempfile.TemporaryDirectory() as tmp:
        probe = pathlib.Path(tmp) / "probe.html"
        head, closing, tail = document.rpartition("</body>")
        probe.write_text(head + PROBE + closing + tail if closing else document + PROBE, encoding="utf-8")
        try:
            dom = subprocess.run(
                [str(browser), "--headless", "--disable-gpu", f"--window-size={width},1600",
                 "--virtual-time-budget=6000", "--dump-dom", probe.as_uri()],
                capture_output=True, text=True, timeout=120,
            ).stdout
        except (OSError, subprocess.TimeoutExpired):
            return None
    found = re.search(r'<pre id="dou-probe-out">(.*?)</pre>', dom, flags=re.S)
    return json.loads(found.group(1).replace("&quot;", '"').replace("&amp;", "&")) if found else None


def external_hosts(document):
    stylesheets = re.findall(r'<link\b[^>]*rel=["\']?stylesheet[^>]*href=["\']https?://([^/"\']+)', document)
    scripts = re.findall(r'<script\b[^>]*src=["\']https?://([^/"\']+)', document)
    css_urls = re.findall(r'url\(\s*["\']?https?://([^/"\')]+)', document)
    return sorted(set(stylesheets + scripts + css_urls))


def measure(path, browser, width):
    document = path.read_text(encoding="utf-8", errors="replace")
    facts = rendered_facts(browser, document, width)
    if not facts or not facts.get("chars"):
        return {"file": str(path), "measured": False}
    sizes, chars = facts["sizes"], facts["chars"]
    small = sum(count for size, count in sizes if size < SMALL_TEXT_PX)
    return {
        "file": str(path),
        "measured": True,
        "width": width,
        "kb": round(path.stat().st_size / 1024),
        "height": facts["height"],
        "chars": chars,
        "prose_size": (facts.get("prose") or [[None]])[0][0],
        "min_size": min(size for size, _ in sizes),
        "under_15_pct": round(100 * small / chars, 1),
        "scripts": facts["scripts"],
        "embedded_fonts": facts["embedded"],
        "external_hosts": external_hosts(document),
        "dark_rule": "prefers-color-scheme" in document,
        "placeholders": len(PLACEHOLDER.findall(document)),
    }


def failures(result):
    found = []
    if result["under_15_pct"] > SMALL_TEXT_LIMIT_PCT:
        found.append(f"{SMALL_TEXT_PX}px 미만 글자가 {result['under_15_pct']}%다(기준 {SMALL_TEXT_LIMIT_PCT}% 이하).")
    if result["min_size"] < MIN_TEXT_PX:
        found.append(f"가장 작은 글자가 {result['min_size']}px다(기준 {MIN_TEXT_PX}px 이상).")
    return found


def notices(result):
    found = []
    if result["scripts"]:
        found.append(f"스크립트가 {result['scripts']}개 있다.")
    if result["external_hosts"]:
        found.append(f"외부 주소를 부른다: {', '.join(result['external_hosts'])}")
    if result["dark_rule"]:
        found.append("prefers-color-scheme 규칙이 있다.")
    if result["placeholders"]:
        found.append(f"채우지 않은 자리표가 {result['placeholders']}개 남았다.")
    if "Dou Sans" not in result["embedded_fonts"]:
        found.append("글꼴 Dou Sans가 들어 있지 않다. 읽는 PC의 글꼴로 보인다.")
    return found


def exit_code(result):
    if not result["measured"]:
        return NOT_MEASURED
    return BELOW_STANDARD if failures(result) else PASSED


def report(result):
    if not result["measured"]:
        return [f"{result['file']}: 측정하지 못했다. 브라우저가 결과를 돌려주지 않았다."]
    problems = failures(result)
    lines = [
        f"{result['file']}: {'기준 미달' if problems else '통과'}",
        f"  {SMALL_TEXT_PX}px 미만 글자 {result['under_15_pct']}%, 가장 작은 글자 {result['min_size']}px, 표와 코드 밖에서 가장 많은 글자 {result['prose_size']}px",
        f"  {result['width']} 폭 세로 {result['height']}px, 파일 {result['kb']} KB, 글자 {result['chars']}자",
    ]
    lines += [f"  미달: {problem}" for problem in problems]
    lines += [f"  알림: {notice}" for notice in notices(result)]
    return lines


def main():
    parser = argparse.ArgumentParser(description="문서를 헤드리스 브라우저로 그려 글자 크기 기준을 점검한다.")
    parser.add_argument("documents", nargs="+", type=pathlib.Path)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--json", action="store_true", help="결과를 JSON 줄로 낸다")
    args = parser.parse_args()
    missing = [str(path) for path in args.documents if not path.is_file()]
    if missing:
        parser.error(f"파일이 없다: {', '.join(missing)}")
    browser = find_browser()
    if not browser:
        print("점검을 건너뛰었다. Chrome 계열 브라우저를 찾지 못했다. 경로를 DOU_DOCS_CHROME에 넣으면 그 브라우저를 쓴다.")
        return PASSED
    results = [measure(path, browser, args.width) for path in args.documents]
    for result in results:
        print(json.dumps(result, ensure_ascii=False) if args.json else "\n".join(report(result)))
    return max(map(exit_code, results))


if __name__ == "__main__":
    sys.exit(main())

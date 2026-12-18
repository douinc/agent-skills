#!/usr/bin/env python3
"""html-deck: 덱 폴더(deck.json, slides.html, 그림)를 파일 하나짜리 HTML 발표 덱으로 만든다.

  deck.py init <폴더> [--title 제목] [--theme dou|forest]   시작 덱을 복사한다
  deck.py theme --brand '#1e77e0' [--accent ..] [--deep ..]  색 한두 개로 테마 값을 만든다
  deck.py check <폴더>                                       글과 자료를 기계로 검사한다
  deck.py build <폴더> [--out 파일] [--no-font]              HTML 한 파일을 만든다
  deck.py audit <폴더>                                       Chrome으로 넘침과 작은 글자를 잰다
  deck.py shots <폴더> [--only id,id] [--grid]               장마다 PNG로 찍는다

표준 라이브러리만 쓴다. audit와 shots에는 Chrome 계열 브라우저가 있어야 한다.
"""
from __future__ import annotations

import argparse
import base64
import colorsys
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
ASSETS = SKILL / "assets"
VENDOR = ASSETS / "vendor"

THEME_KEYS = ["ink", "body", "mute", "paper", "deep", "deep2", "cover", "brand", "brandInk",
              "tint", "soft", "accent", "accentSoft", "warn", "warnSoft", "warnInk"]
DARK_FACES = ("cover", "deep", "brandbg", "accentbg")
BUILTIN_HOOKS = {"flow"}
ART_KINDS = {"dotwave", "converge", "orbits", "image", "custom"}
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
        ".webp": "image/webp", ".gif": "image/gif", ".avif": "image/avif",
        ".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime"}


def die(msg: str) -> None:
    print(f"오류: {msg}", file=sys.stderr)
    sys.exit(2)


# ───────────────────────── 색 ─────────────────────────

def hex_rgb(h: str) -> tuple[int, int, int]:
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", h):
        raise ValueError(f"색 값이 #rrggbb 꼴이 아니다: {h!r}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def rgb_hex(r: float, g: float, b: float) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in (r, g, b))


def hsl(h: float, s: float, l: float) -> str:
    r, g, b = colorsys.hls_to_rgb(h % 1.0, max(0, min(1, l)), max(0, min(1, s)))
    return rgb_hex(r * 255, g * 255, b * 255)


def to_hsl(hx: str) -> tuple[float, float, float]:
    r, g, b = (v / 255 for v in hex_rgb(hx))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h, s, l


def luminance(hx: str) -> float:
    def ch(v: float) -> float:
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = hex_rgb(hx)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def derive_theme(brand: str, accent: str | None = None, deep: str | None = None) -> dict:
    """대표색 하나에서 덱에 필요한 색 열여섯 개를 만든다."""
    h, s, l = to_hsl(brand)
    dh, ds, _ = to_hsl(deep) if deep else (h, min(s, .62), 0)
    deep = deep or hsl(dh, min(ds, .6), .155)
    _, _, dl = to_hsl(deep)
    ink_brand = brand
    hh, ss, ll = h, s, l
    while contrast(ink_brand, "#ffffff") < 4.5 and ll > .12:   # 흰 바탕 글자로 쓸 대표색
        ll -= .02
        ink_brand = hsl(hh, ss, ll)
    if accent is None:
        al = min(.62, l + .12)
        accent = hsl(h, min(s, .85), al)
        while contrast(accent, "#ffffff") < 3.0 and al > .2:   # 보조색 면 위의 흰 큰 글자
            al -= .02
            accent = hsl(h, min(s, .85), al)
    ah, as_, _ = to_hsl(accent)
    ml = .44
    mute = hsl(dh, .18, ml)
    while contrast(mute, "#ffffff") < 4.6 and ml > .2:
        ml -= .01
        mute = hsl(dh, .18, ml)
    return {
        "ink": hsl(dh, min(ds, .5), .145), "body": hsl(dh, .24, .32), "mute": mute,
        "paper": hsl(dh, .3, .97),
        "deep": deep, "deep2": hsl(dh, min(ds, .55), min(.3, dl + .065)), "cover": hsl(dh, min(ds, .65), max(.07, dl - .04)),
        "brand": brand, "brandInk": ink_brand, "tint": hsl(h, min(1, s + .1), .8), "soft": hsl(h, min(1, s + .05), .955),
        "accent": accent, "accentSoft": hsl(ah, min(1, as_ + .05), .96),
        "warn": "#f9cf4e", "warnSoft": "#fff6d6", "warnInk": "#5c4300",
    }


def theme_report(t: dict) -> list[tuple[str, float, float, bool]]:
    rows = [("흰 글자 / 표지 바탕(cover)", "#ffffff", t["cover"], 4.5),
            ("흰 글자 / 짙은 면(deep)", "#ffffff", t["deep"], 4.5),
            ("흰 글자 / 대표색 면(brand), 큰 글자", "#ffffff", t["brand"], 3.0),
            ("흰 글자 / 보조색 면(accent), 큰 글자", "#ffffff", t["accent"], 3.0),
            ("대표색 글자(brandInk) / 흰 바탕", t["brandInk"], "#ffffff", 4.5),
            ("본문(body) / 흰 바탕", t["body"], "#ffffff", 4.5),
            ("흐린 글자(mute) / 흰 바탕", t["mute"], "#ffffff", 4.5),
            ("밝은 색(tint) / 짙은 면(deep)", t["tint"], t["deep"], 4.5),
            ("주의 글자(warnInk) / 주의색(warn)", t["warnInk"], t["warn"], 4.5)]
    return [(name, contrast(a, b), need, contrast(a, b) >= need) for name, a, b, need in rows]


def load_presets() -> dict:
    return json.loads((ASSETS / "themes.json").read_text(encoding="utf-8"))


def resolve_theme(spec) -> dict:
    presets = load_presets()
    if spec is None:
        spec = "dou"
    if isinstance(spec, str):
        if spec not in presets:
            die(f"테마 {spec!r}가 없다. 있는 것: {', '.join(presets)}. 직접 만들려면 deck.py theme를 쓴다.")
        base, over = presets[spec], {}
    elif isinstance(spec, dict):
        over = {k: v for k, v in spec.items() if k in THEME_KEYS}
        if "base" in spec:
            if spec["base"] not in presets:
                die(f"theme.base {spec['base']!r}가 없다. 있는 것: {', '.join(presets)}")
            base = presets[spec["base"]]
        elif "brand" in over and len(over) < len(THEME_KEYS):
            base = derive_theme(over["brand"], over.get("accent"), over.get("deep"))
        else:
            base = presets["dou"]
    else:
        die("deck.json의 theme은 이름(문자열)이나 색 묶음(객체)이어야 한다.")
    t = {k: base[k] for k in THEME_KEYS}
    t.update(over)
    for k, v in t.items():
        try:
            hex_rgb(v)
        except ValueError as e:
            die(f"theme.{k}: {e}")
    return t


def kebab(k: str) -> str:
    return re.sub(r"([A-Z])", lambda m: "-" + m.group(1).lower(), k)


def theme_css(t: dict) -> str:
    parts = []
    for k in THEME_KEYS:
        r, g, b = hex_rgb(t[k])
        parts.append(f"--{kebab(k)}:{t[k]};--{kebab(k)}-rgb:{r} {g} {b}")
    return ":root{" + ";".join(parts) + "}"


def tw_config(t: dict) -> str:
    c = lambda k: f"rgb(var(--{kebab(k)}-rgb) / <alpha-value>)"
    colors = {
        "ink": c("ink"), "body": c("body"), "mute": c("mute"), "paper": c("paper"), "cover": c("cover"),
        "deep": {"DEFAULT": c("deep"), "2": c("deep2")},
        "brand": {"DEFAULT": c("brand"), "ink": c("brandInk"), "soft": c("soft")},
        "tint": c("tint"), "soft": c("soft"),
        "accent": {"DEFAULT": c("accent"), "soft": c("accentSoft")},
        "warn": {"DEFAULT": c("warn"), "soft": c("warnSoft"), "ink": c("warnInk")},
    }
    return json.dumps({"corePlugins": {"preflight": False}, "theme": {"extend": {"colors": colors}}}, ensure_ascii=False)


# ───────────────────────── 덱 읽기 ─────────────────────────

class Deck:
    def __init__(self, folder: str):
        self.dir = Path(folder).resolve()
        cfg = self.dir / "deck.json"
        if not cfg.is_file():
            die(f"{cfg}가 없다. 먼저 deck.py init <폴더>를 실행한다.")
        try:
            self.cfg = json.loads(cfg.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            die(f"deck.json을 읽지 못했다: {e}")
        sdir = self.dir / "slides"
        if sdir.is_dir():
            files = sorted(sdir.glob("*.html"))
        else:
            files = [self.dir / "slides.html"]
        if not files or not all(f.is_file() for f in files):
            die("slides.html(또는 slides/*.html)이 없다.")
        self.slide_files = files
        raw = "\n\n".join(f.read_text(encoding="utf-8").strip() for f in files)
        self.html = re.sub(r"<!--.*?-->\s*", "", raw, flags=re.S)   # 작성자 주석은 결과에 넣지 않는다
        self.css = (self.dir / "deck.css").read_text(encoding="utf-8") if (self.dir / "deck.css").is_file() else ""
        self.js = (self.dir / "deck.js").read_text(encoding="utf-8") if (self.dir / "deck.js").is_file() else ""
        self.theme = resolve_theme(self.cfg.get("theme"))
        self.sections = self.cfg.get("sections") or {}

    @property
    def out(self) -> Path:
        return (self.dir / self.cfg.get("out", "deck.html")).resolve()

    def slides(self) -> list[dict]:
        res = []
        for m in re.finditer(r"<section\b([^>]*)>(.*?)</section>", self.html, re.S):
            attrs = dict((k, html.unescape(v1 or v2)) for k, v1, v2 in
                         re.findall(r"""([\w:-]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""", m.group(1)))
            cls = attrs.get("class", "").split()
            if "slide" not in cls:
                continue
            res.append({"attrs": attrs, "cls": cls, "body": m.group(2), "raw": m.group(0), "id": attrs.get("id", "")})
        return res


def visible_text(fragment: str) -> str:
    fragment = re.sub(r"<aside\b[^>]*class=\"[^\"]*\bnt\b[^\"]*\"[^>]*>.*?</aside>", " ", fragment, flags=re.S)
    fragment = re.sub(r"<(script|style)\b.*?</\1>", " ", fragment, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def lucide_names() -> set[str]:
    js = (VENDOR / "lucide.min.js").read_text(encoding="utf-8")
    return set(re.findall(r"\ba\.([A-Z][A-Za-z0-9]*)=", js))


def lucide_pascal(name: str) -> str:
    return re.sub(r"(\w)(\w*)(_|-|\s*)", lambda m: m.group(1).upper() + m.group(2).lower(), name)


def is_local(url: str) -> bool:
    return bool(url) and not re.match(r"(?i)^(?:[a-z][\w+.-]*:|//|#)", url)


MEDIA_TAG = re.compile(r"""<(img|video|source|image|audio)\b(?:[^>"']|"[^"]*"|'[^']*')*>""", re.I)
# 다른 속성 값 안의 src=와 data-src는 건드리지 않는다.
MEDIA_ATTR = re.compile(r"""(?<!\S)([^\s=/>]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""")
CSS_URL = re.compile(r"url\(\s*(['\"]?)([^)'\"]+)\1\s*\)", re.I)


def media_ref(a: re.Match) -> str:
    return html.unescape(a[2] or a[3] or a[4] or "").strip()


def asset_path(deck: Deck, ref: str) -> Path:
    return deck.dir / ref.split("?")[0].split("#")[0]


def media_refs(deck: Deck):
    for tag in MEDIA_TAG.finditer(deck.html):
        for a in MEDIA_ATTR.finditer(tag[0]):
            if a[1].lower() in ("src", "poster", "href", "xlink:href", "srcset"):
                yield tag[1].lower() + ":" + a[1].lower(), media_ref(a)
    for u in CSS_URL.finditer(deck.css):
        yield "css", u[2].strip()


# ───────────────────────── check ─────────────────────────

def run_check(deck: Deck, strict: bool = False) -> tuple[list[str], list[str]]:
    err: list[str] = []
    warn: list[str] = []
    cfg = deck.cfg
    for key in ("title",):
        if not str(cfg.get(key, "")).strip():
            err.append(f"deck.json: {key}이 비어 있다.")
    hud = cfg.get("hud") or {}
    if not str(hud.get("title", "")).strip():
        warn.append("deck.json: hud.title이 비어 있다. 머리글 왼쪽이 빈다.")
    if not str(hud.get("footer", "")).strip():
        warn.append("deck.json: hud.footer가 비어 있다. 바닥글 왼쪽이 빈다.")
    if not str(cfg.get("description", "")).strip():
        warn.append("deck.json: description이 비어 있다.")
    for name, ratio, need, ok in theme_report(deck.theme):
        if not ok:
            warn.append(f"테마 대비가 낮다: {name} {ratio:.2f} (기준 {need})")

    if strict:
        starter = ASSETS / "starter"
        sample = json.loads((starter / "deck.json").read_text(encoding="utf-8"))
        for key in ("title", "description"):
            if cfg.get(key) == sample[key]:
                err.append(f"deck.json: 시작 덱의 {key}을 바꾼다.")
        if re.search(r">\s*덱 제목\s*<", deck.html):
            err.append("시작 덱의 표지나 맺음에 남은 ‘덱 제목’을 바꾼다.")
        if hud.get("footer") == sample["hud"]["footer"]:
            err.append("deck.json: 시작 덱의 hud.footer를 바꾼다.")
        sample_notes = set(re.findall(r'<aside class="nt">(.*?)</aside>',
                                      (starter / "slides.html").read_text(encoding="utf-8"), re.S))
    slides = deck.slides()
    if not slides:
        err.append("장이 없다. <section class=\"slide\" id=\"…\">로 장을 만든다.")
        return err, warn
    if re.search(r"<section\b(?![^>]*\bslide\b)", deck.html):
        warn.append("class에 slide가 없는 <section>이 있다. 덱에 들어가지 않는다.")
    icons = lucide_names()
    hooks = BUILTIN_HOOKS | set(re.findall(r"\b([A-Za-z_]\w*)\s*(?:\(\s*\w+\s*,\s*\w+\s*\)\s*\{|:\s*(?:function|\())", deck.js))
    minfont = int(cfg.get("minFont", 18))
    used_sections = set()
    all_ids = re.findall(r"""\bid\s*=\s*["']([^"']+)["']""", deck.html)
    for d in {i for i in all_ids if all_ids.count(i) > 1}:
        err.append(f"id=\"{d}\"가 여러 번 나온다. id는 덱 전체에서 하나뿐이어야 한다.")
    for n, s in enumerate(slides, 1):
        a, body, sid = s["attrs"], s["body"], s["id"]
        where = f"{n}장({sid or 'id 없음'})"
        if not sid:
            err.append(f"{where}: id가 없다. 주소와 전체 장 보기가 id를 쓴다.")
        elif not re.fullmatch(r"[A-Za-z][\w-]*", sid):
            err.append(f"{where}: id는 영문자로 시작하고 영문·숫자·-·_만 쓴다.")
        if not a.get("data-t", "").strip():
            err.append(f"{where}: data-t(장 이름)가 없다. 전체 장 보기와 노트의 '다음'에 나온다.")
        y = a.get("data-y")
        if y:
            used_sections.add(y)
            if y not in deck.sections:
                err.append(f"{where}: data-y=\"{y}\"가 deck.json의 sections에 없다.")
        elif not any(c in s["cls"] for c in ("cover", "div")):
            warn.append(f"{where}: data-y가 없다. 머리글 오른쪽의 구역 이름이 비어 보인다.")
        tr = a.get("data-tr")
        if tr and tr not in ("depth", "beam", "iris"):
            err.append(f"{where}: data-tr=\"{tr}\"는 없다. depth, beam, iris 가운데 하나를 쓴다.")
        if "data-dark" in a:
            warn.append(f"{where}: data-dark는 쓰지 않는다. 색 면 class({', '.join(DARK_FACES)})를 보고 정한다.")
        hook = a.get("data-hook")
        if hook and hook not in hooks:
            err.append(f"{where}: data-hook=\"{hook}\"가 없다. 덱 폴더의 deck.js에서 window.DECK_HOOKS에 넣는다.")
        note = re.search(r"<aside\b[^>]*class=\"[^\"]*\bnt\b[^\"]*\"[^>]*>(.*?)</aside>", body, re.S)
        if not note or not visible_text("<p>" + note.group(1) + "</p>"):
            (err if strict else warn).append(f"{where}: 발표자 노트(<aside class=\"nt\">)가 없다.")
        elif strict and note[1].strip() in sample_notes:
            err.append(f"{where}: 시작 덱의 예시 노트를 실제 발표 내용으로 바꾼다.")
        if "data-links" in a:
            try:
                pairs = json.loads(a["data-links"])
                assert all(isinstance(p, list) and len(p) == 2 for p in pairs)
            except Exception:
                err.append(f"{where}: data-links가 [[\"#a\",\"#b\"],…] 꼴의 JSON이 아니다.")
            else:
                if 'class="lk"' not in body and "class='lk'" not in body:
                    err.append(f"{where}: data-links가 있는데 <svg class=\"lk\">가 없다.")
                for p in pairs:
                    for sel in p:
                        if sel.startswith("#") and not re.search(r"""\bid\s*=\s*["']%s["']""" % re.escape(sel[1:]), body):
                            err.append(f"{where}: data-links의 {sel}가 이 장에 없다.")
        for ic in re.findall(r"""data-lucide\s*=\s*["']([^"']+)["']""", body):
            if lucide_pascal(ic) not in icons:
                err.append(f"{where}: 아이콘 \"{ic}\"가 Lucide 0.468에 없다. 화면에 아무것도 나오지 않는다.")
        for art in re.findall(r"""data-art\s*=\s*["']([^"']+)["']""", body):
            if art not in ART_KINDS:
                err.append(f"{where}: data-art=\"{art}\"는 없다. {', '.join(sorted(ART_KINDS))} 가운데 하나를 쓴다.")
        for px in re.findall(r"\btext-\[(\d+(?:\.\d+)?)px\]", body):
            if float(px) < minfont:
                warn.append(f"{where}: text-[{px}px]는 뒷자리에서 읽기 어렵다. {minfont}px 이상으로 쓴다.")
        for px in re.findall(r"font-size\s*:\s*(\d+(?:\.\d+)?)px", body):
            if float(px) < minfont:
                warn.append(f"{where}: font-size:{px}px는 뒷자리에서 읽기 어렵다. {minfont}px 이상으로 쓴다.")
        if re.search(r"<script\b", body, re.I):
            err.append(f"{where}: 장 안에 <script>가 있다. 장별 동작은 덱 폴더의 deck.js에 쓴다.")
        if re.search(r"\bTODO\b|\{\{|lorem ipsum", body, re.I):
            (err if strict else warn).append(f"{where}: TODO, {{{{ }}}}, lorem ipsum 같은 채우지 않은 자리가 있다.")
        for cnt in re.findall(r"""class="[^"]*\bcnt\b[^"]*"([^>]*)>""", body):
            m = re.search(r"""data-to\s*=\s*["']([^"']*)["']""", cnt)
            if not m or not re.fullmatch(r"-?\d+(\.\d+)?", m.group(1)):
                err.append(f"{where}: class=\"cnt\"에는 data-to=\"숫자\"가 있어야 한다.")
        chars = len(visible_text(body))
        limit = int(cfg.get("maxChars", 620))
        if chars > limit and "div" not in s["cls"]:
            warn.append(f"{where}: 보이는 글자가 {chars}자다. {limit}자를 넘으면 장을 나눈다.")
        beats = [int(b) for b in re.findall(r"""data-b\s*=\s*["'](\d+)["']""", body)]
        if beats:
            missing = [b for b in range(1 if 0 not in beats else 0, max(beats) + 1) if b not in beats and b != 0]
            if missing:
                warn.append(f"{where}: data-b 단계 {missing}가 비어 있다. 넘겨도 아무 일도 일어나지 않는 단계가 생긴다.")
    if "cover" not in slides[0]["cls"]:
        warn.append("첫 장에 class=\"cover\"가 없다. 표지는 <section class=\"slide cover\" data-hud=\"off\">로 만든다.")
    for k in deck.sections:
        if k not in used_sections:
            warn.append(f"deck.json의 sections.{k}를 쓰는 장이 없다.")

    if re.search(r"@import\b", deck.css, re.I):
        err.append("deck.css의 @import 대신 필요한 스타일을 직접 넣는다.")
    if re.search(r"""\bstyle\s*=\s*(?:"[^"]*\burl\(|'[^']*\burl\()""", deck.html, re.I):
        err.append("style 속성의 url()은 deck.css로 옮긴다.")
    for kind, ref in media_refs(deck):
        if kind.endswith(":srcset"):
            err.append("srcset은 파일에 담지 못한다. img src를 쓴다.")
            continue
        if ref.lower().startswith(("data:", "#")):
            continue
        if not is_local(ref):
            err.append(f"오프라인에서 쓸 수 없는 자료다: {ref[:70]} ({kind}). 덱 폴더에 저장한다.")
            continue
        p = asset_path(deck, ref)
        if not p.resolve().is_relative_to(deck.dir) or Path(ref).is_absolute():
            err.append(f"덱 폴더 안의 상대 경로로 쓴다: {ref}")
        elif kind == "source:src" and p.suffix.lower() in (".mp4", ".webm", ".mov"):
            err.append('<source> 대신 <video src="파일">로 쓴다.')
        elif not p.is_file():
            err.append(f"자료 파일이 없다: {ref} ({kind})")
        elif p.suffix.lower() not in MIME:
            err.append(f"넣을 수 없는 파일 종류다: {ref}. {', '.join(sorted(MIME))} 가운데 하나를 쓴다.")
        elif p.stat().st_size > 12 * 1024 * 1024:
            warn.append(f"{ref}가 {p.stat().st_size / 1048576:.1f}MB다. 결과 파일이 무거워진다. 줄이거나 자른다.")
    for tag in MEDIA_TAG.finditer(deck.html):
        if tag.group(1).lower() == "img" and not re.search(r"\balt\s*=", tag.group(0)):
            warn.append(f"alt가 없는 그림이 있다: {tag.group(0)[:70]}")
    return err, warn


def cmd_check(args) -> int:
    deck = Deck(args.folder)
    err, warn = run_check(deck, args.strict)
    slides = deck.slides()
    for w in warn:
        print(f"경고  {w}")
    for e in err:
        print(f"오류  {e}")
    print(f"\n장 {len(slides)}개, 오류 {len(err)}개, 경고 {len(warn)}개")
    return 1 if err else 0


# ───────────────────────── build ─────────────────────────

def data_uri(p: Path) -> str:
    return f"data:{MIME[p.suffix.lower()]};base64,{base64.b64encode(p.read_bytes()).decode()}"


def font_css(used: set[int]) -> tuple[str, int, int]:
    """쓰인 글자가 든 글꼴 조각만 남긴다."""
    css = (VENDOR / "pretendard.css").read_text(encoding="utf-8")
    faces = ["@font-face" + f for f in css.split("@font-face") if f.strip()]
    keep = []
    for f in faces:
        m = re.search(r"unicode-range:([^;}]+)", f)
        if not m:
            keep.append(f)
            continue
        hit = False
        for part in m.group(1).split(","):
            part = part.strip().upper().replace("U+", "")
            if not part:
                continue
            if "?" in part:
                lo, hi = int(part.replace("?", "0"), 16), int(part.replace("?", "F"), 16)
            elif "-" in part:
                lo, hi = (int(x, 16) for x in part.split("-"))
            else:
                lo = hi = int(part, 16)
            if any(lo <= c <= hi for c in used):
                hit = True
                break
        if hit:
            keep.append(f)
    return "".join(keep), len(keep), len(faces)


def build(deck: Deck, out: Path, embed_font: bool | None = True) -> dict:
    if out.suffix.lower() not in (".html", ".htm") or out == deck.dir / "slides.html" or out.parent == deck.dir / "slides":
        die("결과는 slides.html과 slides/ 밖에 별도 HTML 파일로 저장한다.")
    if out.exists() and any(out.samefile(f) for f in deck.slide_files):
        die("원본 장 파일을 덮어쓸 수 없다.")
    # audit와 shots는 직전 빌드의 글꼴 옵션을 유지한다.
    if out.is_file():
        with out.open("rb") as f:
            header = f.read(65536)
        if b'<meta name="generator" content="html-deck">' not in header:
            die(f"기존 파일을 보호하기 위해 중단했다. 다른 HTML 경로를 지정한다: {out}")
        if embed_font is None:
            embed_font = b"<!-- html-deck:no-font -->" not in header
    elif embed_font is None:
        embed_font = True
    slides_html = deck.html
    custom_css = deck.css
    blobs: list[str] = []
    cache: dict[str, str] = {}
    vids = 0

    def uri(ref: str) -> str:
        if ref not in cache:
            cache[ref] = data_uri(asset_path(deck, ref))
        return cache[ref]

    def fix_tag(m: re.Match) -> str:
        nonlocal vids
        tag, name = m.group(0), m.group(1).lower()

        def fix_attr(a: re.Match) -> str:
            nonlocal vids
            attr, ref = a[1].lower(), media_ref(a)
            if attr not in ("src", "poster", "href", "xlink:href") or not is_local(ref):
                return a.group(0)
            p = asset_path(deck, ref)
            if name == "video" and attr == "src":
                vids += 1
                vid = f"v{vids}"
                blobs.append(f'<script type="application/octet-stream" id="vid-{vid}" data-type="{MIME[p.suffix.lower()]}">'
                             f"{base64.b64encode(p.read_bytes()).decode()}</script>")
                return f'data-vid="{vid}"'
            return f'{a.group(1)}="{uri(ref)}"'
        return MEDIA_ATTR.sub(fix_attr, tag)

    slides_html = MEDIA_TAG.sub(fix_tag, slides_html)
    custom_css = CSS_URL.sub(lambda u: f"url({uri(u[2].strip())})" if is_local(u[2].strip()) else u.group(0), custom_css)

    shell = (ASSETS / "shell.html").read_text(encoding="utf-8")
    base_css = (ASSETS / "deck.css").read_text(encoding="utf-8")
    cfg = deck.cfg
    hud = cfg.get("hud") or {}
    text_for_font = " ".join([deck.html, shell, base_css, deck.css, json.dumps(cfg, ensure_ascii=False), "0123456789"])
    used = {ord(c) for c in html.unescape(text_for_font)}
    fcss, kept, total = font_css(used) if embed_font else ("", 0, 0)
    data = {"sections": deck.sections, "minFont": int(cfg.get("minFont", 18))}
    parts = {
        "LANG": html.escape(cfg.get("lang", "ko"), quote=True),
        "TITLE": html.escape(cfg.get("title", "")),
        "DESC": html.escape(cfg.get("description", ""), quote=True),
        "FONT_CSS": fcss,
        "THEME_CSS": theme_css(deck.theme),
        "BASE_CSS": base_css,
        "CUSTOM_CSS": custom_css.replace("</style", "<\\/style"),
        "TAILWIND": (VENDOR / "tailwind-play.js").read_text(encoding="utf-8"),
        "TW_CONFIG": tw_config(deck.theme),
        "SLIDES": slides_html,
        "HUD_TITLE": html.escape(hud.get("title", "")),
        "HUD_FOOT": html.escape(hud.get("footer", "")),
        "DECK_DATA": json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"),
        "BLOBS": "\n".join(blobs),
        "LUCIDE": (VENDOR / "lucide.min.js").read_text(encoding="utf-8"),
        "CUSTOM_JS": deck.js.replace("</script", "<\\/script"),
        "RUNTIME": (ASSETS / "deck.js").read_text(encoding="utf-8"),
    }
    doc = re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: parts[m.group(1)], shell)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not embed_font:
        doc = doc.replace("<head>", "<head><!-- html-deck:no-font -->", 1)
    # 파일 삭제나 수정 시각이 같은 자료 교체도 반영한다.
    content = doc.encode("utf-8")
    if not out.is_file() or out.read_bytes() != content:
        with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
            staged = Path(tmp) / out.name
            staged.write_bytes(content)
            staged.replace(out)
    return {"out": out, "bytes": len(content), "fonts": (kept, total), "assets": len(cache), "videos": vids,
            "slides": len(deck.slides())}


def cmd_build(args) -> int:
    deck = Deck(args.folder)
    err, warn = run_check(deck, False)
    if err:
        for e in err:
            print(f"오류  {e}")
        print(f"\n오류 {len(err)}개가 있어 만들지 않았다. deck.py check로 다시 본다.")
        return 1
    out = Path(args.out).resolve() if args.out else deck.out
    r = build(deck, out, not args.no_font)
    kept, total = r["fonts"]
    font = f"글꼴 조각 {kept}/{total}" if total else "글꼴 넣지 않음(읽는 PC의 글꼴)"
    print(f"만들었다: {r['out']}")
    print(f"장 {r['slides']}개, {r['bytes'] / 1048576:.2f}MB, {font}, 그림 {r['assets']}개, 영상 {r['videos']}개, 경고 {len(warn)}개")
    if r["bytes"] > 16 * 1048576:
        print("경고  16MB를 넘는다. 아티팩트로 올릴 수 없고 메일로 보내기도 어렵다. 영상과 그림을 줄인다.")
    return 0


# ───────────────────────── Chrome ─────────────────────────

CHROME_NAMES = ["chrome-headless-shell", "google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                "chrome", "microsoft-edge", "brave-browser"]
CHROME_PATHS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                "/Applications/Chromium.app/Contents/MacOS/Chromium",
                "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
                "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def find_chrome() -> str | None:
    env = os.environ.get("HTML_DECK_CHROME") or os.environ.get("DOU_DOCS_CHROME")
    if env:
        return env if Path(env).exists() or shutil.which(env) else None
    for n in CHROME_NAMES:
        if shutil.which(n):
            return shutil.which(n)
    for p in CHROME_PATHS:
        if Path(p).exists():
            return p
    for root in (Path.home() / "Library/Caches/ms-playwright", Path.home() / ".cache/ms-playwright"):
        for pat in ("chromium_headless_shell-*/*/chrome-headless-shell", "chromium-*/chrome-linux*/chrome",
                    "chromium-*/chrome-mac*/*.app/Contents/MacOS/*"):
            hits = sorted(root.glob(pat))
            if hits:
                return str(hits[-1])
    return None


def chrome_run(chrome: str, extra: list[str], url: str, w: int = 1920, h: int = 1080, budget: int = 9000,
               timeout: int = 120) -> subprocess.CompletedProcess:
    with tempfile.TemporaryDirectory(prefix="html-deck-") as prof:
        cmd = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
               "--mute-audio", "--force-device-scale-factor=1", f"--user-data-dir={prof}", f"--window-size={w},{h}",
               f"--virtual-time-budget={budget}", "--run-all-compositor-stages-before-draw", *extra, url]
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as e:
            die(f"Chrome을 실행하지 못했다: {e}")


def need_chrome() -> str:
    chrome = find_chrome()
    if not chrome:
        print("건너뛰었다. Chrome 계열 브라우저를 찾지 못했다. 경로를 HTML_DECK_CHROME에 넣으면 그 브라우저를 쓴다.")
        sys.exit(3)
    return chrome


def built_file(deck: Deck, args) -> Path:
    out = Path(args.out).resolve() if getattr(args, "out", None) else deck.out
    err, _ = run_check(deck)
    if err:
        for e in err:
            print(f"오류  {e}")
        die("오류가 있어 만들지 못했다.")
    build(deck, out, embed_font=None)
    return out


AUDIT_KO = {"outside": "무대(1920x1080) 밖으로 나감", "overflow": "카드나 칸 밖으로 넘침", "clipped": "글이 잘림",
            "footer": "바닥글 자리와 겹침", "small": "글자가 작음", "icon": "아이콘이 그려지지 않음", "image": "그림이 열리지 않음"}
AUDIT_HARD = {"outside", "overflow", "clipped", "icon", "image"}


def cmd_audit(args) -> int:
    deck = Deck(args.folder)
    out = built_file(deck, args)
    chrome = need_chrome()
    r = chrome_run(chrome, ["--dump-dom"], out.as_uri() + "?audit", budget=12000)
    m = re.search(r'<script type="application/json" id="deck-audit">(.*?)</script>', r.stdout, re.S)
    if not m:
        print("점검 결과를 읽지 못했다. 브라우저가 문서를 끝까지 열지 못했다.")
        if r.stderr.strip():
            print(r.stderr.strip()[-600:])
        return 2
    rows = json.loads(m.group(1))
    if r.returncode or [row["id"] for row in rows] != [s["id"] for s in deck.slides()]:
        die("Chrome 점검이 끝나지 않았거나 장 목록이 다르다. 다시 빌드하고 확인한다.")
    hard = soft = 0
    for row in rows:
        if not row["issues"]:
            continue
        print(f"{row['i']:>2}장 {row['id']} · {row['t']}")
        for it in row["issues"]:
            is_hard = it["type"] in AUDIT_HARD
            hard += is_hard
            soft += not is_hard
            px = f" {it['px']}px" if it["px"] else ""
            print(f"    {'오류' if is_hard else '경고'}  {AUDIT_KO.get(it['type'], it['type'])}{px}: {it['el']}")
    print(f"\n장 {len(rows)}개를 쟀다. 오류 {hard}개, 경고 {soft}개")
    if hard:
        print("넘친 장은 글을 줄이거나, 칸 수를 바꾸거나, 장을 나눈다. 글자를 줄여서 맞추지 않는다.")
    return 1 if hard else 0


def cmd_shots(args) -> int:
    deck = Deck(args.folder)
    out = built_file(deck, args)
    chrome = need_chrome()
    dest = Path(args.dir).resolve() if args.dir else deck.dir / "shots"
    dest.mkdir(parents=True, exist_ok=True)
    slides = deck.slides()
    if args.grid:
        jobs = [(f"grid-{p}.png", f"?shot&grid={p}") for p in range(1, (len(slides) + 8) // 9 + 1)]
    else:
        only = {x.strip() for x in args.only.split(",")} if args.only is not None else None
        if only:
            unknown = only - {s["id"] for s in slides} - {str(i) for i in range(1, len(slides) + 1)}
            if unknown:
                die(f"장 id나 번호를 확인한다: {sorted(unknown)}")
        jobs = [(f"{i:02d}-{s['id']}.png", "?shot#" + s["id"]) for i, s in enumerate(slides, 1)
                if not only or s["id"] in only or str(i) in only]
    failed = 0
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        for filename, query in jobs:
            png = Path(tmp) / filename
            result = chrome_run(chrome, [f"--screenshot={png}"], out.as_uri() + query,
                                budget=7000 if args.grid else 5000)
            if result.returncode or not png.is_file() or not png.stat().st_size:
                failed += 1
                print(f"찍지 못했다: {filename} {result.stderr.strip()[-300:]}", file=sys.stderr)
                continue
            png.replace(dest / filename)
            print(dest / filename)
    return 1 if failed else 0


# ───────────────────────── init, theme ─────────────────────────

def cmd_init(args) -> int:
    dest = Path(args.folder).resolve()
    if args.theme:
        resolve_theme(args.theme)
    starter = ASSETS / "starter"
    copies = [(f, dest / f.relative_to(starter)) for f in sorted(starter.rglob("*")) if f.is_file()]
    for _, target in copies:
        if not target.resolve().is_relative_to(dest):
            die(f"덱 폴더 밖으로 연결된 경로다: {target}")
        if target.exists() and not args.force:
            die(f"{target}가 이미 있다. 덮어쓰려면 --force를 준다.")
    for source, target in copies:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    cfg = json.loads((dest / "deck.json").read_text(encoding="utf-8"))
    if args.title:
        cfg["title"] = args.title
        cfg.setdefault("hud", {})["title"] = args.title
    if args.theme:
        cfg["theme"] = args.theme
    (dest / "deck.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"시작 덱을 만들었다: {dest}")
    print("deck.json(제목, 머리글, 구역, 테마)과 slides.html(장)을 고친 뒤 deck.py build를 실행한다.")
    return 0


def cmd_theme(args) -> int:
    if args.list:
        for name, t in load_presets().items():
            print(f"{name}: {t.get('note', '')}")
            print("   " + "  ".join(f"{k}={t[k]}" for k in ("cover", "deep", "brand", "tint", "accent")))
        return 0
    if not args.brand:
        die("--brand '#rrggbb'를 준다. 있는 테마를 보려면 --list.")
    try:
        t = derive_theme(rgb_hex(*hex_rgb(args.brand)), rgb_hex(*hex_rgb(args.accent)) if args.accent else None,
                         rgb_hex(*hex_rgb(args.deep)) if args.deep else None)
    except ValueError as e:
        die(str(e))
    print("deck.json의 \"theme\"에 넣는다:\n")
    print(json.dumps(t, ensure_ascii=False, indent=2))
    print("\n대비(WCAG):")
    for name, ratio, need, ok in theme_report(t):
        print(f"  {'통과' if ok else '낮음'}  {ratio:5.2f} (기준 {need})  {name}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="deck.py", description="파일 하나짜리 HTML 발표 덱을 만든다.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="시작 덱을 복사한다")
    p.add_argument("folder"); p.add_argument("--title"); p.add_argument("--theme"); p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("theme", help="색 한두 개로 테마 값을 만든다")
    p.add_argument("--brand"); p.add_argument("--accent"); p.add_argument("--deep"); p.add_argument("--list", action="store_true")
    p.set_defaults(fn=cmd_theme)
    p = sub.add_parser("check", help="글과 자료를 검사한다")
    p.add_argument("folder"); p.add_argument("--strict", action="store_true", help="노트 누락, TODO, 시작 덱 예시도 오류로 본다")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("build", help="HTML 한 파일을 만든다")
    p.add_argument("folder"); p.add_argument("--out"); p.add_argument("--no-font", action="store_true")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("audit", help="Chrome으로 넘침과 작은 글자를 잰다")
    p.add_argument("folder"); p.add_argument("--out")
    p.set_defaults(fn=cmd_audit)
    p = sub.add_parser("shots", help="장마다 PNG로 찍는다")
    p.add_argument("folder"); p.add_argument("--out"); p.add_argument("--dir")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--only")
    mode.add_argument("--grid", action="store_true")
    p.set_defaults(fn=cmd_shots)
    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())

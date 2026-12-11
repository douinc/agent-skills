import argparse
import html
import importlib
import pathlib
import re
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent
ASSETS = SCRIPTS.parent / "assets"
STYLE_SLOTS = {
    "dou-theme": ASSETS / "dou-docs-theme.css",
    "dou-components": ASSETS / "dou-docs-components.css",
}
CODE_BLOCK = re.compile(
    r'(<pre\b(?=[^>]*\bclass="[^"]*\bdou-code\b)(?=[^>]*\bdata-lang="([^"]+)")[^>]*>)(.*?)(</pre>)',
    re.S,
)
TOKEN_SPAN = re.compile(r'</?span\b[^>]*>')
PLACEHOLDER = re.compile(r"\{\{[^{}]*\}\}")


def optional_tool(module_name, package):
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    try:
        return importlib.import_module(module_name)
    except ModuleNotFoundError as missing:
        if (missing.name or "").split(".")[0] != package:
            raise
        return None


def with_current_styles(document, notes):
    for slot_id, css_path in STYLE_SLOTS.items():
        slot = re.compile(rf'(<style id="{slot_id}">).*?(</style>)', re.S)
        if not slot.search(document):
            notes.append(f'<style id="{slot_id}"> 자리가 없어 {css_path.name}을 넣지 않았다.')
            continue
        css = css_path.read_text(encoding="utf-8").strip()
        document = slot.sub(lambda found: f"{found.group(1)}\n{css}\n{found.group(2)}", document, count=1)
    return document


def with_colored_code(document, notes):
    blocks = CODE_BLOCK.findall(document)
    if not blocks:
        return document
    highlight = optional_tool("highlight", "pygments")
    if not highlight:
        notes.append("Pygments가 없어 코드에 문법 색을 넣지 않았다. 설치: python3 -m pip install pygments")
        return document
    languages = [language for _, language, _, _ in blocks]
    unknown = sorted({language for language in languages if not highlight.is_known_language(language)})
    if unknown:
        notes.append(f"모르는 data-lang이라 색을 넣지 않은 코드 블록이 있다: {', '.join(unknown)}")

    def colored(block):
        opening, language, inner, closing = block.groups()
        if language in unknown:
            return block.group(0)
        code = html.unescape(TOKEN_SPAN.sub("", inner))
        return opening + highlight.highlight_block(code, language) + closing

    notes.append(f"코드 블록 {sum(language not in unknown for language in languages)}개에 문법 색을 넣었다.")
    return CODE_BLOCK.sub(colored, document)


def with_embedded_fonts(document, notes):
    embed_fonts = optional_tool("embed_fonts", "fontTools")
    if not embed_fonts:
        notes.append("fontTools가 없어 글꼴을 넣지 않았다. 읽는 PC의 글꼴로 보인다. 설치: python3 -m pip install fonttools")
        return document
    missing = embed_fonts.missing_font_files()
    if missing:
        notes.append(f"글꼴 파일이 없어 글꼴을 넣지 않았다: {', '.join(missing)}")
        return document
    notes.append("글꼴 Dou Sans와 Dou Mono를 쓰인 글자만 넣었다.")
    return embed_fonts.with_fonts(document)


def render(document, styles_only):
    notes = []
    document = with_current_styles(document, notes)
    if not styles_only:
        document = with_colored_code(document, notes)
        document = with_embedded_fonts(document, notes)
        left = len(PLACEHOLDER.findall(document))
        if left:
            notes.append(f"채우지 않은 자리표 {{{{ }}}}가 {left}개 남았다.")
    return document, notes


def main():
    parser = argparse.ArgumentParser(description="채운 양식 HTML에 테마 CSS, 문법 색, 글꼴을 넣어 파일 하나로 쓴다.")
    parser.add_argument("source", type=pathlib.Path, help="채운 양식 HTML")
    parser.add_argument("target", type=pathlib.Path, help="결과 HTML. source와 같아도 된다")
    parser.add_argument("--styles-only", action="store_true", help="테마 CSS와 부품 CSS만 새로 넣는다")
    args = parser.parse_args()
    document, notes = render(args.source.read_text(encoding="utf-8"), args.styles_only)
    args.target.write_text(document, encoding="utf-8")
    print(f"{args.target}: {len(document.encode('utf-8')) // 1024} KB")
    for note in notes:
        print(f"  {note}")


if __name__ == "__main__":
    sys.exit(main())

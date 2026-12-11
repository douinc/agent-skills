import base64
import pathlib
import re
import subprocess
import sys
import tempfile

from fontTools.ttLib import TTFont

FONT_DIR = pathlib.Path(__file__).resolve().parent.parent / "assets" / "fonts"
ALWAYS = "".join(chr(c) for c in range(0x20, 0x7F)) + "·…“”‘’→←↑↓✓×±°㎡"
SLOT = re.compile(r'(<style id="dou-fonts">).*?(</style>)', re.S)
FAMILIES = [
    {
        "family": "Dou Sans",
        "source_names": ["Pretendard"],
        "source_joined": [],
        "weights": {400: "Pretendard-Regular.otf", 600: "Pretendard-SemiBold.otf", 700: "Pretendard-Bold.otf"},
        "notice": (
            "/* Dou Sans is a subset of Pretendard, Copyright (c) 2021 Kil Hyung-jin "
            "(https://github.com/orioncactus/pretendard), licensed under the SIL Open Font License 1.1 "
            "(https://openfontlicense.org). Renamed because 'Pretendard' is a Reserved Font Name. */"
        ),
    },
    {
        "family": "Dou Mono",
        "source_names": ["Monaspace Neon", "Monaspace", "Neon"],
        "source_joined": ["MonaspaceNeon"],
        "weights": {400: "MonaspaceNeon-Regular.otf", 700: "MonaspaceNeon-Bold.otf"},
        "notice": (
            "/* Dou Mono is a subset of Monaspace Neon, Copyright (c) 2023, GitHub "
            "(https://github.com/githubnext/monaspace), licensed under the SIL Open Font License 1.1 "
            "(https://openfontlicense.org). Renamed because 'Monaspace' and 'Neon' are Reserved Font Names. */"
        ),
    },
]
RENAMED_NAME_IDS = (1, 3, 4, 6, 16, 17, 18, 21, 22, 25)
KEPT_NAME_IDS = "0,1,2,3,4,5,6,7,13,14,16,17"


def used_characters(document):
    without_data = re.sub(r"url\(data:[^)]*\)", "", document)
    return "".join(sorted(set(without_data) | set(ALWAYS)))


def subset(font_path, text, workdir, family):
    text_file = workdir / "chars.txt"
    text_file.write_text(text, encoding="utf-8")
    out = workdir / (font_path.stem + ".woff")
    subprocess.run(
        [sys.executable, "-m", "fontTools.subset", str(font_path), f"--text-file={text_file}", "--flavor=woff",
         "--layout-features=*", f"--name-IDs={KEPT_NAME_IDS}", f"--output-file={out}"],
        check=True, capture_output=True,
    )
    rename_family(out, family)
    return out.read_bytes()


def renamed(text, family, joined):
    joined_family = family["family"].replace(" ", "")
    for source in family["source_joined"]:
        text = text.replace(source, joined_family)
    for source in family["source_names"]:
        text = text.replace(source, joined_family if joined else family["family"])
    return text


def rename_family(path, family):
    font = TTFont(path, recalcTimestamp=False)
    for record in font["name"].names:
        if record.nameID in RENAMED_NAME_IDS:
            record.string = renamed(record.toUnicode(), family, record.nameID in (6, 25))
    if "CFF " in font:
        cff = font["CFF "].cff
        cff.fontNames = [renamed(name, family, True) for name in cff.fontNames]
        top = cff.topDictIndex[0]
        for field in ("FamilyName", "FullName"):
            value = getattr(top, field, None)
            if value:
                setattr(top, field, renamed(value, family, False))
    font.flavor = "woff"
    font.save(path)


def font_faces(text):
    rules = []
    with tempfile.TemporaryDirectory() as tmp:
        workdir = pathlib.Path(tmp)
        for family in FAMILIES:
            rules.append(family["notice"])
            for weight, name in family["weights"].items():
                data = base64.b64encode(subset(FONT_DIR / name, text, workdir, family)).decode("ascii")
                rules.append(
                    f"@font-face{{font-family:'{family['family']}';font-style:normal;font-display:block;"
                    f"font-weight:{weight};src:url(data:font/woff;base64,{data}) format('woff')}}"
                )
    return "".join(rules)


def missing_font_files():
    return [name for family in FAMILIES for name in family["weights"].values() if not (FONT_DIR / name).is_file()]


def with_fonts(document):
    css = font_faces(used_characters(document))
    if SLOT.search(document):
        return SLOT.sub(lambda slot: slot.group(1) + css + slot.group(2), document, count=1)
    block = f'<style id="dou-fonts">{css}</style>'
    if "</head>" in document:
        return document.replace("</head>", block + "</head>", 1)
    return re.sub(r"(<body\b)", lambda body: block + body.group(1), document, count=1)


def main():
    if len(sys.argv) != 3:
        sys.exit("쓰는 법: embed_fonts.py <입력.html> <출력.html>")
    source, target = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    document = with_fonts(source.read_text(encoding="utf-8"))
    target.write_text(document, encoding="utf-8")
    print(f"{target.name}: 글꼴 Dou Sans와 Dou Mono를 넣었다. 파일 {len(document.encode('utf-8')) // 1024} KB")


if __name__ == "__main__":
    main()

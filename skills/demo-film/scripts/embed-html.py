"""영상 한 편을 품은 HTML 한 장을 만든다(외부 파일 없이 열린다). deliver.sh 가 부른다.

사용: python3 -I embed-html.py <영상.mp4> <포스터.jpg> <결과.html> [--title 제목] [--notes 노트.md]
노트.md: "# 부제" 한 줄(선택), "## 제목" 과 "- 항목" 으로 된 짧은 절들(이번 판에서 바뀐 점, 알아 둘 점 등). 그 밖의 줄은 문단.
밝은 배경에 고정하고 글자는 17px 이상으로 둔다. 20MB 가 넘으면 경고한다(문서 아카이브 한도).
"""
import base64
import html
import pathlib
import subprocess
import sys

args = sys.argv[1:]
video, poster, out = map(pathlib.Path, args[:3])
title = args[args.index("--title") + 1] if "--title" in args else video.stem
notes = pathlib.Path(args[args.index("--notes") + 1]).read_text(encoding="utf-8") if "--notes" in args else ""
seconds = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout)
width, height = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True).stdout.strip().split(",")

sub, sections = "", []  # sections: [제목 | None, [블록 html…]]
for line in notes.splitlines():
    text = html.escape(line.strip()).replace("**", "")
    if not text:
        continue
    if line.startswith("# "):
        sub = text[2:]
        continue
    if line.startswith("## "):
        sections.append([text[3:], []])
        continue
    if not sections:
        sections.append([None, []])
    blocks = sections[-1][1]
    if line.lstrip().startswith("- "):
        if blocks and blocks[-1].startswith("<ul>"):
            blocks[-1] = blocks[-1][:-5] + f"<li>{text[2:]}</li></ul>"
        else:
            blocks.append(f"<ul><li>{text[2:]}</li></ul>")
    else:
        blocks.append(f"<p>{text}</p>")
body = [f"<section>{f'<h2>{head}</h2>' if head else ''}{''.join(blocks)}</section>" for head, blocks in sections]

meta = f"{int(seconds // 60)}분 {round(seconds % 60)}초 · 재생용 사본 {width}×{height}"
page = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>{html.escape(title)}</title>
<style>body{{margin:0;background:#f6f7f9;color:#111;font-family:"Pretendard","Noto Sans KR",system-ui,sans-serif;font-size:17px;line-height:1.6}}
main{{max-width:1200px;margin:0 auto;padding:32px 20px 48px}}h1{{font-size:28px;margin:0 0 6px}}p.sub{{color:#444;margin:0 0 20px}}
video{{width:100%;border-radius:10px;background:#000;box-shadow:0 4px 18px rgb(0 0 0/12%)}}
ul{{padding-left:20px;color:#333}}section{{margin-top:24px;background:#fff;border:1px solid #e3e5e8;border-radius:10px;padding:16px 22px}}h2{{font-size:19px;margin:0 0 8px}}</style></head>
<body><main><h1>{html.escape(title)}</h1>
<p class="sub">{(sub + " · ") if sub else ""}{meta}</p>
<video controls preload="metadata" playsinline poster="data:image/jpeg;base64,{base64.b64encode(poster.read_bytes()).decode()}"><source type="video/mp4" src="data:video/mp4;base64,{base64.b64encode(video.read_bytes()).decode()}"></video>
{"".join(body)}
</main></body></html>"""
out.write_text(page, encoding="utf-8")
size = out.stat().st_size / 1e6
print(f"{out.name} {size:.1f}MB" + ("  ← 20MB 넘음: deliver.sh 의 HTML 예산(14MB)을 낮춘다" if size > 20 else ""))

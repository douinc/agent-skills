"""조립한 index.html 에서 말소리(내레이션·대사)가 비는 구간과 겹치는 구간을 찾는다.

사용: python3 -I audio-gaps.py <index.html> [--max-gap 6] [--max-tail 8] [--min-overlap 0.15]
  말소리: data-kind="voice" 인 <audio> (assemble.mjs 가 붙인다). kind 가 없는 오래된 구성은 효과음·음악 이름(click, whoosh, chime, music, bed, sfx)을 뺀 나머지로 본다.
  마지막 말 뒤 끝 화면은 --max-tail 초까지 봐준다. 그 밖에 말 없이 비워 둔 구간도 걸린다. 의도한 빈틈이면 보고에 그렇다고 적는다.
출력: 겹침(두 말이 동시에 들림), 긴 빈틈(--max-gap 초보다 김), 그리고 영상 길이 대비 말이 덮는 비율. 문제가 있으면 종료 코드 1.
"""
import re
import sys

args = sys.argv[1:]
html = open(args[0], encoding="utf-8").read()
max_gap = float(args[args.index("--max-gap") + 1]) if "--max-gap" in args else 6.0
max_tail = float(args[args.index("--max-tail") + 1]) if "--max-tail" in args else 8.0
min_overlap = float(args[args.index("--min-overlap") + 1]) if "--min-overlap" in args else 0.15
NOT_VOICE = re.compile(r"click|whoosh|chime|music|bed|sfx|ambience|room", re.I)

root = re.search(r'data-composition-id="[^"]+"[^>]*data-duration="([\d.]+)"', html)
total = float(root.group(1)) if root else None
clips = []
for tag in re.findall(r"<audio\b[^>]*>", html):
    attr = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
    kind = attr.get("data-kind")
    if kind and kind != "voice":
        continue
    if not kind and NOT_VOICE.search(attr.get("src", "")):
        continue
    start = float(attr["data-start"])
    clips.append((start, start + float(attr["data-duration"]), attr.get("src", "").split("/")[-1]))
clips.sort()

problems = 0
for (a0, a1, an), (b0, b1, bn) in zip(clips, clips[1:]):
    if a1 - b0 >= min_overlap:
        problems += 1
        print(f"겹침  {b0:7.2f}초  {an} 이 끝나기 {a1 - b0:.2f}초 전에 {bn} 시작")
cursor, covered = 0.0, 0.0
for start, end, name in clips:
    if start - cursor > max_gap:
        problems += 1
        print(f"빈틈  {cursor:7.2f}–{start:7.2f}초 ({start - cursor:.1f}초) 다음 말: {name}")
    covered += max(0.0, end - max(start, cursor))
    cursor = max(cursor, end)
if total and total - cursor > max_tail:
    problems += 1
    print(f"빈틈  {cursor:7.2f}–{total:7.2f}초 ({total - cursor:.1f}초) 끝까지 말 없음")
if total:
    print(f"말소리 {len(clips)}개 · 영상 {total:.1f}초 중 {covered:.1f}초({covered / total:.0%})를 덮음")
print("문제 없음" if not problems else f"확인할 곳 {problems}곳")
sys.exit(1 if problems else 0)

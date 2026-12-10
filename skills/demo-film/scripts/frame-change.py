"""영상의 한 영역이 언제 바뀌는지 잰다. 화면이 촬영 기록(DOM 기준 표시)보다 늦게 그려졌는지 확인할 때 쓴다.

사용: python3 -I frame-change.py <영상> <부터 초> <까지 초> [--box x,y,w,h] [--step 0.1] [--ref 끝|처음]
  --box   영상 화소 기준 영역(2배 화소로 찍었으면 CSS 좌표 × 2). 생략하면 화면 전체.
  --ref   비교 기준. 처음(기본): 부터 시각의 화면과 달라지는 첫 시각.  끝: 까지 시각의 화면과 같아지는 첫 시각.
출력: 바뀐 시각과 차이 크기. 표시(mark) 시각과 비교해 늦은 만큼을 patch.json 의 shift 에 넣는다.
예: 카드가 뜬 표시가 106.9초인데 이 도구가 114.9초에 바뀌었다고 하면 { "shift": { "center/history": 8.0 } }.
"""
import subprocess
import sys

args = sys.argv[1:]
video, start, end = args[0], float(args[1]), float(args[2])
box = [int(v) for v in args[args.index("--box") + 1].split(",")] if "--box" in args else None
step = float(args[args.index("--step") + 1]) if "--step" in args else 0.1
ref_mode = args[args.index("--ref") + 1] if "--ref" in args else "처음"
W, H = 160, 90


def grab(t: float) -> bytes:
    crop = f"crop={box[2]}:{box[3]}:{box[0]}:{box[1]}," if box else ""
    return subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1", "-vf", f"{crop}scale={W}:{H},format=gray",
                           "-f", "rawvideo", "-"], capture_output=True, check=True).stdout


def diff(a: bytes, b: bytes) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))


reference = grab(start if ref_mode == "처음" else end)
t, last = start, None
while t <= end + 1e-6:
    d = diff(reference, grab(t))
    if ref_mode == "처음" and d >= 2.0:
        print(f"{t:.2f}초에 바뀜 (차이 {d:.1f})")
        sys.exit(0)
    if ref_mode == "끝" and d < 1.0:
        print(f"{t:.2f}초부터 끝 화면과 같음 (차이 {d:.1f})")
        sys.exit(0)
    last = d
    t = round(t + step, 3)
print(f"{start:.2f}–{end:.2f}초 사이에 바뀌지 않음 (마지막 차이 {last:.1f})")
sys.exit(1)

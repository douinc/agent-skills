#!/usr/bin/env bash
# 렌더한 원본(1920×1080)에서 공유용 파일을 만든다. 원본은 건드리지 않는다.
# 사용: bash deliver.sh <원본.mp4> [결과 폴더] [--html 노트.md] [--title 제목]
# 결과(<이름> = 원본 파일 이름):
#   <이름>.html              영상을 data URI 로 품은 HTML 한 장(문서 아카이브 업로드용). 20MB 한도에 맞게 1600×900, 2-pass 로 줄인다.
#   <이름>-discord.mp4       Discord 무료 한도(10MB)에 맞춘 720p.
#   <이름>-discord-hq.mp4    1080p 고화질(한국어 작은 글자가 또렷하다. 25MB 안팎). 서버 부스트·Nitro 한도 안이면 이걸 올린다.
#   <이름>-poster.jpg        HTML 포스터(가장 보여 주고 싶은 장면 시각: POSTER_AT, 기본 영상 가운데).
# 끝에 파일마다 해상도·길이·크기·소리 크기(LUFS)를 적는다. HTML 은 base64 로 1.34배가 되므로 영상 예산을 그만큼 줄여 잡는다.
set -euo pipefail
src="$(realpath "$1")"; shift
out="$(dirname "$src")"; [[ $# -gt 0 && "$1" != --* ]] && { out="$(realpath "$1")"; shift; }
notes=""; title=""
while [[ $# -gt 0 ]]; do case "$1" in --html) notes="$2"; shift 2;; --title) title="$2"; shift 2;; *) shift;; esac; done
here="$(cd "$(dirname "$0")" && pwd)"
name="$(basename "${src%.*}")"; mkdir -p "$out"
dur="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$src")"
work="$(mktemp -d)"; trap 'rm -rf "$work"' EXIT
# 목표 크기(MB)와 오디오 비트레이트로 비디오 비트레이트(k)를 계산한다. 여유 6%.
# 원본보다 높은 비트레이트로 키우지 않는다(짧고 단순한 영상은 원본이 이미 작다).
srckbps="$(python3 -c "import os;print(int(os.path.getsize('$src') * 8 / 1000 / $dur))")"
vbit() { python3 -c "print(max(150, min($srckbps, int($1 * 8 * 1024 * 0.94 / $dur - $2))))"; }
twopass() { # <입력> <출력> <scale> <비디오k> <오디오k>
  ( cd "$work" && ffmpeg -v error -y -i "$1" -vf "scale=$3:flags=lanczos" -c:v libx264 -preset slow -b:v "$4k" -pass 1 -passlogfile p -an -f mp4 /dev/null \
    && ffmpeg -v error -y -i "$1" -vf "scale=$3:flags=lanczos" -c:v libx264 -preset slow -b:v "$4k" -pass 2 -passlogfile p -c:a aac -b:a "$5k" -movflags +faststart "$2" )
}
# 1) HTML 용(문서 20MB 한도 → 영상 약 14MB)
twopass "$src" "$work/embed.mp4" 1600:900 "$(vbit 14.0 80)" 80
ffmpeg -v error -y -ss "${POSTER_AT:-$(python3 -c "print($dur / 2)")}" -i "$src" -frames:v 1 -vf scale=1280:-1 -q:v 5 "$out/$name-poster.jpg"
python3 -I "$here/embed-html.py" "$work/embed.mp4" "$out/$name-poster.jpg" "$out/$name.html" --title "${title:-$name}" ${notes:+--notes "$notes"}
# 2) Discord 10MB
twopass "$src" "$out/$name-discord.mp4" 1280:720 "$(vbit 9.6 64)" 64
# 3) Discord 고화질 1080p (CRF + 상한)
ffmpeg -v error -y -i "$src" -c:v libx264 -preset slow -crf 26 -maxrate 2200k -bufsize 4400k -c:a aac -b:a 128k -movflags +faststart "$out/$name-discord-hq.mp4"
for f in "$src" "$out/$name-discord.mp4" "$out/$name-discord-hq.mp4" "$out/$name.html"; do
  size="$(python3 -c "import os;print(f'{os.path.getsize(\"$f\")/1e6:.1f}MB')")"
  if [[ "$f" == *.html ]]; then echo "$(basename "$f")  $size"; continue; fi
  info="$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$f" | tr ',' 'x')"
  lufs="$(ffmpeg -hide_banner -i "$f" -af ebur128 -f null - 2>&1 | awk '/I:/{v=$2} END{print v}')"
  echo "$(basename "$f")  $info  ${dur%.*}초  $size  ${lufs}LUFS"
done

#!/usr/bin/env bash
# 조립에 쓰는 기본 효과음을 ffmpeg 로 만든다(크레딧 0, 저작권 걱정 없음).
#   click.wav  누름(assemble 이 누를 때마다 깐다)   whoosh.wav  장면 넘김   chime.wav  알림·확정 같은 상태 변화
# 사용: bash sfx.sh <프로젝트 assets/audio 폴더>   이미 있는 파일은 두고 없는 것만 만든다.
# 더 실감 나는 효과음(사이렌, 매장 소음 등)은 생성 모델로 만든다(references/voice.md "효과음·배경음악").
set -euo pipefail
dir="$1"; mkdir -p "$dir"
make() { [[ -f "$dir/$1" ]] && { echo "있음 $1"; return; }; ffmpeg -v error -y "${@:2}" -ar 48000 -ac 1 "$dir/$1"; echo "만듦 $1"; }
# 짧고 마른 딸깍: 높은 대역 잡음을 25ms 만 내고 빠르게 줄인다.
make click.wav -f lavfi -i "anoisesrc=d=0.06:c=white:a=0.6" -af "highpass=f=1800,lowpass=f=7000,afade=t=out:st=0.004:d=0.03,volume=0.9"
# 바람 지나가는 소리: 분홍 잡음을 대역 필터로 훑고 앞뒤를 부드럽게.
make whoosh.wav -f lavfi -i "anoisesrc=d=0.5:c=pink:a=0.5" -af "bandpass=f=900:width_type=o:w=2,afade=t=in:d=0.18,afade=t=out:st=0.22:d=0.28,volume=0.8"
# 맑은 두 음 알림(E6 → A6).
make chime.wav -f lavfi -i "sine=f=1318.5:d=0.9" -f lavfi -i "sine=f=1760:d=0.9" -filter_complex \
  "[0]afade=t=out:st=0.02:d=0.85[a];[1]adelay=110,afade=t=out:st=0.13:d=0.75[b];[a][b]amix=inputs=2:normalize=0,volume=0.35"

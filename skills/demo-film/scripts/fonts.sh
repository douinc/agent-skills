#!/usr/bin/env bash
# 조립 글꼴(Pretendard Medium·SemiBold·ExtraBold, SIL OFL)을 프로젝트 assets/fonts 에 받는다. 이미 있으면 둔다.
# 사용: bash fonts.sh <프로젝트 assets/fonts 폴더>
# 렌더 기계에 깔린 글꼴에 기대면 기계마다 자막 모양·줄바꿈이 달라진다. 글꼴 파일을 프로젝트에 넣어 두면 어디서 렌더해도 같다.
set -euo pipefail
dir="$1"; mkdir -p "$dir"
base="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/public/static"
for weight in Medium SemiBold ExtraBold; do
  file="Pretendard-$weight.otf"
  [[ -s "$dir/$file" ]] && { echo "있음 $file"; continue; }
  curl -fsSL "$base/$file" -o "$dir/$file" && echo "받음 $file"
done

#!/usr/bin/env bash
# 내레이션을 줄마다 합성해 영상 재료(assets/audio/<id>.wav)로 다듬는다: 앞뒤 빈 소리 자르기 → 소리 크기 맞추기 → 아주 짧은 페이드.
# 사용: bash narration.sh <프로젝트 assets/audio 폴더> <모델> <목소리> <지시문 파일> <줄 파일>
#   줄 파일: 한 줄에 "id|읽을 글". 읽을 글은 발음대로 적는다(SaaS → 사스 같은 발음 사전은 references/voice.md).
#   id 는 장면 목록 audio[].file 의 이름이 된다(예: n-s05 → n-s05.wav). 이미 있으면 OVERWRITE=1 일 때만 다시 만든다.
# 출력: 줄마다 "id 길이(초)". 이 길이로 자막 dur 와 장면 길이를 맞춘다.
# 소리 크기: 내레이션 -17.5 LUFS, 피크 -2 dBTP. 대사(인물)는 -17, 배경음악은 assemble 의 volume 0.12~0.16 이 이 기준에 맞춘 값이다.
set -euo pipefail
dir="$1"; model="$2"; voice="$3"; instr="$(cat "$4")"; lines="$5"
here="$(cd "$(dirname "$0")" && pwd)"
raw="$dir/.raw"; mkdir -p "$raw"
while IFS='|' read -r id text; do
  [[ -z "$id" || "$id" == \#* ]] && continue
  out="$dir/$id.wav"
  if [[ -f "$out" && -z "${OVERWRITE:-}" ]]; then echo "$id (있음) $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out")"; continue; fi
  ext=mp3; [[ "$model" =~ ^(google|heygen)/ ]] && ext=wav
  node "$here/tts.mjs" "$raw/$id.$ext" "$model" "$voice" "$instr" "$text" >/dev/null </dev/null
  ffmpeg -v error -y -i "$raw/$id.$ext" -af "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse,loudnorm=I=-17.5:TP=-2,afade=t=in:d=0.02,areverse,afade=t=in:d=0.03,areverse" -ar 48000 -ac 1 "$out"
  echo "$id $(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out")"
done < "$lines"

#!/usr/bin/env bash
# 같은 대사를 여러 모델·목소리로 합성해 시안을 고르게 한다. 고른 뒤에는 narration.sh 나 voice-take.sh 로 본 녹음을 만든다.
# 사용: bash voice-cast.sh <결과 폴더> <지시문 파일> <대사 파일> "<모델>|<목소리>" ...
#   대사 파일: 시안으로 들려줄 대표 대사 한두 문장(사람이 실제로 할 말). 지시문 파일: 누가·어디서·어떤 상태로 말하는지(references/voice.md).
# 결과: <폴더>/<모델>--<목소리>.wav|mp3 와 실패하면 같은 이름 .err. 이미 있는 파일은 건너뛴다(다시 돌려도 크레딧을 두 번 쓰지 않는다).
set -u
out="$1"; instr="$(cat "$2")"; say="$(cat "$3")"; shift 3
here="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$out"
for mv in "$@"; do
  model="${mv%%|*}"; voice="${mv#*|}"
  ext=mp3; [[ "$model" =~ ^(google|heygen)/ ]] && ext=wav
  name="$(echo "$model" | tr '/' '_')--$(echo "$voice" | tr ':/' '__').$ext"
  [[ -f "$out/$name" ]] && { echo "skip $name"; continue; }
  if node "$here/tts.mjs" "$out/$name" "$model" "$voice" "$instr" "$say" >/dev/null 2>"$out/$name.err"; then
    rm -f "$out/$name.err"; echo "ok   $name"
  else
    echo "FAIL $name $(head -c 200 "$out/$name.err")"
  fi
done

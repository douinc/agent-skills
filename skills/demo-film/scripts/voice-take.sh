#!/usr/bin/env bash
# 현장 인물의 말 한 덩어리(합성한 원본)를 "실제로 녹음된 것처럼" 다듬는다:
#   앞뒤 빈 소리 자르기 → 말 빠르기를 목표 속도까지 올리기(음높이 유지) → 공간 소리(bed) 깔기 → 가짜 마이크용 사본.
# 사용: bash voice-take.sh <원본 wav|mp3> <결과 폴더> <이름> [bed.wav]
#   SYL=<글자 수>  대본의 한글 음절 수(공백·문장부호 빼고). 주면 RATE 음절/초에 맞게 빠르기를 올린다(최대 1.25배).
#   RATE=6.6       목표 음절/초. 현장 기록·무전 말투 6~7, 차분한 설명 4.5~5.5.
#   CAM=1          몸에 단 마이크처럼 먹먹하게 하고 좁은 공간 울림을 넣는다.
#   LEAD=1.5       bed 가 먼저 깔리고 목소리가 시작되기까지의 초.
# 결과: <폴더>/<이름>-voice.wav(목소리만, 입모양 맞추기에 쓴다) · <이름>.wav(영상용) · mic-<이름>.wav(가짜 마이크용, 끝에 2초 여유)
set -euo pipefail
src="$1"; out="$2"; name="$3"; bed="${4:-}"
lead="${LEAD:-1.5}"; rate="${RATE:-6.6}"
mkdir -p "$out"
tmp="$(mktemp --suffix=.wav)"
ffmpeg -v error -y -i "$src" -af "silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse,aresample=48000" -ac 1 "$tmp"
len="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$tmp")"
tempo=1.0
[[ -n "${SYL:-}" ]] && tempo="$(python3 -c "print(round(min(1.25, max(1.0, $len / ($SYL / $rate))), 3))")"
# rubberband 가 없는 ffmpeg 이면 atempo 로 물러난다(음질이 조금 거칠다).
if ffmpeg -hide_banner -filters 2>/dev/null | grep -q rubberband; then stretch="rubberband=tempo=$tempo"; else stretch="atempo=$tempo"; fi
ffmpeg -v error -y -i "$tmp" -af "$stretch" -ar 48000 -ac 1 "$out/$name-voice.wav"
vlen="$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out/$name-voice.wav")"
cam=""; [[ -n "${CAM:-}" ]] && cam="highpass=f=150,lowpass=f=4500,equalizer=f=320:t=q:w=1.2:g=3,acompressor=threshold=0.1:ratio=3:attack=5:release=80:makeup=2,aecho=0.85:0.6:17|29:0.28|0.18,"
delay="$(python3 -c "print(int($lead * 1000))")"
total="$(python3 -c "print(round($vlen + $lead + 2.5, 2))")"
if [[ -n "$bed" ]]; then
  ffmpeg -v error -y -i "$out/$name-voice.wav" -stream_loop -1 -i "$bed" -filter_complex \
    "[0:a]aresample=48000,${cam}loudnorm=I=-17:TP=-2,adelay=$delay[v];[1:a]aresample=48000,atrim=0:$total,afade=t=in:d=0.3,afade=t=out:st=$(python3 -c "print($total - 1)"):d=1[b];[v][b]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95:level=disabled" \
    -ar 48000 -ac 1 -t "$total" "$out/$name.wav"
else
  ffmpeg -v error -y -i "$out/$name-voice.wav" -af "${cam}loudnorm=I=-17:TP=-2,adelay=$delay,apad=pad_dur=1" -ar 48000 -ac 1 "$out/$name.wav"
fi
ffmpeg -v error -y -i "$out/$name.wav" -af "apad=pad_dur=2" -ar 48000 -ac 1 "$out/mic-$name.wav"
rm -f "$tmp"
echo "$name: 빠르기 ×$tempo · 목소리 ${vlen}초$( [[ -n "${SYL:-}" ]] && python3 -c "print(f' · {$SYL/$vlen:.2f}음절/초')") · 목소리 시작 ${lead}초"
echo "  $out/$name.wav · $out/$name-voice.wav · $out/mic-$name.wav"

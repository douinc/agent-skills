"""합성·녹음한 목소리를 Soniox 로 받아써서 (1) 발음이 맞는지, (2) 말마다 언제 시작하고 끝나는지 잰다.

사용: python3 -I transcribe.py <소리 파일…> [--json 폴더] [--gap 0.45] [--lines 결과.json]
  SONIOX_API_KEY 필수, SONIOX_BASE_URL 선택(기본 https://api.soniox.com), MODEL 선택(기본 stt-async-v3).
출력: 파일마다 받아쓴 전문과, 쉼(--gap 초 이상)으로 나눈 말 덩이 "시작–끝  글". 자막 시각은 이 값을 쓴다.
  --json 폴더를 주면 낱말 단위 원자료를 <파일 이름>.json 으로 남긴다.
  --lines 결과.json 을 주면(파일 하나일 때) 말 덩이를 장면 목록이 읽는 형식 { end, lines: [{from, to, text}] } 으로 쓴다.
    영상에 실제로 넣는 파일(공간 소리를 입힌 <이름>.wav)을 받아써야 시각이 그 파일 기준이 된다. text 는 받아쓴 글이니 대본 표기로 고쳐 둔다.
올린 파일과 받아쓰기는 끝나면 Soniox 에서 지운다.
"""
import json
import os
import pathlib
import sys
import time
import urllib.request
import uuid

BASE = os.environ.get("SONIOX_BASE_URL", "https://api.soniox.com").rstrip("/")
KEY = os.environ.get("SONIOX_API_KEY")
MIME = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".mp4": "video/mp4", ".ogg": "audio/ogg", ".webm": "audio/webm", ".flac": "audio/flac"}


def call(method, path, data=None, headers=None):
    request = urllib.request.Request(BASE + path, data=data, method=method, headers={"Authorization": f"Bearer {KEY}", **(headers or {})})
    with urllib.request.urlopen(request) as response:
        body = response.read()
        return json.loads(body) if body else None


def upload(path: pathlib.Path) -> str:
    boundary = uuid.uuid4().hex
    head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"audio{path.suffix}\"\r\n"
            f"Content-Type: {MIME.get(path.suffix.lower(), 'application/octet-stream')}\r\n\r\n").encode()
    body = head + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    return call("POST", "/v1/files", body, {"Content-Type": f"multipart/form-data; boundary={boundary}"})["id"]


def transcribe(path: pathlib.Path) -> list:
    file_id = upload(path)
    job = call("POST", "/v1/transcriptions", json.dumps({"model": os.environ.get("MODEL", "stt-async-v3"), "file_id": file_id,
               "language_hints": ["ko", "en"]}).encode(), {"Content-Type": "application/json"})
    try:
        while True:
            status = call("GET", f"/v1/transcriptions/{job['id']}")
            if status["status"] in ("completed", "error"):
                break
            time.sleep(2)
        if status["status"] == "error":
            raise RuntimeError(f"{path.name}: 받아쓰기 실패 {status.get('error_message')}")
        return call("GET", f"/v1/transcriptions/{job['id']}/transcript")["tokens"]
    finally:
        call("DELETE", f"/v1/transcriptions/{job['id']}")
        call("DELETE", f"/v1/files/{file_id}")


def chunks(tokens: list, gap: float) -> list:
    """쉼이 gap 초 이상이거나 문장이 끝나면 끊어 말 덩이로 묶는다. "7.8" 같은 숫자 속 점에서는 끊지 않는다."""
    timed = [t for t in tokens if "start_ms" in t]
    out, current = [], None
    for i, token in enumerate(timed):
        start, end = token["start_ms"] / 1000, token["end_ms"] / 1000
        if current and start - current["end"] >= gap:
            out.append(current)
            current = None
        if current is None:
            current = {"start": start, "end": end, "text": token["text"].lstrip()}
        else:
            current["end"], current["text"] = end, current["text"] + token["text"]
        following = timed[i + 1]["text"] if i + 1 < len(timed) else " "
        if token["text"].rstrip().endswith((".", "?", "!")) and following[:1] in (" ", ""):
            out.append(current)
            current = None
    if current:
        out.append(current)
    return out


def main() -> None:
    if not KEY:
        sys.exit("SONIOX_API_KEY 가 없습니다.")
    args = sys.argv[1:]
    keep = pathlib.Path(args[args.index("--json") + 1]) if "--json" in args else None
    gap = float(args[args.index("--gap") + 1]) if "--gap" in args else 0.45
    lines_out = pathlib.Path(args[args.index("--lines") + 1]) if "--lines" in args else None
    files = [pathlib.Path(a) for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in ("--json", "--gap", "--lines"))]
    for path in files:
        tokens = transcribe(path)
        if keep:
            keep.mkdir(parents=True, exist_ok=True)
            (keep / f"{path.name}.json").write_text(json.dumps(tokens, ensure_ascii=False))
        print(f"== {path.name}")
        print("".join(t["text"] for t in tokens).strip())
        found = chunks(tokens, gap)
        for chunk in found:
            print(f"  {chunk['start']:6.2f}–{chunk['end']:6.2f}  {chunk['text'].strip()}")
        if lines_out and len(files) == 1:
            lines = [{"from": round(c["start"], 2), "to": round(c["end"], 2), "text": c["text"].strip()} for c in found]
            lines_out.write_text(json.dumps({"end": round(found[-1]["end"] + 0.2, 2) if found else 0, "lines": lines}, ensure_ascii=False, indent=2) + "\n")
            print(f"  → {lines_out}")


if __name__ == "__main__":
    main()

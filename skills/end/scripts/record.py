#!/usr/bin/env python3
import argparse
import datetime
import os
import pathlib
import re
import sys

ROOT_ENV = "SESSION_RECORDS_DIR"
DEFAULT_ROOT = pathlib.Path.home() / ".agents" / "session-records"
INDEX_NAME = "INDEX.md"
STATUSES = ("끝남", "이어서 함", "막힘")
REQUIRED_FIELDS = ("title", "date", "status", "cwd")
LIST_FIELDS = ("repos", "refs", "keywords")
REQUIRED_SECTION = "지금 상태"
SECTIONS = (REQUIRED_SECTION, "결정", "한 일", "안 된 것", "남은 일", "찾을 때 쓸 것", "가져갈 것")
LONG_RECORD_LINES = 150
SLUG_PATTERN = re.compile(r"[0-9A-Za-z가-힣][0-9A-Za-z가-힣._-]*")
DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}")
SECRET_PATTERNS = (
    ("개인 키 블록", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub 토큰", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("API 키", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
    ("AWS 접근 키", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Slack 토큰", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("Google API 키", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}")),
)


class RecordError(Exception):
    pass


def records_root(option):
    chosen = option or os.environ.get(ROOT_ENV)
    return pathlib.Path(chosen).expanduser() if chosen else DEFAULT_ROOT


def unquoted(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def parse(text):
    if not text.startswith("---\n"):
        raise RecordError("첫 줄이 ---가 아니다. 머리 필드가 없다.")
    close = text.find("\n---\n", 4)
    if close < 0:
        raise RecordError("머리 필드를 닫는 --- 줄이 없다.")
    fields = {}
    current = None
    for line in text[4:close].split("\n"):
        if not line.strip():
            continue
        item = re.match(r"\s*- (.*)", line)
        if item:
            if current is None or not isinstance(fields[current], list):
                raise RecordError(f"목록 항목이 올 자리가 아니다: {line.strip()}")
            fields[current].append(unquoted(item.group(1).strip()))
            continue
        name, separator, value = line.partition(":")
        if not separator:
            raise RecordError(f"'이름: 값' 꼴이 아니다: {line.strip()}")
        current = name.strip()
        value = value.strip()
        if not value:
            fields[current] = []
        elif value.startswith("[") and value.endswith("]"):
            fields[current] = [unquoted(part.strip()) for part in value[1:-1].split(",") if part.strip()]
        else:
            fields[current] = unquoted(value)
    return fields, text[close + 5:]


def load(path):
    text = path.read_text(encoding="utf-8")
    fields, body = parse(text)
    return {"path": path, "fields": fields, "body": body, "text": text}


def record_files(root):
    if not root.is_dir():
        return []
    return sorted(path for path in root.rglob("*.md") if path.name != INDEX_NAME)


def load_all(root):
    records = []
    broken = []
    for path in record_files(root):
        try:
            records.append(load(path))
        except (RecordError, UnicodeDecodeError) as error:
            broken.append((path, str(error)))
    records.sort(key=lambda record: (str(record["fields"].get("date", "")), record["path"].name), reverse=True)
    return records, broken


def scalar(fields, name):
    value = fields.get(name)
    return value if isinstance(value, str) else ""


def listed(fields, name):
    value = fields.get(name)
    if isinstance(value, list):
        return value
    return [value] if value else []


def problems(record):
    fields = record["fields"]
    found = []
    for name in REQUIRED_FIELDS:
        if not scalar(fields, name):
            found.append(f"머리 필드 {name}가 비어 있다.")
    date = scalar(fields, "date")
    if date and not DATE_PATTERN.fullmatch(date):
        found.append(f"date는 YYYY-MM-DD로 쓴다: {date}")
    status = scalar(fields, "status")
    if status and status not in STATUSES:
        found.append(f"status는 {', '.join(STATUSES)} 중 하나다: {status}")
    for name in LIST_FIELDS:
        if isinstance(fields.get(name), str):
            found.append(f"머리 필드 {name}는 목록으로 쓴다.")
    headings = re.findall(r"^## (.+)$", record["body"], flags=re.MULTILINE)
    if REQUIRED_SECTION not in [heading.strip() for heading in headings]:
        found.append(f"'## {REQUIRED_SECTION}' 절이 없다.")
    if "{{" in record["text"]:
        found.append("{{ }} 자리표가 남아 있다.")
    for number, line in enumerate(record["text"].split("\n"), start=1):
        for label, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                found.append(f"{number}번째 줄에 비밀 값으로 보이는 글이 있다({label}). 값을 지우고 있는 곳만 적는다.")
    return found


def notices(record):
    found = []
    headings = [heading.strip() for heading in re.findall(r"^## (.+)$", record["body"], flags=re.MULTILINE)]
    for heading in headings:
        if heading not in SECTIONS:
            found.append(f"정해진 절 이름이 아니다: {heading}")
    lines = len(record["text"].splitlines())
    if lines > LONG_RECORD_LINES:
        found.append(f"{lines}줄이다. {LONG_RECORD_LINES}줄 안쪽으로 줄인다.")
    return found


def command_path(arguments):
    root = records_root(arguments.root)
    if not SLUG_PATTERN.fullmatch(arguments.slug):
        sys.exit("slug는 글자, 숫자, 점, 밑줄, 붙임표만 쓴다.")
    date = arguments.date or datetime.date.today().isoformat()
    if not DATE_PATTERN.fullmatch(date):
        sys.exit("date는 YYYY-MM-DD로 쓴다.")
    if arguments.session:
        records, _ = load_all(root)
        for record in records:
            if scalar(record["fields"], "session") == arguments.session:
                print(record["path"])
                print("알림: 이 세션의 기록이 이미 있다. 그 파일을 고쳐 쓴다.", file=sys.stderr)
                return
    folder = root / date[:4]
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{date}-{arguments.slug}.md"
    if target.exists():
        print("알림: 같은 이름의 기록이 있다. 같은 세션이면 고쳐 쓰고, 다른 세션이면 slug를 바꾼다.", file=sys.stderr)
    print(target)


def command_check(arguments):
    path = pathlib.Path(arguments.file)
    try:
        record = load(path)
    except (OSError, UnicodeDecodeError, RecordError) as error:
        sys.exit(f"{path}: {error}")
    found = problems(record)
    for notice in notices(record):
        print(f"알림: {notice}")
    if found:
        for problem in found:
            print(f"고칠 것: {problem}")
        sys.exit(1)
    print(f"{path}: 통과")


def table_cell(value):
    return value.replace("|", "\\|").replace("\n", " ")


def command_index(arguments):
    root = records_root(arguments.root)
    records, broken = load_all(root)
    lines = [
        "# 세션 기록 색인",
        "",
        "`record.py index`가 만든 파일이다. 손으로 고치지 않는다.",
        "",
        "| 날짜 | 상태 | 제목 | 저장소 | 파일 |",
        "|---|---|---|---|---|",
    ]
    for record in records:
        fields = record["fields"]
        relative = record["path"].relative_to(root).as_posix()
        cells = [
            scalar(fields, "date"),
            scalar(fields, "status"),
            scalar(fields, "title"),
            ", ".join(listed(fields, "repos")),
            f"[{relative}]({relative})",
        ]
        lines.append("| " + " | ".join(table_cell(cell) for cell in cells) + " |")
    root.mkdir(parents=True, exist_ok=True)
    (root / INDEX_NAME).write_text("\n".join(lines) + "\n", encoding="utf-8")
    for path, reason in broken:
        print(f"알림: 색인에서 뺐다. {path}: {reason}", file=sys.stderr)
    print(f"{root / INDEX_NAME}: 기록 {len(records)}건")


def matches(record, arguments):
    fields = record["fields"]
    date = scalar(fields, "date")
    if arguments.since and date < arguments.since:
        return False
    if arguments.until and date > arguments.until:
        return False
    if arguments.status and scalar(fields, "status") != arguments.status:
        return False
    if arguments.repo and not any(arguments.repo.casefold() in repo.casefold() for repo in listed(fields, "repos")):
        return False
    text = record["text"].casefold()
    return all(word.casefold() in text for word in arguments.words)


def matching_lines(record, words, limit):
    if not words:
        return []
    found = []
    for number, line in enumerate(record["text"].split("\n"), start=1):
        if any(word.casefold() in line.casefold() for word in words):
            found.append(f"    {number}: {line.strip()[:160]}")
            if len(found) == limit:
                break
    return found


def command_find(arguments):
    root = records_root(arguments.root)
    records, broken = load_all(root)
    hits = [record for record in records if matches(record, arguments)]
    for record in hits[: arguments.limit]:
        fields = record["fields"]
        print(f"{scalar(fields, 'date')}  {scalar(fields, 'status')}  {scalar(fields, 'title')}")
        print(f"  {record['path']}")
        for line in matching_lines(record, arguments.words, 3):
            print(line)
    for path, reason in broken:
        print(f"알림: 읽지 못했다. {path}: {reason}", file=sys.stderr)
    shown = min(len(hits), arguments.limit)
    print(f"{len(records)}건 가운데 {len(hits)}건이 맞고 {shown}건을 보였다.")


def parser():
    top = argparse.ArgumentParser(description="개인 폴더의 세션 기록을 만들 자리를 정하고, 점검하고, 색인을 만들고, 찾는다.")
    top.add_argument("--root", help=f"세션 기록 폴더. 기본은 환경 변수 {ROOT_ENV}, 없으면 ~/.agents/session-records")
    commands = top.add_subparsers(dest="command", required=True)

    path = commands.add_parser("path", help="세션 기록을 쓸 파일 경로를 알려 준다")
    path.add_argument("--slug", required=True, help="주제를 나타내는 짧은 이름")
    path.add_argument("--date", help="YYYY-MM-DD. 기본은 오늘")
    path.add_argument("--session", help="세션 ID. 같은 세션의 기록이 있으면 그 경로를 알려 준다")
    path.set_defaults(run=command_path)

    check = commands.add_parser("check", help="세션 기록 하나를 점검한다")
    check.add_argument("file")
    check.set_defaults(run=command_check)

    index = commands.add_parser("index", help="INDEX.md를 다시 만든다")
    index.set_defaults(run=command_index)

    find = commands.add_parser("find", help="세션 기록을 찾는다. 낱말은 모두 들어 있어야 맞는다")
    find.add_argument("words", nargs="*")
    find.add_argument("--since", help="이 날짜부터. YYYY-MM-DD")
    find.add_argument("--until", help="이 날짜까지. YYYY-MM-DD")
    find.add_argument("--status", choices=STATUSES)
    find.add_argument("--repo", help="저장소 이름의 일부")
    find.add_argument("--limit", type=int, default=20)
    find.set_defaults(run=command_find)
    return top


def main():
    arguments = parser().parse_args()
    arguments.run(arguments)


if __name__ == "__main__":
    main()

"""테스트 요청 문서 도구. plan.json을 검사하고 담당자별 시트와 결과 양식이 든 HTML을 만든다."""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "template.html"
FORM_SCRIPT = SKILL_DIR / "assets" / "form.js"
TODO = "TODO"
SELF_OWNER = "테스터"
NEED_LABEL = {"must": "꼭", "optional": "선택"}
RESULTS = (("pass", "통과"), ("fail", "실패"), ("skip", "못 함"))
TODO_TEXT = "정해야 함"
TODO_CHIP = f'<span class="dou-chip warn">{TODO_TEXT}</span>'

INLINE = re.compile(r"\*\*(.+?)\*\*|`(.+?)`|\[(.+?)\]\((https?://[^)\s]+)\)")
ARROW = re.compile(r"→|->|=>")
SENTENCE_END = re.compile(r"[.?!](?=\s|$)")
VAGUE = re.compile(r"여유가 (있|되)|가능하면|시간이 (되|남)|둘 다 있으면|다 있으면")
BURIED_REQUEST = re.compile(r"(개발팀|운영자|담당자)에게? [^.]*요청")
ACTION_IN_EXPECT = re.compile(r"(누르|고르|열|넣|보내|켜|끄|바꾸|지우|올리)면")
TESTER_ID = re.compile(r"^[a-z][a-z0-9-]*$")
ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LONG_TEXT = 90
LONG_GROUP = 12
LONG_SHEET_MINUTES = 120


def is_todo(value) -> bool:
    if value is None or value == "" or value == []:
        return True
    return isinstance(value, str) and TODO in value


def inline(text: str) -> str:
    out, pos = [], 0
    for m in INLINE.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        bold, label, link_text, url = m.groups()
        if bold:
            out.append(f"<strong>{html.escape(bold)}</strong>")
        elif label:
            tag = "code" if label.isascii() else "strong"
            out.append(f"<{tag}>{html.escape(label)}</{tag}>")
        else:
            out.append(f'<a href="{html.escape(url)}">{html.escape(link_text)}</a>')
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out)


def plain(text: str) -> str:
    return INLINE.sub(lambda m: next(g for g in m.groups()[:3] if g), text)


def cell(value) -> str:
    return TODO_CHIP if is_todo(value) else inline(str(value))


def numbered_steps(feature: dict):
    n = 0
    for group in feature.get("groups", []):
        for step in group.get("steps", []):
            n += 1
            yield f"{feature['id']}-{n}", group, step


def features_of(plan: dict, tester_id: str) -> list[dict]:
    return [f for f in plan.get("features", []) if f.get("tester") == tester_id]


def prerequisites_of(plan: dict, tester_id: str) -> list[dict]:
    return [p for p in plan.get("prerequisites", []) if tester_id in p.get("testers", [])]


def step_counts(features: list[dict]) -> tuple[int, int]:
    must = optional = 0
    for feature in features:
        for _, group, _ in numbered_steps(feature):
            if group.get("need") == "optional":
                optional += 1
            else:
                must += 1
    return must, optional


def total_minutes(features: list[dict]) -> int | None:
    minutes = [f.get("minutes") for f in features]
    if not minutes or any(not isinstance(m, int) for m in minutes):
        return None
    return sum(minutes)


class Report:
    def __init__(self, draft: bool):
        self.draft = draft
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.infos: list[str] = []

    def error(self, where: str, message: str) -> None:
        self.errors.append(f"{where}: {message}")

    def warn(self, where: str, message: str) -> None:
        self.warnings.append(f"{where}: {message}")

    def todo(self, where: str, message: str) -> None:
        (self.warn if self.draft else self.error)(where, message)

    def info(self, message: str) -> None:
        self.infos.append(message)

    def show(self) -> None:
        for line in self.errors:
            print(f"✗ {line}")
        for line in self.warnings:
            print(f"△ {line}")
        for line in self.infos:
            print(f"· {line}")
        print(f"오류 {len(self.errors)} · 경고 {len(self.warnings)}")


def check_text(report: Report, where: str, text: str) -> None:
    if ARROW.search(text):
        report.error(where, "화살표가 있어요. 한 단계에 확인 하나만 두고 나눠요")
    if VAGUE.search(text):
        report.warn(where, "조건이 문장 안에 있어요. 선택 묶음으로 옮기거나 platforms에 적어요")
    if BURIED_REQUEST.search(text):
        report.warn(where, "요청할 일이 단계 안에 있어요. prerequisites로 옮겨요")
    if len(plain(text)) > LONG_TEXT:
        report.warn(where, f"{LONG_TEXT}자를 넘어요. 단계를 나눌 수 있는지 봐요")


def check_top(report: Report, plan: dict) -> None:
    for key in ("title", "date", "builds", "requester"):
        if is_todo(plan.get(key)):
            report.error(key, "비어 있어요")
    for key, message in (
        ("contact", "막혔을 때 물어볼 사람과 채널을 적어요"),
        ("deadline", "마감 날짜를 적어요"),
        ("reportTo", "결과 메시지를 올릴 Discord 채널을 적어요"),
    ):
        if is_todo(plan.get(key)):
            report.todo(key, message)
    deadline = plan.get("deadline")
    if not is_todo(deadline) and not ISO_DATE.match(deadline):
        report.error("deadline", "YYYY-MM-DD로 적어요")
    if is_todo(plan.get("install")):
        report.error("install", "설치 안내가 없어요")
    known = plan.get("known")
    if known is None or any(is_todo(line) for line in known):
        report.todo("known", "알려진 제한을 적어요. 없으면 빈 목록으로 둬요")


def check_testers(report: Report, plan: dict) -> set[str]:
    ids: set[str] = set()
    for tester in plan.get("testers", []):
        tester_id = tester.get("id", "")
        where = f"testers.{tester_id or '?'}"
        if not TESTER_ID.match(tester_id):
            report.error(where, "id는 영문 소문자, 숫자, 하이픈으로 적어요")
        if tester_id in ids:
            report.error(where, "id가 겹쳐요")
        ids.add(tester_id)
        if is_todo(tester.get("name")):
            report.error(where, "name이 없어요")
        if not features_of(plan, tester_id):
            report.error(where, "맡은 기능이 없어요")
    if not ids:
        report.error("testers", "담당자가 없어요")
    return ids


def check_features(report: Report, plan: dict, tester_ids: set[str]) -> set[str]:
    ids: set[str] = set()
    for feature in plan.get("features", []):
        feature_id = str(feature.get("id", "?"))
        where = f"features.{feature_id}"
        if feature_id in ids:
            report.error(where, "id가 겹쳐요")
        ids.add(feature_id)
        if is_todo(feature.get("title")):
            report.error(where, "title이 없어요")
        if is_todo(feature.get("tester")):
            report.todo(where, "담당자를 정해요")
        elif feature["tester"] not in tester_ids:
            report.error(where, f"담당 {feature['tester']}이 testers에 없어요")
        if not isinstance(feature.get("minutes"), int):
            report.warn(where, "minutes(예상 분)가 없어요")
        if not feature.get("groups"):
            report.error(where, "단계가 없어요")
        for group in feature.get("groups", []):
            group_where = f"{where}.{group.get('title', '?')}"
            if group.get("need") not in NEED_LABEL:
                report.error(group_where, "need는 must나 optional이에요")
            if len(group.get("steps", [])) > LONG_GROUP:
                report.warn(group_where, f"단계가 {LONG_GROUP}개를 넘어요. 묶음을 나눠요")
        for step_id, _, step in numbered_steps(feature):
            for key, label in (("do", "해 볼 것"), ("expect", "보여야 하는 것")):
                if is_todo(step.get(key)):
                    report.todo(step_id, f"{label}이 비어 있어요")
                else:
                    check_text(report, f"{step_id} {label}", step[key])
            expect = step.get("expect")
            if not is_todo(expect) and len(SENTENCE_END.findall(plain(expect))) > 2:
                report.warn(step_id, "기대 결과가 세 문장 이상이에요. 확인이 여럿이면 나눠요")
            if not is_todo(expect) and ACTION_IN_EXPECT.search(expect):
                report.warn(step_id, "기대 결과 안에 해 볼 것이 또 있어요. 단계를 나눠요")
    return ids


def check_prerequisites(report: Report, plan: dict, tester_ids: set[str], feature_ids: set[str]) -> None:
    for index, item in enumerate(plan.get("prerequisites", []), 1):
        where = f"prerequisites.{index}"
        if is_todo(item.get("what")):
            report.error(where, "what이 없어요")
        for tester_id in item.get("testers", []):
            if tester_id not in tester_ids:
                report.error(where, f"담당 {tester_id}이 testers에 없어요")
        if not item.get("testers"):
            report.error(where, "누구의 준비물인지 testers에 적어요")
        for feature_id in item.get("for", []):
            if str(feature_id) not in feature_ids:
                report.error(where, f"기능 {feature_id}이 features에 없어요")
        owner = item.get("owner")
        if is_todo(owner):
            report.todo(where, "누가 준비하는지 owner에 적어요")
        elif owner != SELF_OWNER and is_todo(item.get("contact")):
            report.todo(where, f"{owner}에 요청하는 준비물이에요. 요청할 사람과 채널을 contact에 적어요")


def check(plan: dict, draft: bool) -> Report:
    report = Report(draft)
    check_top(report, plan)
    tester_ids = check_testers(report, plan)
    feature_ids = check_features(report, plan, tester_ids)
    check_prerequisites(report, plan, tester_ids, feature_ids)
    for tester in plan.get("testers", []):
        features = features_of(plan, tester.get("id", ""))
        must, optional = step_counts(features)
        minutes = total_minutes(features)
        time_text = f"{minutes}분" if minutes is not None else "시간 미정"
        report.info(f"{tester.get('name', '?')}: 꼭 {must} · 선택 {optional} · {time_text}")
        if minutes is not None and minutes > LONG_SHEET_MINUTES:
            report.warn(f"testers.{tester['id']}", f"예상 시간이 {LONG_SHEET_MINUTES}분을 넘어요. 나눠 맡길 수 있는지 봐요")
    return report


def minutes_text(minutes) -> str:
    return f"약 {minutes}분" if isinstance(minutes, int) else TODO_CHIP


def render_head(plan: dict, draft: bool) -> str:
    chip = '<span class="dou-chip warn">초안</span>' if draft else f'<span class="dou-chip info">{html.escape(plan.get("channel", "테스트"))}</span>'
    meta = [chip]
    for label, value in (("빌드", " · ".join(plan.get("builds", []))), ("기준", plan.get("base")), ("마감", plan.get("deadline"))):
        if value is None:
            continue
        meta.append(f'<span class="dou-meta-item"><span class="dou-k">{label}</span> {cell(value)}</span>')
    return f"""
  <header class="dou-head">
    <p class="dou-eyebrow">테스트 요청 · {html.escape(plan.get("date", ""))} · 요청 {html.escape(plan.get("requester", ""))}</p>
    <h1>{inline(plan.get("title", ""))}</h1>
    <div class="dou-meta">{"".join(meta)}</div>
  </header>

  <div class="dou-summary">
    <div class="dou-summary-label">할 일</div>
    <p><strong>아래에서 이름을 눌러 내 시트만 봐요.</strong> 단계마다 결과를 고르고 시트 끝에서 <strong>전달</strong>을 누르면 Discord에 올릴 메시지가 나와요.</p>
  </div>
"""


def render_picker(plan: dict) -> str:
    options = ['<input type="radio" name="tr-pick" id="tr-pick-all" value="all" data-tr-field checked><label for="tr-pick-all">전체</label>']
    for tester in plan.get("testers", []):
        tester_id = html.escape(tester["id"])
        options.append(
            f'<input type="radio" name="tr-pick" id="tr-pick-{tester_id}" value="{tester_id}" data-tr-field><label for="tr-pick-{tester_id}">{html.escape(tester["name"])}</label>'
        )
    return f'\n  <div class="tr-pick"><span class="tr-pick-label">담당</span>{"".join(options)}</div>\n'


def render_filter_css(plan: dict) -> str:
    rules = []
    for tester in plan.get("testers", []):
        tester_id = tester["id"]
        rules.append(f'main:has(#tr-pick-{tester_id}:checked) [data-tester]:not([data-tester~="{tester_id}"]) {{ display: none; }}')
    return "\n".join(rules)


def render_overview(plan: dict) -> str:
    rows = []
    for tester in plan.get("testers", []):
        features = features_of(plan, tester["id"])
        must, optional = step_counts(features)
        items = prerequisites_of(plan, tester["id"])
        asked = sum(1 for p in items if p.get("owner") != SELF_OWNER)
        titles = ", ".join(f"{html.escape(str(f['id']))} {inline(f.get('title', ''))}" for f in features)
        prep = f"{len(items)}가지" + (f", 요청 {asked}" if asked else "")
        rows.append(
            f'<tr data-tester="{html.escape(tester["id"])}"><td class="dou-nw">{html.escape(tester["name"])}</td>'
            f"<td>{titles}</td><td class=\"dou-nw\">꼭 {must} · 선택 {optional}</td>"
            f'<td class="dou-nw">{minutes_text(total_minutes(features))}</td><td class="dou-nw">{prep}</td></tr>'
        )
    return f"""
  <section>
    <h2>한눈에 보기</h2>
    <table class="dou-table">
      <thead><tr><th>담당</th><th>맡은 기능</th><th>단계</th><th>예상 시간</th><th>준비물</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
  </section>
"""


def render_reporting(plan: dict) -> str:
    facts = [
        ("결과 올릴 곳", cell(plan.get("reportTo"))),
        ("물어볼 곳", cell(plan.get("contact"))),
        ("마감", cell(plan.get("deadline"))),
    ]
    if plan.get("showcase"):
        facts.append(("기능 설명", f'<a href="{html.escape(plan["showcase"])}">쇼케이스 문서</a>'))
    fact_rows = "".join(f'<div class="dou-fact"><dt>{label}</dt><dd>{value}</dd></div>' for label, value in facts)
    return f"""
  <section>
    <h2>결과 남기는 법</h2>
    <ol class="dou-numbered">
      <li><p>단계마다 결과를 골라요</p><p>표 오른쪽에서 통과, 실패, 못 함 가운데 하나를 눌러요. 다시 누르면 지워져요.</p></li>
      <li><p>실패와 못 함에는 내용을 적어요</p><p>실패는 실제로 보인 것을, 못 함은 이유를 적어요. 준비물이 없어 막혔으면 물어볼 곳에 먼저 알려요.</p></li>
      <li><p>시트 끝에서 전달을 눌러요</p><p>Discord에 올릴 메시지가 나와요. 남은 단계가 있으면 중간 결과로 나와요.</p></li>
      <li><p>메시지를 복사해 올려요</p><p>결과 올릴 곳에 붙여요. 캡처는 테스트 데이터로만 찍어 같은 메시지에 붙여요.</p></li>
    </ol>
    <dl class="dou-facts tr-facts">{fact_rows}</dl>
  </section>
"""


def render_common(plan: dict) -> str:
    lines = list(plan.get("install", [])) + list(plan.get("rules", []))
    items = "".join(f"<li><p>{cell(line)}</p></li>" for line in lines)
    return f"""
  <section>
    <h2>공통 준비</h2>
    <ul class="dou-items dou-measure">{items}</ul>
  </section>
"""


def render_prerequisites(plan: dict, tester: dict) -> str:
    items = prerequisites_of(plan, tester["id"])
    if not items:
        return ""
    rows, how_blocks = [], []
    for item in items:
        used = ", ".join(html.escape(str(f)) for f in item.get("for", [])) or "전체"
        owner = cell(item.get("owner"))
        if item.get("lead"):
            owner += f" {inline(item['lead'])}"
        contact = "없음" if item.get("owner") == SELF_OWNER else cell(item.get("contact"))
        rows.append(f"<tr><td>{cell(item.get('what'))}</td><td class=\"dou-nw\">{used}</td><td>{owner}</td><td>{contact}</td></tr>")
        if item.get("how"):
            steps = "".join(f"<li>{inline(line)}</li>" for line in item["how"])
            how_blocks.append(f'<p class="tr-group"><strong>준비하는 법</strong> {cell(item.get("what"))}</p><ol class="tr-how">{steps}</ol>')
    return f"""
    <h3>준비물</h3>
    <table class="dou-table">
      <thead><tr><th>준비물</th><th>쓰는 곳</th><th>준비하는 사람</th><th>요청할 곳</th></tr></thead>
      <tbody>{"".join(rows)}</tbody>
    </table>
    {"".join(how_blocks)}
"""


def render_result(step_id: str) -> str:
    options = "".join(
        f'<input type="radio" name="r-{step_id}" id="r-{step_id}-{value}" value="{value}" data-tr-field>'
        f'<label for="r-{step_id}-{value}">{label}</label>'
        for value, label in RESULTS
    )
    return f'<td class="tr-result"><span class="tr-seg" role="radiogroup" aria-label="{step_id} 결과">{options}</span></td>'


def render_detail(step_id: str) -> str:
    return (
        '<tr class="tr-detail"><td></td><td colspan="3">'
        '<div class="tr-fields tr-fail-fields">'
        f'<label class="tr-field">실제로 보인 것<textarea class="tr-typed" name="actual-{step_id}" rows="2" data-tr-field></textarea></label>'
        '<label class="tr-field">해 본 순서<span class="tr-hint">문서와 다르게 한 것이 있을 때만 적어요.</span>'
        f'<textarea class="tr-typed" name="tried-{step_id}" rows="2" data-tr-field></textarea></label>'
        f'<label class="tr-field tr-field-short">일어난 시각<input class="tr-typed" type="text" name="when-{step_id}" placeholder="2026-03-02 14:05" data-tr-field></label>'
        "</div>"
        '<div class="tr-fields tr-skip-fields">'
        f'<label class="tr-field">못 한 이유<input class="tr-typed" type="text" name="why-{step_id}" data-tr-field></label>'
        "</div></td></tr>"
    )


def render_send(plan: dict, tester: dict) -> str:
    tester_id = html.escape(tester["id"])
    return f"""
    <div class="tr-send" data-send="{tester_id}">
      <h3>결과 전달</h3>
      <p class="tr-nojs">이 화면에서는 스크립트가 꺼져 있어 메시지를 만들 수 없어요. 문서를 내려받아 브라우저로 열어요.</p>
      <div class="tr-send-form">
        <p class="tr-send-count" role="status"></p>
        <div class="tr-send-fields">
          <label class="tr-field">테스트한 기기와 OS<input class="tr-typed" type="text" name="device-{tester_id}" placeholder="iPhone 15, iOS 18.2" data-tr-field></label>
          <label class="tr-field">걸린 시간(분)<input class="tr-typed" type="text" inputmode="numeric" name="minutes-{tester_id}" placeholder="40" data-tr-field></label>
          <label class="tr-field tr-field-wide">덧붙일 말<span class="tr-hint">없으면 비워 둬요.</span><textarea class="tr-typed" name="memo-{tester_id}" rows="2" data-tr-field></textarea></label>
        </div>
        <p class="tr-nostore-note">이 화면은 적은 내용을 저장하지 못해요. 새로 고치거나 닫기 전에 전달을 눌러 메시지를 복사해 둬요.</p>
        <button type="button" class="tr-button tr-send-button">전달</button>
        <ul class="tr-problems" hidden></ul>
        <div class="tr-send-out" hidden>
          <p class="tr-send-guide">메시지를 복사해 {cell(plan.get("reportTo"))}에 붙여요. 캡처는 같은 메시지에 붙여요.</p>
          <div class="tr-send-cards"></div>
        </div>
      </div>
    </div>
"""


def render_feature(feature: dict) -> str:
    chips = []
    if feature.get("app"):
        chips.append(f'<span class="dou-chip">{html.escape(feature["app"])}</span>')
    minutes = feature.get("minutes")
    chips.append(f'<span class="dou-chip">약 {minutes}분</span>' if isinstance(minutes, int) else '<span class="dou-chip warn">시간 정해야 함</span>')
    notes = []
    if feature.get("platforms"):
        notes.append(f'<span class="dou-k">기기</span> {inline(feature["platforms"])}')
    if feature.get("ref"):
        notes.append(f'<span class="dou-k">설명</span> {inline(feature["ref"])}')
    blocks = []
    steps = list(numbered_steps(feature))
    for group in feature.get("groups", []):
        need = group.get("need", "must")
        tone = " info" if need == "must" else ""
        rows = []
        for step_id, step_group, step in steps:
            if step_group is not group:
                continue
            note = f'<span class="tr-note">{inline(step["note"])}</span>' if step.get("note") else ""
            safe_id = html.escape(step_id)
            rows.append(
                f'<tr><td>{safe_id}</td><td>{cell(step.get("do"))}</td><td>{cell(step.get("expect"))}{note}</td>{render_result(safe_id)}</tr>'
                f"{render_detail(safe_id)}"
            )
        blocks.append(
            f'<p class="tr-group"><span class="dou-chip{tone}">{NEED_LABEL.get(need, need)}</span> {inline(group.get("title", ""))}</p>'
            f'<table class="dou-table tr-steps"><thead><tr><th>번호</th><th>해 볼 것</th><th>보여야 하는 것</th><th>결과</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
    note_line = f'<p class="tr-feature-note">{" · ".join(notes)}</p>' if notes else ""
    return f"""
    <div class="tr-feature">
      <div class="tr-feature-head"><h3>{html.escape(str(feature["id"]))} {inline(feature.get("title", ""))}</h3>{"".join(chips)}</div>
      {note_line}
      {"".join(blocks)}
    </div>
"""


def render_sheet(plan: dict, tester: dict) -> str:
    features = features_of(plan, tester["id"])
    must, optional = step_counts(features)
    meta = [f'<span class="dou-meta-item"><span class="dou-k">단계</span> 꼭 {must} · 선택 {optional}</span>']
    meta.append(f'<span class="dou-meta-item"><span class="dou-k">예상 시간</span> {minutes_text(total_minutes(features))}</span>')
    if tester.get("devices"):
        meta.append(f'<span class="dou-meta-item"><span class="dou-k">기기</span> {html.escape(", ".join(tester["devices"]))}</span>')
    return f"""
  <section data-tester="{html.escape(tester["id"])}">
    <h2>{html.escape(tester["name"])} 시트</h2>
    <div class="dou-meta tr-sheet-meta">{"".join(meta)}</div>
    {render_prerequisites(plan, tester)}
    {"".join(render_feature(f) for f in features)}
    {render_send(plan, tester)}
  </section>
"""


def render_known(plan: dict) -> str:
    known = plan.get("known")
    if known == []:
        return ""
    items = "".join(f"<li><p>{cell(line)}</p></li>" for line in (known or [TODO]))
    return f"""
  <section>
    <h2>알려진 제한</h2>
    <p class="dou-measure">여기 있는 것은 다시 올리지 않아도 돼요.</p>
    <ul class="dou-items dou-measure">{items}</ul>
  </section>
"""


def form_data(plan: dict) -> dict:
    testers = {}
    for tester in plan.get("testers", []):
        steps = []
        for feature in features_of(plan, tester["id"]):
            for step_id, group, step in numbered_steps(feature):
                steps.append(
                    {
                        "id": step_id,
                        "feature": str(feature["id"]),
                        "label": plain(step.get("short") or step.get("do") or TODO).replace(TODO, TODO_TEXT),
                        "expect": plain(step.get("expect") or TODO).replace(TODO, TODO_TEXT),
                        "must": group.get("need") != "optional",
                    }
                )
        testers[tester["id"]] = {"name": tester["name"], "steps": steps}
    title = plain(plan.get("title", "테스트 요청"))
    return {"key": f"{title}|{plan.get('date', '')}", "title": title, "testers": testers}


def render_html(plan: dict, draft: bool) -> str:
    body = "".join(
        [
            render_head(plan, draft),
            render_picker(plan),
            render_overview(plan),
            render_reporting(plan),
            render_common(plan),
            "".join(render_sheet(plan, t) for t in plan.get("testers", [])),
            render_known(plan),
            '\n  <footer class="dou-foot"><p>test-request 0.1 · dou docs theme</p></footer>\n',
        ]
    )
    page = TEMPLATE.read_text(encoding="utf-8")
    return (
        page.replace("{{TITLE}}", html.escape(plain(plan.get("title", "테스트 요청"))))
        .replace("{{FILTER_CSS}}", render_filter_css(plan))
        .replace("{{BODY}}", body)
        .replace("{{FORM_DATA}}", json.dumps(form_data(plan), ensure_ascii=False).replace("</", "<\\/"))
        .replace("{{FORM_JS}}", FORM_SCRIPT.read_text(encoding="utf-8"))
    )


def render_tracking(plan: dict) -> str:
    lines = [
        f"마감 {plan.get('deadline', TODO)} · 결과 올릴 곳 {plain(str(plan.get('reportTo', TODO)))}",
    ]
    if plan.get("docUrl"):
        lines.append(f"테스트 문서: {plan['docUrl']}")
    lines += [
        "",
        "### 적는 법",
        "- 테스터가 올린 결과 메시지를 보고 통과한 단계를 체크한다.",
        "- 실패한 단계는 이슈를 만들고 줄 끝에 이슈 번호를 적는다.",
        "- 못 한 단계는 체크하지 않고 줄 끝에 이유를 적는다.",
    ]
    for tester in plan.get("testers", []):
        features = features_of(plan, tester["id"])
        minutes = total_minutes(features)
        time_text = f" · 약 {minutes}분" if minutes is not None else ""
        lines += ["", f"## {tester['name']}{time_text}"]
        for feature in features:
            lines += ["", f"### {feature['id']} {plain(feature.get('title', ''))}"]
            steps = list(numbered_steps(feature))
            for group in feature.get("groups", []):
                lines += ["", f"**{plain(group.get('title', ''))} ({NEED_LABEL.get(group.get('need'), '꼭')})**"]
                for step_id, step_group, step in steps:
                    if step_group is group:
                        label = step.get("short") or step.get("do") or TODO
                        lines.append(f"- [ ] {step_id} {plain(label)}")
    return "\n".join(lines).replace(TODO, TODO_TEXT) + "\n"


def theme_dir() -> Path | None:
    candidates = []
    if os.environ.get("DOU_DOCS_THEME_DIR"):
        candidates.append(Path(os.environ["DOU_DOCS_THEME_DIR"]))
    candidates.append(SKILL_DIR.parent / "dou-docs-theme")
    for base in (Path.cwd(), Path.home()):
        candidates += [base / ".claude" / "skills" / "dou-docs-theme", base / ".agents" / "skills" / "dou-docs-theme"]
    return next((c for c in candidates if (c / "scripts" / "render.py").is_file()), None)


def apply_theme(out: Path) -> None:
    theme = theme_dir()
    if theme is None:
        print("· dou-docs-theme을 찾지 못해 글꼴을 넣지 않았어요. 문서는 읽는 PC의 글꼴로 보여요")
        return
    result = subprocess.run([sys.executable, str(theme / "scripts" / "render.py"), str(out), str(out)], check=False, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"△ dou-docs-theme render가 실패했어요: {result.stderr.strip()[-300:]}")
        return
    print(f"· {theme}의 테마와 글꼴을 넣었어요")


def load_plan(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        sys.exit(f"✗ {path}: JSON을 읽지 못했어요. {error}")


def split_how(text: str) -> dict:
    parts = ARROW.split(text, maxsplit=1)
    if len(parts) == 2:
        return {"do": parts[0].strip(), "expect": parts[1].strip()}
    return {"do": text.strip(), "expect": TODO}


def plan_from_story(story: dict) -> dict:
    features = []
    for index, highlight in enumerate(story.get("highlights", []), 1):
        if not highlight.get("how"):
            continue
        features.append(
            {
                "id": f"{index:02d}",
                "title": highlight.get("short") or highlight.get("title", TODO),
                "app": TODO,
                "tester": TODO,
                "minutes": None,
                "ref": f"쇼케이스 {index:02d}번 카드",
                "groups": [{"title": "기본 흐름", "need": "must", "steps": [split_how(line) for line in highlight["how"]]}],
            }
        )
    known = [line for note in story.get("notes", []) for line in note.get("body", [])]
    return {
        "title": f"{story.get('title', TODO)} 테스트 요청",
        "date": story.get("date", TODO),
        "channel": story.get("channel", "staging"),
        "builds": [story.get("versionLabel") or story.get("tag", TODO)],
        "base": story.get("baseLabel") or story.get("base", TODO),
        "requester": TODO,
        "contact": TODO,
        "deadline": TODO,
        "showcase": TODO,
        "reportTo": TODO,
        "install": [item.get("what", TODO) for item in story.get("audience", [])] or [TODO],
        "rules": [],
        "known": known or [TODO],
        "testers": [{"id": "tester-a", "name": TODO, "devices": []}],
        "prerequisites": [],
        "features": features,
    }


def blank_plan() -> dict:
    return {
        "title": TODO,
        "date": TODO,
        "channel": "staging",
        "builds": [TODO],
        "base": TODO,
        "requester": TODO,
        "contact": TODO,
        "deadline": TODO,
        "reportTo": TODO,
        "install": [TODO],
        "rules": [],
        "known": [TODO],
        "testers": [{"id": "tester-a", "name": TODO, "devices": []}],
        "prerequisites": [{"what": TODO, "for": ["01"], "testers": ["tester-a"], "owner": TODO, "contact": TODO}],
        "features": [
            {
                "id": "01",
                "title": TODO,
                "app": TODO,
                "tester": "tester-a",
                "minutes": None,
                "groups": [{"title": "기본 흐름", "need": "must", "steps": [{"do": TODO, "expect": TODO}]}],
            }
        ],
    }


def command_init(args) -> int:
    folder = Path(args.folder)
    target = folder / "plan.json"
    if target.exists() and not args.force:
        sys.exit(f"✗ {target}이 이미 있어요. 덮어쓰려면 --force를 붙여요")
    plan = plan_from_story(load_plan(Path(args.from_story))) if args.from_story else blank_plan()
    folder.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{target}을 만들었어요. TODO를 채우고 check를 돌려요")
    return 0


def command_check(args) -> int:
    report = check(load_plan(Path(args.plan)), args.draft)
    report.show()
    return 1 if report.errors else 0


def command_build(args) -> int:
    plan_path = Path(args.plan)
    plan = load_plan(plan_path)
    report = check(plan, args.draft)
    report.show()
    if report.errors:
        print("오류가 있어 만들지 않았어요")
        return 1
    out = Path(args.out) if args.out else plan_path.with_name("test-request.html")
    out.write_text(render_html(plan, args.draft), encoding="utf-8")
    apply_theme(out)
    print(f"문서: {out}")
    if args.tracking:
        tracking = out.with_name("tracking-issue.md")
        tracking.write_text(render_tracking(plan), encoding="utf-8")
        print(f"요청자용 체크 목록: {tracking}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init", help="plan.json 초안")
    p.add_argument("folder")
    p.add_argument("--from-story", help="release-showcase의 story.json에서 기능과 단계를 옮긴다")
    p.add_argument("--force", action="store_true")
    p.set_defaults(run=command_init)
    for name, run, text in (("check", command_check, "plan.json 검사"), ("build", command_build, "검사 뒤 HTML")):
        p = sub.add_parser(name, help=text)
        p.add_argument("plan")
        p.add_argument("--draft", action="store_true", help="TODO를 경고로 낮추고 문서에 '정해야 함'으로 보인다")
        if name == "build":
            p.add_argument("--out", help="결과 HTML 경로 (기본: plan.json 옆 test-request.html)")
            p.add_argument("--tracking", action="store_true", help="요청자가 결과를 모을 GitHub 체크 목록 tracking-issue.md도 만든다")
        p.set_defaults(run=run)
    args = parser.parse_args()
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())

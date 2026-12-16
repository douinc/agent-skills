(function () {
  "use strict";

  const data = JSON.parse(document.getElementById("tr-data").textContent);
  const root = document.documentElement;
  const storageKey = "test-request:" + data.key;
  const MESSAGE_LIMIT = 1900;
  const LINE_KINDS = [
    ["## ", "tr-dc-h1"],
    ["### ", "tr-dc-h2"],
    ["> ", "tr-dc-quote"],
    ["- ", "tr-dc-item"],
  ];

  root.classList.add("tr-js");

  function loadSaved() {
    try {
      const stored = window.localStorage.getItem(storageKey);
      return { usable: true, values: stored ? JSON.parse(stored) : {} };
    } catch (error) {
      return { usable: false, values: {} };
    }
  }

  const saved = loadSaved();
  if (!saved.usable) root.classList.add("tr-nostore");

  function fields() {
    return Array.from(document.querySelectorAll("[data-tr-field]"));
  }

  function isResult(field) {
    return field.type === "radio" && field.name.startsWith("r-");
  }

  function restore() {
    fields().forEach((field) => {
      const value = saved.values[field.name];
      if (value === undefined) return;
      if (field.type === "radio") {
        field.checked = value === field.value;
        if (field.checked && isResult(field)) field.dataset.picked = "1";
      } else {
        field.value = value;
      }
    });
  }

  function save() {
    if (!saved.usable) return;
    const values = {};
    fields().forEach((field) => {
      if (field.type === "radio") {
        if (field.checked) values[field.name] = field.value;
      } else if (field.value) {
        values[field.name] = field.value;
      }
    });
    try {
      window.localStorage.setItem(storageKey, JSON.stringify(values));
    } catch (error) {
      saved.usable = false;
      root.classList.add("tr-nostore");
    }
  }

  function fieldOf(name) {
    return document.getElementsByName(name)[0];
  }

  function textOf(name) {
    const field = fieldOf(name);
    return field ? field.value.trim() : "";
  }

  function resultOf(stepId) {
    const picked = Array.from(document.getElementsByName("r-" + stepId)).find((option) => option.checked);
    return picked ? picked.value : "left";
  }

  function nowText() {
    const now = new Date();
    const two = (number) => String(number).padStart(2, "0");
    const day = [now.getFullYear(), two(now.getMonth() + 1), two(now.getDate())].join("-");
    return day + " " + two(now.getHours()) + ":" + two(now.getMinutes());
  }

  function toggleResult(option) {
    const stepId = option.name.slice(2);
    const wasPicked = option.dataset.picked === "1";
    document.getElementsByName(option.name).forEach((other) => delete other.dataset.picked);
    if (wasPicked) {
      option.checked = false;
      return;
    }
    option.dataset.picked = "1";
    const when = fieldOf("when-" + stepId);
    if (option.value === "fail" && when && !when.value) when.value = nowText();
  }

  function tally(tester) {
    const groups = { pass: [], fail: [], skip: [], left: [] };
    tester.steps.forEach((step) => groups[resultOf(step.id)].push(step));
    return groups;
  }

  function countLine(groups) {
    return [
      "통과 " + groups.pass.length,
      "실패 " + groups.fail.length,
      "못 함 " + groups.skip.length,
      "남음 " + groups.left.length,
    ].join(" · ");
  }

  function refreshCounts() {
    document.querySelectorAll(".tr-send").forEach((card) => {
      const tester = data.testers[card.dataset.send];
      card.querySelector(".tr-send-count").textContent = countLine(tally(tester));
    });
  }

  function rangesOf(tester, steps) {
    const chosen = new Set(steps.map((step) => step.id));
    const ranges = [];
    let run = [];
    const close = () => {
      if (run.length === 1) ranges.push(run[0].id);
      if (run.length > 1) ranges.push(run[0].id + "~" + run[run.length - 1].id);
      run = [];
    };
    tester.steps.forEach((step) => {
      if (!chosen.has(step.id)) {
        close();
        return;
      }
      if (run.length && run[run.length - 1].feature !== step.feature) close();
      run.push(step);
    });
    close();
    return ranges.join(", ");
  }

  function problemsOf(testerId, tester, groups) {
    const problems = [];
    if (!textOf("device-" + testerId)) problems.push({ field: "device-" + testerId, text: "테스트한 기기와 OS를 적어요." });
    if (groups.left.length === tester.steps.length) problems.push({ field: "", text: "결과를 고른 단계가 없어요." });
    groups.fail.forEach((step) => {
      if (!textOf("actual-" + step.id)) problems.push({ field: "actual-" + step.id, text: step.id + " 실제로 보인 것을 적어요." });
    });
    groups.skip.forEach((step) => {
      if (!textOf("why-" + step.id)) problems.push({ field: "why-" + step.id, text: step.id + " 못 한 이유를 적어요." });
    });
    return problems;
  }

  function quoted(label, text) {
    return text
      .split("\n")
      .map((line, index) => "> " + (index === 0 ? label + ": " : "") + line)
      .join("\n");
  }

  function failureBlock(step) {
    const lines = ["**" + step.id + "** " + step.label, quoted("기대", step.expect), quoted("실제", textOf("actual-" + step.id))];
    const tried = textOf("tried-" + step.id);
    const when = textOf("when-" + step.id);
    if (tried) lines.push(quoted("해 본 순서", tried));
    if (when) lines.push(quoted("시각", when));
    return lines.join("\n");
  }

  function blocksOf(testerId, tester, groups) {
    const mustLeft = groups.left.filter((step) => step.must).length;
    const minutes = textOf("minutes-" + testerId);
    const who = ["**" + tester.name + "**", textOf("device-" + testerId)];
    if (minutes) who.push(/^\d+$/.test(minutes) ? minutes + "분" : minutes);
    const blocks = [["## " + data.title + (mustLeft ? " 중간 결과" : " 결과"), who.join(" · "), countLine(groups)].join("\n")];
    groups.fail.forEach((step, index) => {
      blocks.push((index === 0 ? "### 실패 " + groups.fail.length + "\n" : "") + failureBlock(step));
    });
    groups.skip.forEach((step, index) => {
      const lines = ["**" + step.id + "** " + step.label, quoted("이유", textOf("why-" + step.id))];
      blocks.push((index === 0 ? "### 못 함 " + groups.skip.length + "\n" : "") + lines.join("\n"));
    });
    if (groups.left.length) blocks.push("### 남음 " + groups.left.length + "\n" + rangesOf(tester, groups.left));
    if (groups.pass.length) blocks.push("### 통과 " + groups.pass.length + "\n" + rangesOf(tester, groups.pass));
    const memo = textOf("memo-" + testerId);
    if (memo) blocks.push("덧붙일 말: " + memo);
    return blocks;
  }

  function splitLong(block) {
    const pieces = [];
    let current = "";
    block.split("\n").forEach((line) => {
      let rest = line;
      while (rest.length > MESSAGE_LIMIT) {
        if (current) pieces.push(current);
        current = "";
        pieces.push(rest.slice(0, MESSAGE_LIMIT));
        rest = rest.slice(MESSAGE_LIMIT);
      }
      const joined = current ? current + "\n" + rest : rest;
      if (joined.length > MESSAGE_LIMIT) {
        pieces.push(current);
        current = rest;
      } else {
        current = joined;
      }
    });
    if (current) pieces.push(current);
    return pieces;
  }

  function messagesOf(tester, blocks) {
    const parts = [];
    let current = "";
    blocks
      .flatMap((block) => (block.length > MESSAGE_LIMIT ? splitLong(block) : [block]))
      .forEach((block) => {
        const joined = current ? current + "\n\n" + block : block;
        if (joined.length > MESSAGE_LIMIT) {
          parts.push(current);
          current = block;
        } else {
          current = joined;
        }
      });
    if (current) parts.push(current);
    return parts.map((part, index) =>
      index === 0 ? part : "**" + tester.name + "** 결과 이어서 (" + (index + 1) + "/" + parts.length + ")\n\n" + part
    );
  }

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function appendInline(parent, text) {
    const pattern = /\*\*(.+?)\*\*|`(.+?)`/g;
    let position = 0;
    let match = pattern.exec(text);
    while (match) {
      parent.append(text.slice(position, match.index));
      parent.append(match[1] === undefined ? element("code", "", match[2]) : element("strong", "", match[1]));
      position = pattern.lastIndex;
      match = pattern.exec(text);
    }
    parent.append(text.slice(position));
  }

  function previewOf(text) {
    const body = element("div", "tr-dc-body");
    text.split("\n").forEach((line) => {
      const kind = LINE_KINDS.find(([prefix]) => line.startsWith(prefix));
      const node = element("p", kind ? kind[1] : line ? "" : "tr-dc-gap");
      appendInline(node, kind ? line.slice(kind[0].length) : line);
      body.append(node);
    });
    return body;
  }

  function selectAndCopy(raw) {
    raw.hidden = false;
    raw.focus();
    raw.select();
    try {
      return document.execCommand("copy");
    } catch (error) {
      return false;
    }
  }

  function copy(text, raw, status) {
    const copied = () => {
      raw.hidden = true;
      status.textContent = "복사했어요";
    };
    const byHand = () => {
      raw.hidden = false;
      raw.focus();
      raw.select();
      status.textContent = "글을 선택해 뒀어요. 복사 키를 눌러요";
    };
    if (selectAndCopy(raw)) copied();
    else if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(copied, byHand);
    else byHand();
  }

  function messageCard(tester, text, index, total) {
    const card = element("div", "tr-dc");
    const bar = element("div", "tr-dc-bar");
    const size = text.length.toLocaleString("ko-KR") + "자";
    bar.append(element("span", "", total > 1 ? "메시지 " + (index + 1) + "/" + total + " · " + size : size));
    const status = element("span", "tr-dc-status");
    status.setAttribute("role", "status");
    const button = element("button", "tr-button", "복사");
    button.type = "button";
    const raw = element("textarea", "tr-dc-raw tr-typed");
    raw.readOnly = true;
    raw.rows = 8;
    raw.value = text;
    raw.hidden = true;
    button.addEventListener("click", () => copy(text, raw, status));
    bar.append(status, button);

    const message = element("div", "tr-dc-msg");
    const column = element("div", "tr-dc-col");
    const who = element("p", "tr-dc-who");
    who.append(element("strong", "", tester.name), element("span", "", "오늘 " + nowText().slice(11)));
    column.append(who, previewOf(text));
    message.append(element("span", "tr-dc-avatar", tester.name.slice(0, 1)), column);
    card.append(bar, message, raw);
    return card;
  }

  function clearMissing(scope) {
    scope.querySelectorAll(".tr-missing").forEach((node) => node.classList.remove("tr-missing"));
  }

  function send(card) {
    const testerId = card.dataset.send;
    const tester = data.testers[testerId];
    const groups = tally(tester);
    const problems = problemsOf(testerId, tester, groups);
    const problemList = card.querySelector(".tr-problems");
    const out = card.querySelector(".tr-send-out");
    const section = card.closest("section") || document;

    clearMissing(section);
    problemList.replaceChildren(...problems.map((problem) => element("li", "", problem.text)));
    problemList.hidden = problems.length === 0;
    out.hidden = problems.length > 0;
    if (problems.length) {
      const missing = problems.map((problem) => fieldOf(problem.field)).filter(Boolean);
      missing.forEach((field) => field.closest(".tr-field").classList.add("tr-missing"));
      if (missing.length) missing[0].focus();
      return;
    }
    const messages = messagesOf(tester, blocksOf(testerId, tester, groups));
    card.querySelector(".tr-send-cards").replaceChildren(
      ...messages.map((text, index) => messageCard(tester, text, index, messages.length))
    );
    out.scrollIntoView({ block: "nearest" });
  }

  function changed(field) {
    save();
    refreshCounts();
    const label = field.closest(".tr-field");
    if (label) label.classList.remove("tr-missing");
    const section = field.closest("section[data-tester]");
    const out = section && section.querySelector(".tr-send-out");
    if (out) out.hidden = true;
  }

  document.addEventListener("click", (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;
    if (target.matches("input[data-tr-field]") && isResult(target)) {
      toggleResult(target);
      changed(target);
      return;
    }
    const button = target.closest(".tr-send-button");
    if (button) send(button.closest(".tr-send"));
  });

  document.addEventListener("input", (event) => {
    if (event.target instanceof Element && event.target.matches("[data-tr-field]")) changed(event.target);
  });

  restore();
  refreshCounts();
})();

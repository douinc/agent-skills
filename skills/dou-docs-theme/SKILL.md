---
name: dou-docs-theme
description: "사람이 열어 읽을 사내 HTML 문서(보고, 제안, 조사 결과, 검토, 회고)를 dou docs theme으로 만든다. 테마 CSS, 부품 CSS, 양식(회고, 빈 틀), 글꼴 넣는 도구, 코드 문법 색 도구, 글자 크기 점검 도구가 들어 있다. '문서 만들어 줘', 'HTML로 정리해 줘', '보고서로 만들어 줘', '제안 문서 초안', '회고 양식' 같은 요청에 쓴다. 다른 스킬이 같은 색과 글꼴을 가져다 쓸 때도 쓴다. 쓰는 것은 선택이다. 사용자가 다른 양식이나 모양을 정했으면 그쪽을 따른다. 릴리스 문서는 release-showcase가, 회의록은 recording-share-html이, 세션 회고 절차는 end가 맡는다."
metadata:
  author: iw@dou.so
  version: "0.1.1"
---

# dou docs theme, 사내 문서를 쉽게 만드는 테마와 양식

양식을 골라 내용을 채우고 도구를 한 번 돌리면 파일 하나짜리 HTML 문서가 나온다. 색, 글자 크기, 글꼴을 문서마다 다시 정하지 않으려고 만들었다. 쓰는 것은 선택이다. 사용자가 다른 양식이나 모양을 원하면 그쪽을 따른다.

경로 표기에서 `<SKILL_DIR>`는 이 SKILL.md가 있는 폴더다. 도구는 `python3 <SKILL_DIR>/scripts/<이름>.py`로 실행한다.

## 언제 쓰나

- 보고, 제안, 조사 결과, 검토처럼 사람이 열어 읽을 HTML 문서를 만들 때.
- 회고를 쓸 때. 세션 회고의 절차는 end 스킬에 있고 양식과 도구는 이 스킬에 있다.
- 다른 스킬이 만드는 문서에 같은 색과 글꼴을 넣을 때.

## 쓰는 경로 두 가지

| 경로 | 받는 것 | 빠지는 것 |
|---|---|---|
| 스킬 설치. `npx skills add douinc/agent-skills@dou-docs-theme` | 양식, CSS, 글꼴, 도구 전부 | 없음 |
| 설치 없이 문서 아카이브 MCP. `get_template('retro')`(회고), `get_template('dou-docs-blank')`(빈 틀) | 테마 CSS와 부품 CSS가 든 양식 파일 하나 | 글꼴 내장, 자동 문법 색, 점검 |

- 두 경로에서 문서의 구성, 색, 글자 크기는 같다.
- MCP로 받은 양식에는 글꼴이 들어 있지 않다. 문서는 읽는 PC의 글꼴로 보인다. 그 문서를 나중에 `render.py`에 넣으면 글꼴과 문법 색이 들어간다.
- 이 SKILL.md만 문서 아카이브 양식으로 받아 읽고 있다면 `<SKILL_DIR>`의 도구와 양식 파일이 없다. 그때는 양식 `retro`나 `dou-docs-blank`를 받아 채우는 데까지만 하고 4, 5단계를 건너뛴다.

## 필요한 것

- Python 3. 3.12에서 확인했다.
- fontTools. `python3 -m pip install fonttools`. 없으면 `render.py`가 글꼴을 넣지 않고 그 사실을 알린다. 문서는 읽는 PC의 글꼴로 보인다.
- Pygments. `python3 -m pip install pygments`. 없으면 `render.py`가 코드에 색을 넣지 않고 그 사실을 알린다.
- 점검에는 Chrome 계열 브라우저. `check.py`는 환경 변수 `DOU_DOCS_CHROME`, PATH의 chrome과 chromium, macOS 앱 폴더, Playwright 캐시 순서로 찾는다. 못 찾으면 점검을 건너뛰었다고 알리고 종료 코드 0으로 끝낸다.

## 문서 만드는 순서

1. **양식을 고른다.** 아래 양식 목록에서 고른다. 맞는 양식이 없으면 빈 틀을 쓴다.
2. **복사해 채운다.** 양식 파일을 작업 폴더에 복사하고 `<body>` 안의 `{{ }}` 자리표를 모두 바꾼다. 양식에 `.md` 지침이 있으면 먼저 읽는다. 줄과 항목은 복사해 늘리거나 지운다. `<style id="dou-fonts">`, `<style id="dou-theme">`, `<style id="dou-components">`는 고치지 않는다. 양식 파일의 앞 650줄쯤은 CSS다. 읽을 때는 `<body>`부터 읽는다.
3. **코드를 표기한다.** 코드는 아래 "코드 블록 표기"대로 넣는다.
4. **글꼴과 문법 색을 넣는다.** `python3 <SKILL_DIR>/scripts/render.py <채운 파일> <결과 파일>`. 두 경로가 같아도 된다.
5. **점검한다.** `python3 <SKILL_DIR>/scripts/check.py <결과 파일>`. 1280 폭에서 표와 그림이 잘리지 않는지는 캡처로 본다.

`render.py`는 세 가지를 한다. `dou-theme`와 `dou-components` 자리에 이 스킬의 CSS를 새로 넣는다. 코드 블록에 `dou-tk-*` 색 클래스를 붙인다. 문서에 쓰인 글자만 고른 글꼴 둘을 `dou-fonts` 자리에 넣는다. 본문 글꼴은 Pretendard를 줄인 'Dou Sans', 코드 글꼴은 Monaspace Neon을 줄인 'Dou Mono'다. 같은 파일에 여러 번 돌려도 결과가 같다. 결과 문서의 글을 고쳤으면 다시 돌린다. 새로 쓴 글자가 넣어 둔 글꼴에 없을 수 있다.

`check.py`의 종료 코드는 셋이다. 0은 통과이거나 건너뜀이다. 1은 기준 미달이다. 15px 미만 글자가 20%를 넘거나 가장 작은 글자가 13.5px보다 작을 때다. 2는 브라우저가 있는데 측정하지 못했을 때다. 스크립트, 외부 주소, 남은 자리표, 빠진 글꼴은 "알림" 줄로 알리고 종료 코드는 바꾸지 않는다. `--json`을 붙이면 값을 JSON으로 낸다.

## 양식 목록

| 양식 | 파일 | 지침 | 쓰는 때 |
|---|---|---|---|
| 회고 | `assets/templates/retro.html` | `assets/templates/retro.md` | 세션, 프로젝트, 주간 회고 |
| 빈 틀 | `assets/templates/blank.html` | 없음 | 맞는 양식이 없는 문서. 머리, 요약 상자, 표, 코드 블록 예시가 있다 |

빈 틀에 없는 부품(두 칸 배치, 항목 목록, 번호 목록, 체크 목록, 이름과 값 목록)은 `references/DOU-DOCS-THEME.md`의 부품 표와 `retro.html`에서 가져온다.

## 코드 블록 표기

- 여러 줄 코드는 `<pre class="dou-code" data-lang="ts">`와 `</pre>` 사이에 넣는다. 안에 `<code>`를 겹쳐 넣지 않는다.
- 코드의 `<`, `>`, `&`는 `&lt;`, `&gt;`, `&amp;`로 쓴다.
- `data-lang`에는 Pygments 언어 이름을 쓴다. 예: `ts`, `py`, `bash`, `json`, `sql`, `php`, `yaml`.
- `data-lang`이 없거나 모르는 이름이면 `render.py`가 색 없이 그대로 두고 알린다.
- 문장 안의 짧은 코드는 `<code>`로 쓴다. 색은 넣지 않는다.

## 지킬 규칙 요약

이 테마로 만든 문서에 적용하는 규칙이다. 전체 규칙과 부품 표는 `references/DOU-DOCS-THEME.md`에 있다.

- 밝은 화면만 쓴다. `<meta name="color-scheme" content="light">`를 두고 `prefers-color-scheme` 규칙과 테마 전환 버튼을 넣지 않는다.
- 파일 하나다. 외부 주소를 부르지 않고 스크립트를 넣지 않는다.
- 본문 16.5px, 표 15.5px 이상, 가장 작은 글자 13.5px. `word-break: keep-all`을 유지한다.
- 색은 `--dou-*` 변수만 쓴다. 새 색을 만들지 않는다.
- 결론을 문서 맨 위에 둔다. 표 한 칸은 두 문장 안쪽이다.
- 환자 진료 내용과 비밀 값을 넣지 않는다.

## 다른 스킬이 가져다 쓰는 법

- **폴더 찾기.** 쓸 수 있는 스킬 목록에 `dou-docs-theme`이 있는지 본다. 폴더는 자기 스킬 폴더 옆(`<SKILL_DIR>/../dou-docs-theme`), 프로젝트의 `.claude/skills/`와 `.agents/skills/`, 홈의 `~/.claude/skills/`와 `~/.agents/skills/` 순서로 `dou-docs-theme/SKILL.md`가 있는 곳을 찾는다. 없으면 설치 명령을 안내한다.
- **색과 글자 값만.** 문서 `<head>`에 `<style id="dou-theme"></style>`를 두고 `render.py --styles-only <입력> <출력>`을 돌린다. `assets/dou-docs-theme.css`를 읽어 직접 넣어도 된다.
- **부품까지.** `<style id="dou-components"></style>`도 둔다. 부품 CSS는 `p`, `h1`, `code` 같은 기본 요소의 모양도 정한다. 자기 CSS가 있는 문서에는 겹치는 규칙을 확인하고 넣는다.
- **글꼴만.** `python3 scripts/embed_fonts.py <입력> <출력>`. 문서의 `font-family`는 본문에 `var(--dou-font)`, 코드에 `var(--dou-mono)`를 쓴다.
- **문법 색만.** `scripts/highlight.py`의 `highlight_block(code, language)`가 `dou-tk-*` 클래스를 붙인 HTML을 돌려준다.
- **CSS를 고쳤을 때.** 양식 파일에도 같은 CSS가 들어 있다. `render.py --styles-only`를 양식마다 돌려 맞춘다. 명령은 `references/DOU-DOCS-THEME.md`의 "고칠 때"에 있다.

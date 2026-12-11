# dou docs theme (초안 0.3, 2026-12-11)

release-showcase 문서의 모양을 기준으로 삼은 사내 문서 공통 테마(dou docs theme)다. 문서를 만드는 스킬이 달라도 같은 값과 규칙을 쓴다. 값은 `assets/dou-docs-theme.css`의 `--dou-*` 변수 한 곳에 있다. 이 테마를 쓸지는 문서를 만드는 사람이 정한다. 아래는 테마를 쓰는 문서에 적용하는 규칙이다.

경로는 모두 dou-docs-theme 스킬 폴더 기준이다.

## 화면

- 밝은 화면만 쓴다. 어두운 화면 규칙과 테마 전환 버튼을 넣지 않는다. `<meta name="color-scheme" content="light">`를 넣는다.
- 바탕은 옅은 회색 `--dou-bg`, 문서 본문은 흰 카드 `--dou-card` 위에 놓는다. 카드는 테두리 1px `--dou-line`, 둥근 모서리 `--dou-radius-lg`(26px), 그림자 `--dou-shadow`.
- 큰 어두운 면을 쓰지 않는다. 어두운 바탕은 코드 블록(`--dou-code-bg`)에만 쓴다.
- 코드 블록에는 문법 색을 입힌다. 색은 다섯 가지다. 예약어 파랑, 문자열 초록, 숫자와 상수 주황, 함수와 형 이름 청록, 주석 회색(`--dou-code-*`). 문서를 만들 때 `scripts/render.py`가 `scripts/highlight.py`로 `dou-tk-*` 클래스를 붙이고, 문서에는 스크립트를 넣지 않는다. 인쇄에서는 코드 블록을 옅은 바탕으로 바꾸고 색 값도 진한 쪽으로 바뀐다.

## 색

- 강조색은 파랑 `--dou-blue` 하나다. 링크, 번호, 강조 막대, 선택 상태에 쓴다. 옅은 바탕은 `--dou-blue-soft`.
- 상태 표시는 초록(정상·완료), 주황(주의·확인 필요), 빨강(위험·장애) 세 가지다. 글자는 진한 값, 바탕은 `-soft` 값을 쓴다. 보라는 보조 분류에만 쓴다.
- 글자는 `--dou-ink`(제목·본문), `--dou-ink-2`(본문 보조), `--dou-ink-3`(이름표·캡션)이다. 본문에 `--dou-ink-3`보다 흐린 색을 쓰지 않는다.
- 크림색 바탕, 세리프 제목, 주황 강조 조합을 쓰지 않는다.

### Ondo UI와 맞춘 것

색은 제품 디자인 시스템 Ondo UI(`douinc/ondo-ui`)의 팔레트에서 골랐다. Ondo UI는 Tailwind 색 단계를 쓴다.

| 테마 변수 | 값 | 디자인 시스템에서의 자리 |
|---|---|---|
| `--dou-blue` | `#1d4ed8` | blue-700. Primary(blue-500 `#3B82F6`)와 같은 계열의 진한 단계 |
| `--dou-blue-2` | `#3b82f6` | blue-500, Primary. 막대와 점 같은 그림 요소에만 쓴다 |
| `--dou-blue-soft`, `--dou-blue-line` | `#eff6ff`, `#bfdbfe` | blue-50, blue-200 |
| `--dou-chart-1`부터 `-5` | `#93c5fd` `#3b82f6` `#2563eb` `#1d4ed8` `#1e40af` | chart-1부터 chart-5 |
| `--dou-green`, `--dou-amber`, `--dou-red` | `#15803d`, `#c2410c`, `#b91c1c` | success, warning, destructive와 같은 계열의 700 단계 |
| `--dou-ink`, `--dou-ink-2` | `#040711`, `#4d5562` | 제목과 본문 글자, 보조 글자 |
| `--dou-line`, `--dou-bg` | `#e4e4e7`, `#f4f4f5` | zinc-200, zinc-100 |
| `--dou-code-bg` | `#18181b` | zinc-900 |
| `--dou-radius-sm`, `--dou-radius`, `--dou-radius-lg` | 10, 18, 26px | radius-lg, 2xl, 4xl |

코드 글꼴도 Ondo UI와 같은 Monaspace Neon이다. 쓰인 글자만 골라 400, 700 두 굵기를 'Dou Mono'라는 이름으로 파일에 넣는다(문서 하나에 60KB쯤). Monaspace의 라이선스는 SIL OFL 1.1이고 'Monaspace'와 하위 이름 'Neon'이 예약 이름이라 줄여 만든 글꼴에 그 이름을 쓸 수 없다. 원본 글꼴과 라이선스 원문은 `assets/fonts/`에 있고, 넣은 글꼴 안에는 저작권 표기와 라이선스 표기(이름 표 7, 13번)를 남긴다. 한글은 Dou Mono에 없어 Dou Sans로 보인다.

맞추지 않은 것과 이유는 이렇다.

- Primary `#3B82F6`을 글자색으로 쓰지 않는다. 흰 바탕 대비가 3.7:1이라 본문 크기 글자 기준 4.5:1에 못 미친다.
- `--dou-ink-3`은 `#5f6879`다. 옅은 바탕(`--dou-bg`, `--dou-blue-soft`) 위에서도 4.5:1을 넘는 값으로 골랐다.
- 코드 블록은 어두운 바탕을 유지한다. Ondo UI 문서 사이트는 밝은 바탕을 쓴다.
- 파랑을 누를 수 있는 요소에만 쓰지 않는다. 문서에는 누를 요소가 거의 없어 이름표와 요약 강조에 쓴다.


## 글자

- 글꼴은 Pretendard다. 굵기는 400, 600, 700만 쓴다. 파일 안에 글꼴을 넣어 Windows에서도 같은 화면이 나오게 한다(`scripts/embed_fonts.py`. `scripts/render.py`가 함께 돌린다).
- 파일에 넣는 글꼴 이름은 `Dou Sans`다. Pretendard에서 쓰인 글자만 고른 파생본이고, OFL이 `Pretendard`라는 이름을 원본에만 쓰게 하므로 이름을 바꿨다. 라이선스 고지는 도구가 CSS 주석으로 함께 넣는다. Pretendard 원본과 라이선스 원문 `Pretendard-OFL.txt`도 `assets/fonts/`에 있다.
- 본문 16.5px, 줄 간격 1.7. 표 15.5px 이상. 가장 작은 글자도 13.5px. 그림(SVG) 안 글자도 화면에서 13px 아래로 내려가지 않게 한다. `scripts/check.py`가 1280 폭에서 그려 잰다.
- `word-break: keep-all`로 낱말 중간에서 줄이 끊기지 않게 한다.
- 제목은 `--dou-h1`(문서 제목), `--dou-h2`(절), `--dou-h3`(소절). 자간은 제목에만 -0.02em 안팎.
- 굵은 글씨는 답과 핵심어에만 쓴다. 이름표와 설명은 보통 굵기다.
- 화면 문구와 이름표는 한글로 쓴다. ABSTRACT, TL;DR, Contents 같은 영어 이름표를 쓰지 않는다.

## 배치

- 본문 카드 폭은 `--dou-sheet`(960px), 글줄은 `--dou-measure`(760px) 안쪽이다. 표와 그림은 카드 폭을 다 써도 된다.
- 묶음은 가로 실선과 여백으로 나눈다. 상자와 세로선을 겹쳐 쓰지 않는다.
- 표 칸에는 짧은 말만 넣는다. 한 칸에 두 문장을 넘기지 않는다.
- 결론을 문서 맨 위에 둔다.
- 1280 폭에서 표와 그림이 잘리지 않는지 캡처로 확인한다.

## 파일

- 파일 하나짜리 HTML이다. 외부 CDN, 외부 글꼴, 외부 스크립트를 부르지 않는다.
- `localStorage` 같은 브라우저 저장소가 없어도 열려야 한다(문서 보기 화면이 sandbox다).
- 인쇄할 때는 바탕색과 그림자를 뺀다.

## 부품

`assets/dou-docs-components.css`에 있다. 양식들이 같이 쓴다. 쓰는 모양은 `assets/templates/retro.html`과 `assets/templates/blank.html`에 있다.

| 부품 | 클래스 | 쓰는 곳 |
|---|---|---|
| 문서 카드 | `dou-sheet` | `<main>`. 바로 아래 `<section>`은 가로 실선으로 나뉜다 |
| 머리 | `dou-head`, `dou-eyebrow`, `dou-meta`, `dou-meta-item` | 종류, 제목, 작성자, 날짜 |
| 이름표 | `dou-k` | 값 앞에 붙는 흐린 이름 |
| 상태 칩 | `dou-chip`과 `ok`, `info`, `warn`, `bad` | 상태 한 낱말. 덧붙이는 이름이 없으면 회색이다 |
| 요약 상자 | `dou-summary`, `dou-summary-label` | 문서 맨 위 결론 |
| 표 | `dou-table` | 첫 칸은 굵게 나온다 |
| 두 칸 배치 | `dou-pair` | 나란히 견줄 두 묶음 |
| 항목 목록 | `dou-items`, `dou-sub` | 줄마다 가로 실선. `dou-sub`는 덧붙이는 한 줄 |
| 번호 목록 | `dou-numbered` | `<li>`의 첫 `<p>`가 굵은 문장, 다음 `<p>`가 설명 |
| 체크 목록 | `dou-checks`, `dou-check`, `dou-check-box`, `dou-check-text`, `dou-check-meta`, `dou-check-field` | 할 일. 끝낸 줄은 `done`을 덧붙인다 |
| 이름과 값 목록 | `dou-facts`, `dou-fact` | `<dl>` 안에 `<dt>`와 `<dd>` |
| 코드 블록 | `dou-code` | `<pre class="dou-code" data-lang="ts">` |
| 꼬리 | `dou-foot` | 양식 이름과 판 |
| 줄 폭, 줄바꿈 막기 | `dou-measure`, `dou-nw` | 긴 문단의 폭 제한, 끊기면 안 되는 낱말 |

## 고칠 때

- 테마 값은 `assets/dou-docs-theme.css`, 부품은 `assets/dou-docs-components.css`만 고친다.
- 양식 파일에도 같은 CSS가 들어 있다. 문서 아카이브 양식으로 올릴 때 파일 하나여야 하기 때문이다. CSS를 고친 뒤 양식마다 아래 명령을 돌려 맞춘다.

```bash
python3 scripts/render.py --styles-only assets/templates/retro.html assets/templates/retro.html
python3 scripts/render.py --styles-only assets/templates/blank.html assets/templates/blank.html
```

- `retro.html`이 바뀌면 문서 아카이브에 등록한 양식도 다시 올린다.

## 스킬별 적용

스킬의 원본 파일은 고치지 않는다. 테마는 덧씌우는 CSS와 후처리로 넣는다.

| 스킬 | 넣는 방법 |
|---|---|
| korean-report-skills | `tokens.css` 값 덧씌움, 본문을 카드에 넣음, 그림 글자 키움, 영어 이름표 한글화 |
| doc-html-report | 템플릿의 CSS 변수 값을 `--dou-*`로 바꿈, CDN 글꼴 대신 내장 글꼴 |
| html-plan | 런타임 CSS 변수 덧씌움, `data-theme="light"`, 한글 줄바꿈, 화면 문구 한글화 |
| Kami | 한국어 한 장짜리 템플릿의 색·글꼴 값을 `--dou-*`로 바꿈 |

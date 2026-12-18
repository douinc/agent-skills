# 장의 틀, 부품, 속성, 글 쓰기

장의 HTML은 시작 덱(`assets/starter/slides.html`, `deck init`이 복사한다)에 틀마다 하나씩 들어 있다. 여기서는 어느 틀을 언제 쓰는지, 부품과 속성이 무엇인지 적는다. 틀을 고른 뒤 시작 덱에서 그 장을 복사해 내용을 바꾼다.

## 1. 장의 뼈대

```html
<section class="slide" id="kpi" data-y="body" data-t="성과 지표" data-bg="1">
 <p class="eb">성과 지표</p>
 <h2 class="t">숫자로 본 <span class="hl">1차년도</span></h2>
 <div class="grow grid grid-cols-3 gap-[24px] mt-[24px] stg"> … </div>
 <p class="src">근거: 계약서, 제안요청서</p>
 <aside class="nt">발표자 노트. (다음) 넘기는 자리.</aside>
</section>
```

- 장의 안쪽 여백은 위 112, 좌우 120, 아래 140px이다. 쓸 수 있는 자리는 1680x828px이다.
- 위에서부터 눈썹글(`eb`) → 제목(`t`) → 내용 → 근거 줄(`src`, 왼쪽 아래에 붙는다) 순서다. 질문 카드처럼 내용이 곧 제목인 장은 `t`를 뺀다.
- 내용을 남는 높이에 채우려면 내용 상자에 `grow`를 붙인다.

### 장의 속성

| 속성 | 뜻 | 값 |
|---|---|---|
| `id` | 주소(`#id`)와 찍은 그림의 이름. 꼭 쓴다 | 영문으로 시작 |
| `data-t` | 장 이름. 전체 장 보기와 노트의 "다음"에 나온다. 꼭 쓴다 | 짧은 낱말 |
| `data-y` | 구역. 머리글 오른쪽에 구역 이름이 나온다 | `deck.json`의 `sections` 키 |
| `data-tr` | 이 장이 들어오는 움직임 | `depth`(기본), `beam`(빛이 쓸고 감, 간지), `iris`(원이 열림, 표지·맺음·화면 장) |
| `data-bg` | 바탕 빛의 자리 0~5. 이웃한 장과 다르게 준다 | 숫자 |
| `data-hud="off"` | 머리글과 바닥글을 숨긴다 | 표지 |
| `data-hook` | 단계가 바뀔 때 부를 동작 | `flow`, 또는 `deck.js`에 넣은 이름 |
| `data-beats` | `data-b` 없이 단계 수만 정할 때 | 숫자 |
| `data-links` | 상자를 잇는 곡선 | `'[["#a","#b"],…]'` |

장의 class: `cover`(표지, 맺음), `div`(간지, 가운데 정렬), `deep`·`brandbg`·`accentbg`(색 면).

### 나타나는 순서

| 쓰는 법 | 움직임 |
|---|---|
| `data-b="1"` | 한 번 넘겨야 나타난다. `2`, `3`으로 이어 간다. `0`은 처음부터 보이되 같은 움직임으로 들어온다 |
| `class="stg"` | 자식이 0.1초 간격으로 차례로 들어온다. 카드 묶음에 쓴다 |
| `class="rise"` | 제목이 낱말 단위로 떠오른다. 표지, 요지, 간지의 제목에만 쓴다 |
| `<span class="cnt" data-to="24">24</span>` | 숫자가 0에서 올라간다. `data-to`는 숫자만. "약", "만 건+" 같은 글자는 밖에 둔다 |
| `class="draw"` + `pathLength="1"` | SVG 선이 그어진다 |
| `class="bar-i"` + `style="width:86%"` | 가로 막대가 자란다 |

단계는 말하는 순서를 따른다. 질문을 보이고 답을 넘겨서, 현황을 보이고 대책을 넘겨서 보인다. 한 장의 단계는 넷을 넘기지 않는다.

## 2. 장의 틀

괄호 안은 시작 덱의 장 id다.

| 틀 | 언제 | 뼈대 |
|---|---|---|
| 표지 (`title`) | 첫 장 | `slide cover` + `art` + 로고 줄 + 행사·윗줄·제목(150~200px)·한 문장 + 날짜 줄 |
| 요지 (`summary`) | 표지 다음. 결론을 먼저 | 큰 제목(64px, `rise`) + 카드 셋(`gl dk`, `gl br`, `gl`), 카드마다 아이콘·큰 숫자나 낱말·소제목·덧글 |
| 둘을 견주기 (`compare`) | 제품 둘, 이전과 이후, 역할 둘 | `grid-cols-2` + `gl prod` 둘 + 가운데 `arrow-flow` |
| 기능 카드 (`features`) | 방법·기능·대상 셋~넷 | `grid-cols-4` + `gl devc`, 아래에 `gl dk` 띠(`data-b="1"`) |
| 숫자판 (`kpi`) | 실적과 지표 4~12개 | `grid-cols-4` + 카드마다 `big`(숫자)·이름·`k`(기준). 중요한 것만 `gl dk` |
| 간지 (`div1`, `div2`) | 부가 바뀔 때 | `slide div deep` + `sheet glowsheet` + `num`(PART 1) + `h1.rise` + `lede` |
| 질문과 답 (`qa3`, `qa4`) | 질의응답, 예상 질문, 반론과 답 | `qgrid c1`·`c2`·`c2 r2`·`c3` + `gl qc`(번호 `qn`, 질문 `qq`, 답 `qa`, 요점 `pt`) |
| 단계 흐름 (`flow`) | 절차, 한 건이 지나가는 길 | `data-hook="flow"` + `rail` + `tok` + 단계 `s`(`dot`, 이름, 설명) |
| 연결 그림 (`link`) | 들어오는 곳 → 가운데 → 나가는 곳 | `data-links` + `svg.lk` + id 붙은 카드 |
| 실제 화면 (`screen`) | 화면 캡처, 시연 영상 | `grid-cols-[1000px_1fr]` + `gl win`(창 틀) + 설명 카드 |
| 표와 상태 (`table`) | 요구사항 이행, 일정, 비교표 | `gl` 안의 `table.tb` + 상태 `st` / 조사 결과는 `bar-i` |
| 하지 않는 것 (`donts`) | 금지 표현, 흔한 오해 | `grid-cols-2` + `gl dont`(지운 말 `s`, 대신 할 말) |
| 번호 원칙 (`rules`) | 기억할 것 셋~다섯 | `gl rule`을 `data-b="0…4"`로 한 줄씩 |
| 목록과 인용 (`handoff`) | 목록 + 한마디 | 왼쪽 목록, 오른쪽 `gl dk` 안의 `say-big` |
| 맺음 (`end`) | 마지막 장 | `slide div cover` + `art` + 한 문장(96px) + 감사·질의응답 + 로고·연락처 |

카드 수에 따른 칸: 둘 `grid-cols-2`, 셋 `grid-cols-3`, 넷 `grid-cols-4`나 2x2, 다섯 `grid-cols-5`(카드 글은 두 줄까지), 여섯 3x2, 여덟 4x2, 그보다 많으면 장을 나눈다.

### 시작 덱에 없는 틀

**영상이 든 화면 장.** 그림 자리에 영상을 넣는다. 그 장이 열리면 처음부터 재생된다.

```html
<div class="gl win"><div class="bar"><i></i><i></i><i></i><span>서비스 · 화면 이름 · 실제 화면</span></div>
 <video src="img/demo.mp4" poster="img/demo.jpg" muted loop playsinline aria-label="무엇을 하는 모습인지"></video></div>
```

**말한 것이 정리되는 모습.** 왼쪽에 말풍선(`say`), 가운데 화살표, 오른쪽에 정리된 표. 넘기면 말의 낱말에 밑줄이 생기고 표의 줄이 나타난다.

```html
<div class="grow grid grid-cols-[.92fr_auto_1.08fr] gap-[40px] mt-[30px] items-center">
 <div class="say gl p-[36px_38px] text-[36px] leading-[1.5] font-semibold" style="border-radius:32px 32px 32px 8px">“<u data-b="1">장비가 고장</u> 나서 <u data-b="1">저녁 6시까지</u> 받기 어렵습니다.”</div>
 <div class="ic dk" style="width:76px;height:76px;border-radius:50%"><i data-lucide="arrow-right"></i></div>
 <div class="gl p-[28px_34px]"><div class="k mb-[10px]">정리된 초안</div>
  <div class="grid grid-cols-[170px_1fr] gap-[18px] text-[27px] py-[14px] border-0 border-t border-solid border-deep/10" data-b="1"><span class="text-mute">사유</span><b>장비 사용 불가</b></div>
  <div class="grid grid-cols-[170px_1fr] gap-[18px] text-[27px] py-[14px] border-0 border-t border-solid border-deep/10" data-b="1"><span class="text-mute">해제 예정</span><b>오늘 18:00</b></div>
  <div class="stamp" data-b="2">승인 후 반영</div></div>
</div>
```

**범례.** 색에 뜻을 줬으면 요지나 범위 장에서 한 번 알린다.

```html
<div class="grid grid-cols-2 gap-[10px_30px] text-[24px] text-body"><span><i class="sw"></i>올해 구축</span><span><i class="sw h"></i>올해 예시 구현</span><span><i class="sw e"></i>내년 계획</span><span><i class="sw ac"></i>현장 연계</span></div>
```

**연차·단계 계획.** 왼쪽에 연차 카드 셋을 세로로, 오른쪽에 그 연차의 그림이나 범위. 연차마다 `data-b`로 넘긴다.

```html
<div class="gl p-[22px_26px] mb-[16px] grid grid-cols-[130px_1fr] gap-[18px]" data-b="0"><b class="text-[44px] font-extrabold leading-none text-deep">2026<span class="block text-[23px] font-semibold text-mute mt-[8px]">1차년도</span></b><p class="m-0 text-[24px] leading-[1.45] text-body"><strong class="block text-[27px] text-ink mb-[4px]">그 해의 한 줄</strong>그 해에 하는 일</p></div>
```

**장에서 눌러 보는 것.** 버튼이나 슬라이더를 장에 두면 그 위의 클릭은 넘김으로 치지 않는다. 버튼이 아닌 요소를 누르게 하려면 `data-live`를 붙인다. 동작은 덱 폴더의 `deck.js`에 쓴다.

```js
// deck.js: 단계가 바뀔 때마다 불린다. s는 장, b는 지금 단계
window.DECK_HOOKS = {
  years(s, b) { s.dataset.v = Math.min(2, b); }   // <section data-hook="years" data-beats="2">
};
```

## 3. 부품

| class | 무엇 | 변형 |
|---|---|---|
| `gl` | 유리판 카드. 안쪽 여백은 `p-[28px_32px]`처럼 직접 준다 | `br` 대표색 기운, `ac` 둘째 색 기운, `wn` 노랑, `dk` 짙은 판, `w` 색 면 위의 흰 판 |
| `eb` | 눈썹글. 앞에 점이 붙는다 | `ac`, `dk`. 뒤에 `<span class="secno">Q1–Q3</span>` |
| `t` | 장 제목 58px | `<span class="hl">`로 형광펜, `hl ac` |
| `lede` | 제목 아래 풀이 28px | |
| `k` | 덧붙이는 글 24px, 흐린 색 | |
| `big` | 큰 숫자 96px. 단위는 `<small>` | `style="font-size:64px"`로 줄인다 |
| `src` | 근거 줄. 장 왼쪽 아래에 붙는다 | |
| `ic` | 아이콘 칩 64px. 안에 `<i data-lucide="…">` | `s` 52px, `l` 84px, `ac`, `dk` |
| `pill` | 알약 꼬리표 | `dash`, `ac`, `w` |
| `st` | 표 안의 상태 | `ok` 채움, (없음) 테두리, `doc` 짙은 테두리, `no` 점선 |
| `sw` | 범례 색 칸 | `h` 빗금, `e` 빈 점선, `d` 점, `ac` |
| `ckp` | 노란 `확인 중` 표시 | |
| `win` | 창 틀. `bar` 안에 `<i></i><i></i><i></i><span>이름</span>` | `crop`(높이를 정하고 위쪽만 보이기) |
| `tb` | 표 | 첫 칸은 굵게 나온다 |
| `disc` | 색 면 위의 흰 원판 | `float`와 함께 |
| `sheet` | 장 바닥에 까는 겹 | `glowsheet`(간지의 빛) |

아이콘 이름은 Lucide 0.468의 것을 쓴다(`hospital`, `layers`, `target`, `shield-check`, `chart-column`, `layout-dashboard`, `triangle-alert`, `circle-play` …). 이름이 바뀐 것이 많으니 `deck check`로 확인한다. 아이콘은 카드마다 뜻이 다른 것을 고르고, 뜻이 없으면 붙이지 않는다.

Tailwind는 3.4를 쓴다. 크기는 대괄호 값으로 준다(`text-[26px]`, `gap-[22px]`, `p-[24px_28px]`, `grid-cols-[1.15fr_1fr]`, `min-h-[400px]`). 기본 초기화(preflight)는 꺼져 있어서 `<p>`, `<h3>`에는 여백이 남아 있다. `m-0`을 붙이거나 부품 class를 쓴다. 테두리는 `border-0 border-t border-solid border-deep/10`처럼 굵기·모양·색을 모두 적는다.

## 4. 글자 크기

| 자리 | 크기 |
|---|---|
| 표지 제목 | 150~200px |
| 간지 제목 | 150px |
| 맺음 한 문장 | 96px |
| 큰 숫자 | 64~96px |
| 장 제목 | 58px(요지는 64px) |
| 카드 제목 | 30~38px |
| 본문, 카드 설명 | 24~29px |
| 덧글, 표, 꼬리표 | 20~24px |
| 가장 작은 글자 | 18px. 머리글과 바닥글만 17px |

같은 줄의 카드는 글자 크기를 같게 둔다. 카드가 적어 자리가 남으면 글자를 키우고(질문 카드의 `c1`, `c2`가 그렇게 한다) 빈 채로 두지 않는다.

## 5. 글 쓰기

- 제목은 한 문장, 두 줄 안쪽이다. 결론을 쓰고, 형광펜(`hl`)은 그 문장에서 한 군데만 친다.
- 카드의 글은 제목 한 줄과 설명 두세 줄이다. 설명은 문장 하나로 쓴다.
- 숫자에는 단위와 기준을 붙인다("약 15곳", "중소·2차 병원"). 출처는 `src`나 노트에 적는다. 재료에 없는 숫자는 쓰지 않는다.
- 같은 것은 덱 끝까지 같은 이름으로 부른다. 제품 이름, 기관 이름, 기능 이름을 장마다 바꿔 부르지 않는다.
- 말투는 자리에 맞춘다. 교육과 소개는 "~합니다", 공식 보고는 "~함"이나 "~했습니다"로 쓰고 한 덱 안에서 섞지 않는다.
- 하지 않는 일과 아직 안 되는 일도 쓴다. "되는 것"만 늘어놓은 덱은 질문에서 무너진다. 확인하지 못한 것은 `확인 중`으로 표시한다.
- 꾸미는 말("혁신적인", "획기적인", "완벽한")과 뜻 없는 영어 구호를 쓰지 않는다. 낱말 대신 숫자와 화면으로 보인다.
- 노트는 말할 문장으로 쓴다. 장의 글을 그대로 읽는 문장이 아니라 장에 없는 맥락, 넘기는 자리 `(다음)`, 질문이 나왔을 때의 답과 조심할 말 `(질문 대비: …)`을 적는다.

## 6. 흔한 실수

| 실수 | 고치는 법 |
|---|---|
| 한 장에 카드 아홉 개와 표를 함께 넣음 | 장을 나눈다. 장 수가 느는 것은 괜찮다 |
| 넘쳐서 글자를 16px로 줄임 | 글을 줄이거나 칸 수를 바꾼다. `audit`가 작은 글자를 잡는다 |
| 모든 카드에 `data-b`를 붙임 | 묶음은 `stg`로 한 번에, `data-b`는 말이 끊기는 자리에만 |
| 색 값을 `style="color:#1e77e0"`로 씀 | `text-brand`, `var(--brand)`로 쓴다 |
| 표지 제목이 세 줄로 넘어감 | 제목은 이름만 쓰고 풀이는 윗줄과 아랫줄로 보낸다 |
| 간지 없이 스무 장이 이어짐 | 부를 나눠 간지를 넣는다 |
| 노트가 비었거나 장의 글과 같음 | 말할 문장과 넘기는 자리를 쓴다 |
| 장마다 다른 모양을 새로 지음 | 틀을 다시 쓴다. 같은 종류의 내용은 같은 틀로 보인다 |

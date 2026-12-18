# 테마와 표지 그림 고르기

틀은 모든 덱이 같다. 덱마다 달라지는 것은 색, 표지와 맺음의 그림, 로고와 화면 자료다. 이 셋은 **무엇을 말하는 덱인지**와 **누가 보는지**로 정한다. 두 본보기가 그렇게 갈렸다.

| | 새록·미리봄 영업 교육 | JEMS 1차년도 성과보고 |
|---|---|---|
| 보는 사람 | 협력사 영업사원 | 발주기관(지자체 지원단)과 평가 위원 |
| 주체 | 도우의 제품 | 발주기관의 사업. 도우는 수행사 |
| 색 | 도우 남색·파랑, 주의는 노랑(`dou`) | 발주기관 리플렛의 진초록·잎색·빨강(`forest`) |
| 표지 로고 | 도우 · 협력사 이름 | 발주기관 · 수행사 둘 |
| 그림 | 점 물결. 간지에는 그림 없음 | 점 물결, 본문에 지역 해안선 지도, 간지에 사업 캐릭터 |
| 말투 | "~합니다", 현장 말 | "~함", "~했습니다", 공식 보고 |

## 1. 색 정하기

차례대로 묻는다.

1. **누구의 일인가.** 받는 곳의 사업이나 제품을 보고하는 자리면 받는 곳의 색을 쓴다. 도우의 제품과 회사를 소개하거나 가르치는 자리면 `dou`를 쓴다.
2. **받는 곳의 색을 어디서 읽는가.** 로고 파일(SVG의 `fill`), 받는 곳의 리플렛·누리집·기존 발표 자료에서 읽는다. 눈대중으로 짓지 않는다. 읽을 곳이 없으면 `dou`로 두고 보고에 적는다.
3. **색이 몇 개인가.** 대표색 하나면 `--brand`만 준다. 로고에 뚜렷한 둘째 색이 있으면 `--accent`로 준다. 바탕으로 쓸 짙은 색이 정해져 있으면 `--deep`으로 준다.

```bash
deck theme --brand '#0f8a5f'
deck theme --brand '#63a531' --accent '#e3373e' --deep '#17401a'
```

출력된 색 묶음을 `deck.json`의 `theme`에 넣는다. 함께 나오는 대비 표에서 `낮음`이 있으면 그 색만 손으로 고친다. 대표색이 밝아 흰 글자가 안 읽히면 `brandbg` 간지를 쓰지 않고 `deep` 간지만 쓴다.

`theme`을 쓰는 세 가지 꼴.

```json
"theme": "dou"
"theme": { "base": "dou", "accent": "#e0559a" }
"theme": { "brand": "#0f8a5f" }
```

첫째는 있는 테마 그대로, 둘째는 있는 테마에서 몇 색만 바꾸기, 셋째는 대표색에서 나머지를 만들기다. 열여섯 색을 모두 적으면 그대로 쓴다.

### 색의 자리

| 이름 | CSS 변수 | Tailwind | 쓰이는 곳 |
|---|---|---|---|
| `ink` | `--ink` | `text-ink` | 제목과 굵은 글자 |
| `body` | `--body` | `text-body` | 본문 |
| `mute` | `--mute` | `text-mute` | 덧붙이는 글, 근거 줄, 머리글 |
| `paper` | `--paper` | `bg-paper` | 전체 장 보기 바탕, 창 틀 |
| `deep`, `deep2` | `--deep`, `--deep2` | `bg-deep`, `text-deep`, `bg-deep-2` | 짙은 간지, 짙은 카드(`gl dk`), 큰 숫자, 머리글 제목 |
| `cover` | `--cover` | `bg-cover` | 표지와 맺음의 바탕. `deep`보다 조금 더 어둡다 |
| `brand` | `--brand` | `text-brand`, `bg-brand` | 아이콘, 번호 칩, 선, 상태 `완료` |
| `brandInk` | `--brand-ink` | `text-brand-ink` | 흰 바탕 위의 대표색 글자(눈썹글, 강조). 대비 4.5 이상 |
| `tint` | `--tint` | `text-tint` | 짙은 면 위의 강조 글자, 형광펜 밑줄, 넘김 빛 |
| `soft` | `--soft` | `bg-soft` | 대표색 기운의 옅은 바탕(`gl br`, 아이콘 칩, 요점 상자) |
| `accent`, `accentSoft` | `--accent`, `--accent-soft` | `text-accent`, `bg-accent-soft` | 둘째 색. 문제, 경보, 다음 단계처럼 대표색과 갈라 보일 것 |
| `warn`, `warnSoft`, `warnInk` | `--warn` … | `bg-warn`, `text-warn-ink` | `확인 중`, 하지 않는 것. 테마가 바뀌어도 노랑으로 둔다 |

투명도를 줄 때는 `rgb(var(--brand-rgb)/.2)`나 `bg-brand/20`으로 쓴다. 색 값을 장에 직접 쓰지 않는다.

### 색으로 뜻을 나누기

대표색과 둘째 색에 뜻을 하나씩 정하고 덱 끝까지 지킨다. JEMS 덱은 잎색을 "올해 구축한 것", 빨강을 "구급 현장과 2차년도"로 썼고, 새록 덱은 파랑을 "답할 수 있는 것", 노랑을 "확인 중"으로 썼다. 뜻을 정했으면 요지 장이나 범례(`sw`)에서 한 번 알려 준다. 뜻 없이 색을 번갈아 쓰지 않는다.

## 2. 표지 그림

표지와 맺음은 같은 그림을 쓴다. 표지는 `<div class="art" data-art="…"></div>`를 장의 첫 자식으로 둔다. 그림은 오른쪽 1160px에 그려지고 왼쪽으로 스며든다. `class="art full"`이면 장 전체에 깔린다.

| `data-art` | 모양 | 어울리는 내용 | 속성 |
|---|---|---|---|
| `dotwave` | 한 점에서 퍼지는 점 물결과 반짝이는 점 몇 개 | 음성, 신호, 데이터, AI. 뜻을 정하기 어려울 때의 기본 | `data-hot="6"` 밝은 점 수, `data-hot-color="accent"`, `data-fx`, `data-fy` 중심(0~1) |
| `converge` | 여러 갈래 선이 한 점으로 모이고 한 줄이 굵게 지나감 | 통합, 연계, 여러 기관을 하나로, 표준화 | `data-lines="18"`, `data-fx`, `data-fy` |
| `orbits` | 가운데를 도는 고리와 점 | 제품군, 생태계, 협력사와 여러 주체, 플랫폼 | `data-rings="5"`, `data-fx`, `data-fy` |
| `image` | 넣은 그림이나 영상이 오른쪽에 깔림 | 현장 사진, 제품 사진, 건물, 행사 | 안에 `<img src="img/cover.jpg" alt="">` |
| `custom` | 직접 그린 SVG | 그 덱에만 맞는 그림 | 안에 `<svg viewBox="0 0 1160 1080">` |

고르는 기준.

- 먼저 **이 덱의 한 문장**을 그림으로 옮길 수 있는지 본다. "세 병원을 하나의 기준으로"면 `converge`, "말하면 기록이 된다"면 `dotwave`, "두 제품이 진료 앞뒤를 잇는다"면 `orbits`나 직접 그린 그림이다.
- 받는 곳에 뚜렷한 상징이 있으면 `custom`으로 그린다. 지역 사업이면 해안선이나 행정구역 윤곽, 제품 발표면 제품의 실루엣, 과정 설명이면 흐름선이다. 윤곽 자료(지도 좌표, 도면)가 있을 때만 그리고, 없는 것을 그럴듯하게 지어 그리지 않는다.
- 사진은 실제 현장이나 제품일 때만 `image`로 쓴다. 뜻 없는 배경 사진과 생성한 사람 사진은 쓰지 않는다.
- 공식 보고 자리일수록 그림을 줄인다. 움직임은 표지와 맺음에만 두고 본문은 내용의 움직임(단계, 숫자)만 쓴다.

### 직접 그리기

```html
<div class="art" data-art="custom">
 <svg viewBox="0 0 1160 1080" aria-hidden="true">
  <path d="M120 700 C300 520 520 560 700 420 S1000 300 1100 180" fill="none" stroke="var(--tint)" stroke-opacity=".5" stroke-width="2"/>
  <path class="draw" pathLength="1" d="M120 760 C340 640 560 660 760 500" fill="none" stroke="var(--accent)" stroke-width="5" stroke-linecap="round"/>
  <circle class="pul" cx="760" cy="500" r="22" style="stroke:var(--tint)"/>
  <circle cx="760" cy="500" r="14" fill="#fff"/>
 </svg>
</div>
```

- 색은 `var(--tint)`, `var(--brand)`, `var(--accent)`, `var(--warn)`, `#fff`만 쓴다. 테마를 바꾸면 그림도 따라 바뀐다.
- 선은 가늘게(1.5~2px) 여러 개, 강조선은 하나만 굵게(4~5px). 짙은 바탕에서는 불투명도 .1~.5로 겹친다.
- 움직임은 있는 class로 붙인다. `draw`(선 긋기, `pathLength="1"` 필요), `pul`(퍼지는 고리), `flowl`(흐르는 점선), `float`(천천히 떠 있기).
- 글자가 놓이는 왼쪽 760px에는 그림의 밝은 부분을 두지 않는다. 그림의 중심은 가로 60%, 세로 50% 근처에 둔다.
- 여러 장에서 다시 쓸 모양(지도 윤곽, 캐릭터)은 `slides.html` 맨 위에 `<svg width="0" height="0" style="position:absolute"><defs><symbol id="…">`로 한 번 정의하고 `<use href="#…">`로 쓴다.

장 하나에만 쓰는 canvas 그림이나 계산이 필요한 그림은 덱 폴더의 `deck.js`에서 그 자리(`document.querySelector('#title .art')`)에 그린다.

## 3. 로고와 자료

- 표지 윗줄(왼쪽 위 120px, 96px)에 로고를 둔다. 받는 곳이 주체면 받는 곳 로고를 맨 앞에, 도우가 주체면 도우 로고를 맨 앞에 둔다. 사이는 `<span class="w-px h-[34px] bg-white/30"></span>`로 가른다.
- 로고 높이는 32~46px로 눈에 보이는 무게를 맞춘다. 가로로 긴 로고는 낮게, 정사각형 로고는 높게 잡는다.
- 짙은 표지 위에서는 `class="logo-w"`로 한 색 흰 로고로 만든다. 색이 뜻인 로고(여러 색 심벌)는 흰 원판(`disc`)이나 흰 카드 위에 원래 색으로 올린다.
- 로고 파일은 SVG를 먼저 찾고, 없으면 투명 배경 PNG를 쓴다. 파일이 없으면 이름을 글자로 쓴다(`<span class="text-[30px] font-extrabold text-white/90">받는 곳</span>`).
- 도우 로고는 시작 덱의 `img/dou.svg`에 있다.
- 화면 캡처는 실제 화면을 쓰고 창 틀(`gl win`) 안에 넣는다. 개인정보와 실제 환자·고객 정보가 보이면 가리거나 시연용 자료로 다시 찍는다. 시연용 값이 섞였으면 노트에 적는다.
- 영상은 `<video src="img/demo.mp4" poster="img/demo.jpg" muted loop playsinline>`로 넣는다. 그 장이 열릴 때 처음부터 재생된다. 한 편은 10~20초, 2MB 안쪽으로 자른다. 소리는 쓰지 않는다.
- QR 코드는 맺음 장 왼쪽 아래에 흰 바탕 140px로 둔다. 실제 주소로 만든 그림 파일만 넣는다.

## 4. 간지와 색 면

간지는 `class="slide div deep"`, `brandbg`, `accentbg` 가운데 하나다. 부마다 다른 면을 쓰면 전체 장 보기에서 부의 경계가 보인다.

- 부가 둘이면 `deep` → `brandbg`. 셋이면 `brandbg` → `deep` → `accentbg`처럼 번갈아 쓴다.
- `accentbg`는 그 부가 둘째 색의 뜻(다음 단계, 현장, 문제)과 맞을 때만 쓴다.
- 표지와 맺음은 `cover`다. 본문 장은 흰 바탕으로 두고, 색 면을 본문 장에 쓰지 않는다.
- 캐릭터나 심벌이 있으면 간지 오른쪽에 흰 원판으로 올린다: `<div class="disc float absolute right-[170px] top-[300px]" style="width:460px;height:460px"><img src="img/mascot.svg" alt=""></div>`.

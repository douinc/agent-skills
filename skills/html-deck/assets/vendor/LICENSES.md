# 함께 넣은 남의 코드와 글꼴

`deck.py build`가 아래 파일을 결과 HTML 안에 그대로 넣는다. 결과 파일을 나눠 줄 때 따로 할 일은 없다.

| 파일 | 무엇 | 라이선스 |
|---|---|---|
| `tailwind-play.js` | Tailwind CSS 3.4.17 Play CDN 빌드. `text-[26px]` 같은 class를 브라우저에서 CSS로 바꾼다 | MIT, Tailwind Labs |
| `lucide.min.js` | Lucide 0.468.0. `<i data-lucide="이름">`을 SVG 아이콘으로 바꾼다 | ISC, Lucide Contributors |
| `pretendard.css` | Pretendard Variable의 동적 조각(woff2, 23조각)을 data URI로 담은 CSS | SIL OFL 1.1, 원문은 `Pretendard-OFL.txt` |

버전을 올릴 때는 같은 이름으로 파일을 바꾸고 `deck.py build`와 `deck.py audit`로 시작 덱을 다시 확인한다. Lucide는 버전마다 아이콘 이름이 바뀌므로 `deck.py check`가 이 파일에서 이름을 읽어 검사한다.

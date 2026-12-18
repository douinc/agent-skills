# Agent Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Skills](https://img.shields.io/badge/npx-skills-blue)](https://www.npmjs.com/package/skills)
[![Figma](https://img.shields.io/badge/Figma-Skills-F24E1E?logo=figma&logoColor=white)](./skills/)

> AI 에이전트를 위한 스킬 모음 — Agent skills for Claude Code, Copilot CLI, Codex, and Gemini CLI.
> Includes Figma MCP integration skills for icons (Iconify) and logos (SVGL).

## 설치 / Installation

### Claude Code

`npx skills` CLI를 사용해 원하는 스킬을 설치합니다.

```bash
npx skills add douinc/agent-skills@<skill-name>
```

예:

```bash
npx skills add douinc/agent-skills@ux-writing-korean
```

### Codex

Codex는 Open Agent Skills 형식의 `SKILL.md`를 읽을 수 있습니다. 원하는 스킬을 Codex 사용자 스킬 경로에 복사하면 모든 Codex 작업에서 사용할 수 있습니다.

```bash
git clone https://github.com/douinc/agent-skills.git
cd agent-skills
mkdir -p ~/.agents/skills
cp -R skills/<skill-name> ~/.agents/skills/
```

예:

```bash
cp -R skills/ux-writing-korean ~/.agents/skills/
```

설치 후 Codex에서 `$<skill-name>`으로 명시적으로 호출하거나, 스킬의 `description`과 맞는 작업을 요청하면 자동으로 사용할 수 있습니다. 새 스킬이 보이지 않으면 Codex를 재시작하세요.

### Global install

이미 이 저장소를 클론한 상태라면, Claude Code와 Codex에 같은 스킬을 전역 설치할 수 있습니다.

```bash
# Claude Code global
mkdir -p ~/.claude/skills
cp -R skills/<skill-name> ~/.claude/skills/

# Codex global
mkdir -p ~/.agents/skills
cp -R skills/<skill-name> ~/.agents/skills/
```

전체 스킬을 한 번에 설치하려면 `<skill-name>` 대신 `*`를 사용합니다.

```bash
cp -R skills/* ~/.claude/skills/
cp -R skills/* ~/.agents/skills/
```

### Claude.ai / Claude API

[Claude Code 플러그인 설치 가이드](https://docs.anthropic.com/en/docs/claude-code/skills) 참고

## 스킬 목록 / Available Skills

### UX Writing

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [ux-writing-korean](./skills/ux-writing-korean/) | 한국어 UX 라이팅 가이드 (해요체, 능동형, 긍정형, 캐주얼 경어, 명사 조합 회피) | `npx skills add douinc/agent-skills@ux-writing-korean` |
| [ko-natural](./skills/ko-natural/) | 요약·앱 카피·푸시·알림·이메일·보고서 등 사람이 읽을 한국어를 번역투·GPT체 없이 생성·교정. 타입별 프리셋과 패턴 사전 기반 린트(`scripts/lint.py`)로 검증하고, 외부 LLM 파이프라인용 프롬프트도 추출(`scripts/export.py`) | `npx skills add douinc/agent-skills@ko-natural` |

`ux-writing-korean`은 앱 UI 문구를 해요체 기준으로 다듬는 스타일 가이드이고, `ko-natural`은 요약·푸시·이메일·문서까지 포함해 번역투와 GPT체를 걷어내는 생성·교정 스킬입니다. UI 문구에서는 두 스킬의 어투 규칙이 겹칠 수 있으니, 프로젝트에서 기준으로 삼을 하나를 정해 두세요.

### Technical Writing

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [asd-ste100-ko](./skills/asd-ste100-ko/) | ASD-STE100 통제 언어 원칙을 한국어에 각색해 시스템 프롬프트·도구 설명·에이전트 간 지시문·오류 메시지에서 모호성을 제거. `Strict`/`STE-flavored` 두 모드와 양태(불확실성) 보존 원칙을 적용하고, 표준 라이브러리 린터(`scripts/ste-lint.py`)로 구조 규칙과 동의어 순환을 검사 | `npx skills add douinc/agent-skills@asd-ste100-ko` |

`ko-natural`은 사람이 자연스럽게 읽을 한국어(주어 생략·자연스러운 연결)를 목표로 하고, `asd-ste100-ko`는 AI 에이전트나 하위 시스템이 사람 개입 없이 파싱할 한국어(행위자 명시·양태 보존·1문장 1지시)를 목표로 합니다. 독자가 사람인지 에이전트·기계인지에 따라 선택해 사용하세요.

### Design

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [onboarding-design](./skills/onboarding-design/) | 회원가입 플로우, 목표 선택 퀴즈, 권한 요청 화면, 페이월 등 사용자의 첫 번째 의미 있는 행동 이전 화면을 설계·검토할 때 사용 | `npx skills add douinc/agent-skills@onboarding-design` |
| [design-md-to-shadcn](./skills/design-md-to-shadcn/) | 외부 DESIGN.md(Google Labs 디자인 토큰 포맷)를 shadcn/ui 테마의 CSS 변수로 변환·적용 | `npx skills add douinc/agent-skills@design-md-to-shadcn` |

### Video

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [intro-video](./skills/intro-video/) | 회사·제품·서비스·기능 소개 영상(내레이션 없는 모션 그래픽 / 한국어 내레이션 영상)을 HyperFrames로 제작. 브리프 계약·브랜드 토큰·사실 기반 한국어 카피·OpenRouter 내레이션과 자막·ElevenLabs 효과음과 배경음악(선택)·스틸 검수와 렌더 승인 게이트를 HyperFrames 공식 워크플로 위에 씌우고, 렌더 결과를 `scripts/verify_mp4.py`로 검증 | `npx skills add douinc/agent-skills@intro-video` |
| [demo-film](./skills/demo-film/) | 실제 제품 화면으로 한 사건이 여러 자리를 거쳐 가는 시연 영상을 제작. Playwright 여러 자리 동시 촬영(2배 화소, 단조 시계 표시, 가짜 마이크 음성 입력)·Higgsfield 실사 인물 장면과 입모양 맞추기·OpenRouter 내레이션과 현장 음성·Soniox 받아쓰기 확인·장면 목록으로 HyperFrames 조립(확대·포인터·강조·자막)·말소리 빈틈 검사·문서 아카이브 HTML과 Discord 납품까지 | `npx skills add douinc/agent-skills@demo-film` |

`intro-video`는 HyperFrames 스킬(`npx skills add heygen-com/hyperframes`)과 함께 씁니다. 내레이션과 생성 이미지·영상에는 OpenRouter 키가 필요합니다. 이 스킬 전용으로 사용 한도를 건 키를 만들어 macOS 키체인(`security add-generic-password -U -s openrouter -a intro-video -w`)이나 권한 600 키 파일에 두고, `scripts/openrouter_media.py key-check`로 확인합니다(자세한 내용은 `references/openrouter.md` "키"). 효과음·배경음악은 OpenRouter 계정의 ZDR 설정에 자주 막혀서, 스킬이 ElevenLabs 키를 쓸지 먼저 묻습니다. 쓰기로 하면 Sound Effects·Music 권한과 크레딧 한도만 건 전용 키를 만들어 키체인(`security add-generic-password -U -s elevenlabs -a intro-video -w`)이나 권한 600 키 파일에 두고, `scripts/elevenlabs_audio.py key-check`로 확인합니다(자세한 내용은 `references/elevenlabs.md` "키"). 내레이션 없는 그래픽형은 키 없이 만들 수 있습니다. 카피 문체는 `ko-natural`을 기준으로 삼습니다.

`demo-film`은 실제 화면이 나오는 시연 영상용이고, 화면 없이 그래픽만으로 만드는 소개 영상은 `intro-video`가 맡습니다. HyperFrames 스킬, Node 22.6 이상, ffmpeg, Playwright Chromium이 필요합니다. 목소리에는 `OPENROUTER_API_KEY`, 받아쓰기 확인에는 `SONIOX_API_KEY`를 환경 변수로 넣고(파일·명령줄에 남기지 않습니다), 인물 장면에는 Higgsfield MCP가 필요합니다. `assets/demo-app.html`과 예시 촬영·장면 목록으로 키 없이 파이프라인을 시험해 볼 수 있습니다.

### Agent Engineering

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [graph-engineering](./skills/graph-engineering/) | 여러 컴포넌트에 걸친 변경의 의존성·제약·근거를 표준 지식 맵으로 정리하고 안정적인 프로젝트 지식만 갱신 | `npx skills add douinc/agent-skills@graph-engineering` |
| [loop-engineering](./skills/loop-engineering/) | 다단계 작업을 `plan → act → verify → decide` 반복으로 실행하고 완료·차단·사용자 결정 조건을 명확히 관리 | `npx skills add douinc/agent-skills@loop-engineering` |
| [token-audit](./skills/token-audit/) | Claude Code·Codex 프로젝트 설정(CLAUDE.md, AGENTS.md, MCP, 서브에이전트, 모델)을 근거 기반 체크리스트로 점검하고 사용자 승인 후 토큰 낭비를 수정 | `npx skills add douinc/agent-skills@token-audit` |

`graph-engineering`과 `loop-engineering`은 함께 설치하는 구성을 권장합니다. `loop-engineering`은 교차 컴포넌트 작업에서 `graph-engineering`을 함께 사용하지만, 두 스킬은 각각 독립적으로 설치하고 사용할 수도 있습니다.

두 스킬을 함께 설치하려면 다음 명령어를 사용합니다.

```bash
npx skills add douinc/agent-skills \
  --skill graph-engineering \
  --skill loop-engineering
```

### Figma / Icons

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [figma-icons-iconify](./skills/figma-icons-iconify/) | Fetch real SVG icons from Iconify API for Figma designs (supports Tabler, Lucide, Material Design, and 150+ icon sets) | `npx skills add douinc/agent-skills@figma-icons-iconify` |
| [figma-logos-svgl](./skills/figma-logos-svgl/) | Fetch real SVG brand/product logos from SVGL API for Figma designs (React, Vercel, Stripe, GitHub, and 500+ brands) | `npx skills add douinc/agent-skills@figma-logos-svgl` |

### Documentation

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [writing-project-readme](./skills/writing-project-readme/) | 명시적으로 호출했을 때만 동작하는 커맨드형 스킬. 비개발자(PM/디자인/운영)도 읽을 수 있는 종합 README를 처음부터 다시 작성 | `npx skills add douinc/agent-skills@writing-project-readme` |
| [public-sector-rfp-authoring](./skills/public-sector-rfp-authoring/) | 정부·지자체·공공기관 발주기관 관점의 입찰공고서, 제안요청서, 과업내용서, 시스템 구축 RFP 작성 | `npx skills add douinc/agent-skills@public-sector-rfp-authoring` |
| [release-showcase](./skills/release-showcase/) | 릴리스 태그 사이의 변경을 이전·이후 스크린샷, 클릭 흐름 녹화 영상, 비교·단계·탭·흐름도 컴포넌트로 보여 주는 파일 하나짜리 HTML 릴리스 문서. 초안·재료 묶음(`init`), 글·자료 기계 검사(`check`), 태그 시점 코드 녹화(`build --record`), 데스크톱·모바일 폭 검수(`verify`) | `npx skills add douinc/agent-skills@release-showcase` |
| [release-notes](./skills/release-notes/) | 정식 릴리스 태그 사이의 변경을 PR 본문까지 읽어 사용자가 겪는 변화 단위의 고정 양식 릴리스 노트로 쓰고 GitHub Release 본문에 올림. 재료·뼈대(`init`, 태그 전에는 `--at`), 병합 줄·빠진 PR·범위 밖 PR·복사된 노트 기계 검사(`check`), 본문 교체(`publish`), 쇼케이스 링크(`link`), 지난 릴리스 점검(`audit`), 테스트 채널 노트의 버전별 칸 검사(`check-test`). `release-showcase`와 같은 설정 파일을 쓰고 끝에서 쇼케이스로 넘김 | `npx skills add douinc/agent-skills@release-notes` |
| [test-request](./skills/test-request/) | 여러 사람이 나눠 하는 수동 테스트를 요청하는 파일 하나짜리 HTML 문서. 이름을 누르면 그 사람의 시트(준비물, 번호 붙은 단계, 꼭 할 것과 선택)만 남고, 단계마다 통과·실패·못 함을 골라 **전달**을 누르면 Discord에 붙일 결과 메시지가 나옴. 초안(`init`, 쇼케이스 `story.json`에서 옮기려면 `--from-story`), 빈 값·한 단계에 든 여러 확인·요청할 곳 없는 준비물 기계 검사(`check`), 문서 만들기(`build`) | `npx skills add douinc/agent-skills@test-request` |
| [recording-share-html](./skills/recording-share-html/) | 회의·미팅 녹음의 STT 전사를 핵심·결정·할 일·숫자·상대 반응과 원문 전사 탭(찾기·화자 거르기)이 있는 파일 하나짜리 HTML 회의록으로 정리. 정리 지시문(`prompt.md`)·스키마·표준 라이브러리 렌더러(`render.py`) 포함 | `npx skills add douinc/agent-skills@recording-share-html` |
| [html-deck](./skills/html-deck/) | 브라우저로 여는 파일 하나짜리 HTML 발표 덱. 1920x1080 무대, 유리판 카드, 색 면 간지, 단계별로 나타나는 내용, 발표자 노트(N), 전체 장 보기(G), 좁은 화면의 읽기 모드. 내용과 받는 곳에 맞춰 색(`theme`, 대표색 하나로 만들기), 표지 그림(`dotwave`·`converge`·`orbits`·그림 파일·직접 그린 SVG), 로고를 바꿈. 시작 덱(`init`), 글·자료·아이콘 기계 검사(`check`), 글꼴·그림·영상을 한 파일로(`build`), Chrome으로 넘침 재기(`audit`), 장별·모아 찍기(`shots`) | `npx skills add douinc/agent-skills@html-deck` |
| [dou-docs-theme](./skills/dou-docs-theme/) | 사람이 열어 읽을 HTML 문서(보고·제안·조사 결과·회고)를 같은 색·글자 크기·글꼴로 만드는 테마와 양식. 테마 CSS(`--dou-*` 변수)·부품 CSS·양식(회고, 빈 틀), 쓰인 글자만 글꼴을 넣고 코드에 문법 색을 입히는 `render.py`, 글자 크기를 재는 `check.py` 포함. 결과는 스크립트와 외부 요청이 없는 파일 하나 | `npx skills add douinc/agent-skills@dou-docs-theme` |
| [end](./skills/end/) | 작업 세션을 끝낼 때 에이전트가 읽는 세션 기록(마크다운, 개인 폴더 `~/.agents/session-records/`, 항상)과 사람이 읽는 회고 한 장(HTML, 남길 것이 있을 때만)을 남기고, 세션 기록을 점검하고 색인을 만들고 찾는 `record.py` 포함. 가져갈 것을 개인(메모리, CLAUDE.md)과 조직(가이드라인 PR, 스킬 수정, 문서, 이슈)으로 나눠 반영하거나 제안. 프로젝트·주간 회고에도 같은 양식 사용 | `npx skills add douinc/agent-skills@end` |

`end`에는 절차와 세션 기록 도구가 있고 회고 양식과 글꼴 도구는 `dou-docs-theme`의 것을 씁니다. 두 스킬을 함께 설치하세요. `dou-docs-theme`의 `render.py`는 fontTools와 Pygments를, `check.py`는 Chrome 계열 브라우저를 쓰고, 없으면 그 단계를 건너뛰고 알립니다. 본문 글꼴 Pretendard와 코드 글꼴 Monaspace Neon(둘 다 SIL OFL 1.1) 원본이 `assets/fonts/`에 라이선스 원문과 함께 들어 있습니다.

`html-deck`은 Python 표준 라이브러리만 쓰고, `audit`와 `shots`에는 Chrome 계열 브라우저가 필요합니다(없으면 그 단계를 건너뛰고 알립니다). 결과 파일에는 Tailwind CSS 3.4 Play CDN 빌드(MIT), Lucide 0.468(ISC), Pretendard Variable(SIL OFL 1.1)이 들어가고 외부 요청은 없습니다. 라이선스는 `assets/vendor/LICENSES.md`에 있습니다. 편집 가능한 .pptx가 필요하면 이 스킬이 아니라 파워포인트용 스킬을 씁니다.

`test-request`는 Python 표준 라이브러리만 씁니다. `dou-docs-theme`이 함께 설치돼 있으면 그 `render.py`로 글꼴을 넣고, 없으면 문서는 읽는 PC의 글꼴로 보입니다. 결과 양식과 메시지 만들기 때문에 결과 문서에 스크립트가 들어 있고, 외부 요청은 없습니다. 문서가 Discord로 보내지는 않고 테스터가 메시지를 복사해 붙입니다.

### Observability

| 스킬 | 설명 | 설치 |
| ---- | ---- | ---- |
| [langfuse-laravel-ai](./skills/langfuse-laravel-ai/) | `laravel/ai` SDK를 쓰는 Laravel 앱에 Langfuse 트레이싱 연결. `initred/laravel-langfuse` 자동계측 + trace 컨텍스트(session/user/메타데이터) 보강 | `npx skills add douinc/agent-skills@langfuse-laravel-ai` |

## 새 스킬 만들기 / Contributing

1. `template/SKILL.md`를 참고하여 새 스킬을 만듭니다
2. `skills/<skill-name>/SKILL.md` 경로에 파일을 생성합니다
3. PR을 올려주세요

### SKILL.md 기본 구조

```yaml
---
name: skill-name
description: 스킬 설명과 언제 사용하는지 작성합니다.
metadata:
  author: your-email@dou.so
  version: "1.0.0"
---

# 스킬 제목

스킬 지침을 여기에 작성합니다.
```

## 라이선스 / License

[MIT](./LICENSE)

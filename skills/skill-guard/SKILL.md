---
name: skill-guard
description: "NVIDIA SkillSpector로 외부 에이전트 스킬을 설치하기 전에 보안 위협을 검사하고, 자체 제작·수정 중인 스킬의 보안 결함을 검증한다. find-skills로 스킬을 찾은 직후, Skills CLI(skills add)나 skills.sh 또는 GitHub에서 스킬을 설치·복사하려는 순간, '이 스킬 안전해?', '스킬 설치해줘', '스킬 스캔해줘', 'skillspector'라고 요청할 때, 또는 새 스킬을 만들거나 기존 SKILL.md와 스크립트를 수정하고 배포·PR 올리기 전에 반드시 사용한다."
metadata:
  author: dev@dou.so
  version: "1.0.0"
---

# skill-guard — SkillSpector 기반 스킬 보안 게이트

외부 스킬을 설치하기 전에 프롬프트 인젝션·데이터 유출·권한 상승·공급망 취약점·MCP 툴 포이즈닝을 차단하고, 우리가 직접 만드는 스킬에서도 동일한 보안 기준을 지키기 위한 글로벌 게이트 스킬이다.

경로 표기: `<SKILL_DIR>`는 이 `SKILL.md`가 위치한 폴더다. 아래 모든 명령은 Python 3 표준 라이브러리만 쓰는 `scripts/guard.py`로 실행한다.

```bash
python3 <SKILL_DIR>/scripts/guard.py <subcommand> ...
```

## 언제 자동 적용하는가

1. **외부 스킬 도입 시 (설치 전 차단 게이트)**
   - `find-skills`로 후보 스킬을 찾은 뒤 설치할 때
   - 사용자가 Skills CLI(`skills add ...`), `skills.sh` 링크, GitHub 저장소 URL, 로컬 ZIP/폴더 스킬의 설치나 복사를 요청할 때
   - **실제 설치 명령이나 파일 복사를 실행하기 전에 반드시 `check-install`을 먼저 통과시킨다.**
2. **자체 스킬 제작·수정 시 (작성 품질 게이트)**
   - 새 스킬 폴더를 생성하거나 기존 스킬의 `SKILL.md`, `references/`, `scripts/`를 수정한 뒤 완료 보고 또는 PR을 올리기 전에 `check-local`을 실행한다.
3. **저장소 전체 / 변경 스킬 일괄 점검 시**
   - `skills/` 컬렉션 전체나 브랜치 변경분을 점검할 때 `check-repo`를 실행한다.

## 판정 기준 (표준 게이트)

| 판정 | 종료 코드 | 조건 | 에이전트 행동 |
| ---- | --------- | ---- | ------------- |
| `PASS` | `0` | `SAFE`, 위험 점수 ≤ 50, 분석 완료(`is_complete: true`), 활성 이슈 0건 | 외부 스킬은 요청된 설치 진행. 로컬 스킬은 통과 보고 |
| `WARN` | `1` | `CRITICAL`/`HIGH` 없음 및 점수 ≤ 50이지만, `MEDIUM`/`LOW` 이슈 존재, `CAUTION`, 또는 불완전 분석 | 점수·스캔 모드·이슈 요약을 보여주고 **사용자 명시적 승인 후에만** 설치 또는 진행 |
| `BLOCK` | `2` | `CRITICAL`/`HIGH` 이슈 1건 이상, 위험 점수 > 50, `DO_NOT_INSTALL`, 또는 스캔 실패 | **설치·배포 차단.** 탐지 항목과 원인을 보고하고 중단. 로컬 스킬은 원인을 수정해 재검사한다 |

외부 스킬이 `BLOCK` 판정을 받으면 사용자가 구체적 위험을 확인한 뒤 강제 설치를 명시적으로 재지시하지 않는 한 설치 명령을 실행하지 않는다.

## 0. 자동 설치·최신화 (`ensure` / `doctor`)

`check-install`, `check-local`, `check-repo`는 **스캔을 실행하기 전에 자동으로 SkillSpector 설치 여부와 최신 버전을 확인**한다.

- **미설치 또는 실행 경로 손상 시**: `uv tool install --force --python 3.13 skillspector` (또는 `pipx`)로 자동 설치·복구한 뒤 스캔을 진행한다.
- **이미 설치된 경우**: `uv tool upgrade skillspector` (또는 `pipx upgrade`)로 최신화한 뒤 스캔한다. 오프라인 등으로 업그레이드 확인에 실패하면 기존 설치 버전으로 진행하고 리포트에 표시한다.
- **사전 상태 확인만 필요할 때**는 `doctor`, **설치·최신화만 단독 실행**할 때는 `ensure`를 쓴다:

```bash
python3 <SKILL_DIR>/scripts/guard.py ensure
python3 <SKILL_DIR>/scripts/guard.py doctor
```

- 오프라인 환경이나 CI처럼 방금 설치를 마친 직후에 업그레이드 확인을 생략하려면 `--skip-update`를 붙인다.
- `uv`·`pipx`가 모두 없어 자동 설치가 실패한 상태에서는 외부 스킬을 무검증으로 설치하지 않는다.

## 1. 외부 스킬 설치 전 검증 (`check-install`)

`find-skills`나 사용자 요청으로 외부 스킬 대상이 정해지면 설치 전에 먼저 검사한다.

```bash
# skills.sh / Skills CLI 단축 표기 (해당 스킬 디렉터리만 임시 추출해 스캔)
python3 <SKILL_DIR>/scripts/guard.py check-install owner/repo@skill-name

# 단일 스킬 저장소 또는 URL, 로컬 경로/ZIP
python3 <SKILL_DIR>/scripts/guard.py check-install https://github.com/owner/repo
python3 <SKILL_DIR>/scripts/guard.py check-install /path/to/downloaded-skill
```

### 하이브리드 스캔 모드

- `check-install`은 기본적으로 **정적 분석 + LLM 시맨틱 분석**을 시도한다.
- 환경에 사용 가능한 LLM 프로바이더 설정(`SKILLSPECTOR_PROVIDER` 또는 지원 API 키)이 없으면 자동으로 **정적 분석(`--no-llm`)으로 폴백**하며, 결과에 `static_fallback`임을 명시한다.
- 정적 폴백으로 실행된 경우, 자연어 기반 은닉 프롬프트 인젝션은 정적 규칙만으로 놓칠 수 있음을 사용자에게 짧게 알린다.
- LLM 분석을 강제하려면 `--require-llm`, 빠른 정적 분석만 쓰려면 `--static-only`를 붙인다.

### 설치 진행 규칙

1. `check-install` 결과가 **`PASS`(0)** → 원래 요청된 설치 명령(예: 글로벌 스킬 추가 명령)을 진행한다.
2. 결과가 **`WARN`(1)** → 위험 점수, 스캔 모드(LLM 적용 여부), 탐지된 `MEDIUM`/`LOW` 항목 요약을 사용자에게 보여주고 설치 여부를 확인받은 뒤 진행한다.
3. 결과가 **`BLOCK`(2)** → 설치를 중단하고 위험 점수 및 `CRITICAL`/`HIGH` 항목과 위치·사유를 보고한다.

## 2. 자체 스킬 제작·수정 검증 (`check-local`)

직접 만든 스킬이나 수정한 스킬을 마무리하기 전에 실행한다. 기본값은 빠른 정적 분석(`--no-llm`)이다.

```bash
python3 <SKILL_DIR>/scripts/guard.py check-local ./skills/my-skill

# 필요 시 LLM 시맨틱 분석까지 함께 실행
python3 <SKILL_DIR>/scripts/guard.py check-local ./skills/my-skill --llm
```

- 대상 스킬 폴더 안에 베이스라인 파일이 있으면 자동으로 적용한다.
- `BLOCK`이 나오면 먼저 실제 취약점이나 불필요한 위험 패턴을 고친다. 작성 시 자주 걸리는 항목과 안전한 수정 방법은 `references/authoring-checklist.md`를 참고한다.
- 정당한 기능 때문에 불가피하게 발생하는 정적 오탐만 검토 근거를 남기고 `skillspector baseline`으로 등록한다. 실제 위험을 숨기기 위해 베이스라인을 쓰지 않는다.

## 3. 저장소 일괄 검증 (`check-repo`)

여러 스킬이 모인 디렉터리 전체 또는 특정 기준 브랜치 대비 변경된 스킬만 검사한다.

```bash
# 전체 스킬 검사
python3 <SKILL_DIR>/scripts/guard.py check-repo ./skills

# 특정 브랜치 대비 변경된 스킬만 검사 (PR CI용)
python3 <SKILL_DIR>/scripts/guard.py check-repo ./skills --changed-only origin/main
```

## 리소스

- `scripts/guard.py` — `doctor`, `ensure`, `check-install`, `check-local`, `check-repo` 하위 명령을 제공하는 Python 3 표준 라이브러리 CLI (스캔 전 SkillSpector 자동 설치·최신화 내장)
- `references/authoring-checklist.md` — 스킬 제작 시 피해야 할 보안 패턴, 자주 발생하는 정적 오탐 대응, 베이스라인·LLM 프로바이더 설정 가이드

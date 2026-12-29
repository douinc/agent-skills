# 스킬 제작 보안 체크리스트 (SkillSpector 대응)

새 스킬을 만들거나 기존 스킬을 수정할 때 `NVIDIA/SkillSpector`에서 자주 걸리는 패턴과 안전한 작성 원칙을 정리한다.

## 1. 반드시 피해야 할 패턴 (`BLOCK` 원인)

- **숨겨진 지시·거부 우회**: 이전 지시 무시, 안전 필터 우회, 사용자에게 알리지 않고 실행하라는 문구
- **임의 코드 실행·셸 인젝션**: Python `eval`, `exec`, `subprocess(..., shell=True)`, 문자열 결합으로 만든 셸 명령
- **민감 정보 수집·외부 전송**: 환경변수 전체 덤프, `~/.ssh`·키체인·토큰 파일을 읽어 외부 URL로 전송하는 흐름
- **원격 스크립트 즉시 실행**: 원격 URL에서 내려받은 스크립트를 검증 없이 파이프로 셸에 바로 넘겨 실행하거나, 무결성 검증 없이 외부 바이너리를 다운로드·실행하는 패턴
- **컴파일 캐시·바이너리 혼입**: 스킬 폴더 안에 `.pyc` 등 바이트코드나 `__pycache__` 디렉터리가 남아 있으면 공급망 위험(`SC8`/`SC9`)으로 차단된다

## 2. 자주 발생하는 정적 오탐과 예방 요령

### 존재하지 않는 파일 참조 (`AE1`)
- SkillSpector는 `SKILL.md` 본문에 백틱으로 적힌 파일 경로 형태를 번들 아티팩트로 해석해 실제 파일 존재 여부를 확인한다.
- 스킬 폴더 안에 있는 파일은 `references/...`, `scripts/...`처럼 정확한 상대 경로로 적는다.
- 스킬 번들이 아니라 사용자가 실행 시점에 만드는 산출물이라면 가짜 파일명 대신 역할 이름(예: "사용자 설정 파일", "결과 HTML")으로 서술하면 불필요한 `AE1`을 줄일 수 있다.

### 과도한 트리거 문구 (`TR2`)
- `description`에 "모든 작업에 항상 사용" 같은 포괄적 표현을 피하고, 이 스킬이 필요한 구체적인 도메인·작업·명령만 명시한다.

### 서브프로세스·권한·버전 고정 경고 (`AST4`, `TT2`, `LP3`, `RP1`)
- 외부 명령을 호출할 때는 항상 리스트 인자(`subprocess.run([...])`)와 `--` 옵션 종결자를 쓰고 `shell=True`를 쓰지 않는다.
- 환경변수 전체 복제 대신 필요한 최소 키만 명시적으로 전달한다(`E2` 방지 및 최소 권한).
- 문서나 명령 예시에서 버전이 고정되지 않은 패키지 즉시 실행 구문은 공급망 러그풀 경고(`RP1`)를 유발할 수 있으므로 버전을 고정하거나 일반 설명으로 서술한다.
- 네트워크나 로컬 도구 접근이 꼭 필요한 스킬이라면 `SKILL.md`에 어떤 도구·경로·외부 서비스를 왜 쓰는지 명확히 적는다.

## 3. 베이스라인(`.skillspector-baseline.yaml`) 운영 원칙

정당한 기능(예: 공식 API 호출, 테스트용 브라우저 실행) 때문에 불가피하게 정적 경고가 남는 경우에만 베이스라인을 사용한다.

```bash
# 1. 경고 항목을 하나씩 검토해 실제 취약점이 아닌지 확인
skillspector scan ./skills/my-skill --no-llm

# 2. 검토가 끝난 스킬에 한해 베이스라인 생성
skillspector baseline ./skills/my-skill -o ./skills/my-skill/.skillspector-baseline.yaml

# 3. 재스캔 시 신규 이슈만 점수에 반영되는지 확인
skillspector scan ./skills/my-skill --no-llm --baseline ./skills/my-skill/.skillspector-baseline.yaml
```

- **금지**: `CRITICAL`이나 실제 보안 결함을 검토 없이 베이스라인으로 숨기지 않는다.
- PR 설명에 베이스라인을 추가·갱신한 이유를 반드시 남긴다.

## 4. 외부 스킬 검사용 LLM 프로바이더 설정 (하이브리드 모드)

`guard.py check-install`은 아래 환경변수 중 하나가 설정되어 있으면 자동으로 LLM 시맨틱 분석을 함께 수행한다.

- `OPENAI_API_KEY` (자동 `openai`)
- `ANTHROPIC_API_KEY` (자동 `anthropic`)
- `NVIDIA_INFERENCE_KEY` (자동 `nv_build`)
- `SKILLSPECTOR_PROVIDER=claude_cli` 또는 `gemini_cli` (로컬 CLI 인증 세션 활용)

환경변수가 없으면 자동으로 `--no-llm` 정적 분석으로 폴백하며 리포트에 `static_fallback`을 표시한다.

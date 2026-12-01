# ADR 0062 — 미니PC 로컬 LLM(장 뒤 텍스트 처리 보조 경로)

- **Status:** proposed (검토·설치 계획). 모델은 정하지 않았다. 설치는 아래 "설치 조건"이 모두 갖춰진 뒤에 한다.
- **Date:** 2026-12-02
- **Related:** [ADR 0059](0059-market-hours-collectors-on-mini-pc.md)(장중 수집기는 미니PC), [ADR 0045](0045-agent-on-linux.md)(Linux 실행), [ADR 0052](0052-daily-candidate-screening.md)·[ADR 0054](0054-selection-to-agent-scenario.md)(NIR: 스크립트 + `openai/gpt-6-luna`, 대체 `anthropic/claude-haiku-5.5`), [런북 8절](../runbooks/agent-mini-pc.md), 대시보드 `stock-intelligence-447`(이 ADR), `stock-intelligence-263`(증설)

## Context

### 목적

미니PC의 본업은 장중 기록(`watch-condition`·`watch-halts`)과 모의 실행기다. 로컬 LLM은 **장 뒤** 텍스트 처리의 보조 경로로만 검토한다. 목적은 클라우드 비용 절감과 오프라인 대체다. 지금 이 일은 클라우드 모델이 맡고 있고, 로컬 경로가 생겨도 품질이 같다고 확인되기 전에는 바꾸지 않는다(local-ai-gateway `docs/MODEL_ASSIGNMENT.md`의 우선순위: 1순위 성공, 2순위 비용).

작업 후보(모델 배정 상담 `[요청 #siw-infra-1]`, 2026-12-01):

1. 뉴스 2단계 분류(규칙으로 못 정한 기사만). 지금은 NIR(스크립트 + gpt-6-luna, 대체 haiku-5.5).
2. 희석 공시(S-1·424B·8-K)의 발행 조건 JSON 추출.
3. 영문 공시 한국어 요약.

데이터 등급은 public(뉴스·SEC 공시), 장 뒤 하루 수십 건, 지연은 분 단위, 동시 요청 1이다. **주문 판단·실행 경로에는 LLM을 넣지 않는다.**

### 미니PC 실측 (2026-12-02 00:00 KST, 뉴욕 장중이라 읽기 전용 조회만)

| 항목 | 값 |
|---|---|
| 기기 | GMKtec K12, BIOS 2.07, Ryzen 7 H 255(16스레드), Radeon 780M(Phoenix3, `1002:1900`, gfx1103) |
| OS | Ubuntu 24.04.5, 커널 7.0.0-43, systemd 255 |
| RAM | 설치 16GB 중 **OS가 보는 것은 9.5GiB**. `mem_info_vram_total`=6.00GiB — BIOS가 내장 GPU에 6GB를 고정 배정했다. GTT(내장 GPU가 빌려 쓰는 시스템 메모리) 4.74GiB |
| 사용 중 | 사용 5.8GiB, 사용 가능 3.7GiB, 스왑 4GiB 파일(거의 안 씀, swappiness 60) |
| SIW 서비스 메모리 | `watch-condition` 85MiB, `watch-halts` 83MiB, 모의 실행기 68MiB(각 `MemoryPeak`도 비슷). 합 250MiB 안팎 |
| 그 밖의 큰 것 | gnome-shell 8개 합 약 2.9GiB. 원격 로그인 시도에서 남은 gdm 로그인 화면 세션(`c2`~`c8`) 6개가 각자 gnome-shell을 띄우고 있다(런북 2a절 "해가 없고 재부팅 때 사라진다" — 메모리는 쓴다) |
| 디스크 | `/` 468G 중 428G 여유. `/data`(2TB) 아직 없음 |
| GPU 장치 | `/dev/dri/renderD128`(root:render), `/dev/kfd`(root:render). 사용자 `kwlee`는 `render`·`video` 그룹이 아니다 |
| 설치된 것 | `mesa-vulkan-drivers` 25.2.8, `libdrm-amdgpu1`. Ollama·`vulkaninfo`·ROCm 없음 |
| CPU 조절 | governor `powersave` |
| 권한 | `sudo`는 비밀번호가 필요하다 → 설치는 사용자가 한다 |

### 후보 문서와 대조 (`~/Downloads/GMKtec_K12_Local_LLM.md`, 2026-12-01, 사용자 제공)

| 문서의 주장 | 확인 결과 |
|---|---|
| 32GB 안에 모델·문맥·Linux·다른 프로세스가 같이 들어가야 한다 | 맞다. 다만 **BIOS 고정 배정을 빼야 한다.** 지금처럼 6GB를 두면 32GB에서 OS 몫은 약 26GiB다. 문서는 이 점을 다루지 않는다 |
| gemma4:26b 약 16~19GB | Ollama 라이브러리 기본판(Q4_K_M) 약 18GB(2차 확인, 아래 출처). 문맥 캐시·버퍼는 별도 |
| gpt-oss-20b가 메모리 부담이 작다 | Ollama 라이브러리 약 14GB. 21B 중 활성 3.6B(2차 출처) |
| Qwen3.6-35B-A3B UD-Q4_K_XL 약 20.82GiB | 확인하지 않았다(블로그 출처). 코딩용이라 이 작업에서 뺀다 |
| 문맥 8,192, 동시 1 | 작업 조건(동시 1, 장 뒤 순차)과 맞다. Ollama 기본 문맥은 4,096이라 명시해야 한다. 희석 공시는 수만 토큰이라 8,192로는 잘라 넣어야 한다(스크립트가 해당 절만 뽑는 것이 먼저) |
| 성능 실측 없음 | 맞다. 문서 스스로 밝힌다. 속도·품질은 모두 미검증 |

### GPU 가속 (780M)

- **Vulkan:** Ollama 문서는 Vulkan 백엔드가 설치되면 기본으로 켜진다고 쓴다(끄기는 `OLLAMA_VULKAN=0`). Linux는 Mesa Vulkan 드라이버가 필요하고, 미니PC에는 이미 있다. 서비스 사용자를 `render` 그룹에 넣어야 할 수 있다. 780M에서 실제로 잡히는지는 **설치 뒤 `ollama ps`의 PROCESSOR 칸으로만 확인한다**(미검증).
- **ROCm:** Ollama 문서의 지원 표에 gfx1103(780M)은 없다(APU는 gfx1150·1151만). `HSA_OVERRIDE_GFX_VERSION`으로 속이는 방법은 쓰지 않는다 — ROCm v7 드라이버 설치가 커널·Mesa와 얽히고, 장중 수집기 기기에 위험이 크다.
- **내장 GPU의 이득은 제한적이다.** 780M은 CPU와 같은 DDR5 대역폭을 쓰므로 토큰 생성 속도는 메모리 대역폭에 묶인다. 이득은 주로 입력 처리(prompt eval)에서 기대한다. CPU만(`OLLAMA_VULKAN=0`)과 Vulkan을 같은 입력으로 재서 고른다.
- **메모리 상한과의 관계(미검증 위험):** GPU가 빌려 쓰는 GTT 메모리는 커널 드라이버가 잡으므로 systemd `MemoryMax`(cgroup)에 계산되지 않을 수 있다. 그러면 상한이 있어도 Vulkan 경로가 시스템 메모리를 더 쓸 수 있다. 측정 때 `MemoryPeak`와 `mem_info_gtt_used`를 같이 본다.

### 모델 배정 상담

- `[요청 #siw-infra-1]`을 2026-12-01에 local-ai-gateway `docs/inbox/2026-12-01-2344-siw-infra-minipc-local-llm.md`로 남겼다(담당 세션이 그때 목록에 없음). 2026-12-02에 담당 세션("Local AI Gateway 개발·유지보수")이 목록에 나타나, 회신을 이 일을 맡은 "미니PC 로컬 LLM 검토·설치" 세션으로 받도록 알리고 위 실측을 보탰다(새 요청 아님).
- 인프라 세션의 초안(가설, 평가 없음): 주 gpt-oss-20b(①②는 영문 입력), 비교 후보 Gemma 4 26B-A4B(③ 한국어 요약), Qwen 제외.
- **회신: 대기.** 회신이 오면 이 절에 경로·모델·대체·근거·다시 볼 조건을 적는다.

## Decision (제안 — 확정 전)

### 1. 설치 조건 (모두 갖춰야 설치)

1. 모델 배정 회신을 받아 이 ADR에 적고, 사용자가 확정한다.
2. RAM 32GB 증설이 끝나고 `free -h`로 확인한다(대시보드 263). 16GB(OS 9.5GiB)에서는 어느 후보도 수집기와 같이 올릴 수 없다.
3. 2TB SSD가 `/data`로 붙는다. 모델은 `/data/ollama/models`에 둔다(OS 디스크에 받지 않는다).
4. BIOS의 내장 GPU 고정 배정(UMA Frame Buffer)을 정한다 — 아래 2.

런타임만 먼저 깔지는 사용자가 정한다(런타임은 수백 MB이고 모델 없이 꺼 둘 수 있지만, 설치에 sudo가 필요하고 고칠 대상이 늘어난다).

### 2. BIOS 고정 배정

증설 때 BIOS에서 UMA Frame Buffer 값을 확인한다. CPU 추론이면 6GB는 낭비다. Vulkan 추론은 고정 배정과 GTT 둘 다 쓸 수 있다. 제안: 증설 직후에는 그대로 두고(바꾸는 것을 한 번에 하나만), 측정 단계에서 CPU와 Vulkan을 비교한 뒤 CPU가 이기면 최소값으로 낮춘다. 바꾸면 런북 5절의 재부팅 → 로그인 확인을 다시 한다.

### 3. 런타임: Ollama, 시스템 서비스

- 공식 수동 설치(`/usr`에 압축 풀기, `ollama` 시스템 사용자, `/etc/systemd/system/ollama.service`). 설치 스크립트(`curl … | sh`)는 쓰지 않는다 — 무엇을 바꾸는지 런북에 남긴다.
- **시스템 서비스로 둔다.** 모델 서비스는 키링이 필요 없다. 로그인 전에도 돌 수 있지만 아래 시간 창이 막는다. 사용자 서비스로 두면 `kwlee`가 `render` 그룹에 들어가야 하고 linger 정책(ADR 0045)과 얽힌다.
- **localhost만**: `OLLAMA_HOST=127.0.0.1:11434`. 방화벽을 열지 않는다. Mac에서 쓸 때는 SSH 터널(`ssh -L 11434:127.0.0.1:11434`).
- `OLLAMA_NO_CLOUD=1`, `OLLAMA_MAX_LOADED_MODELS=1`, `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_CONTEXT_LENGTH=8192`, `OLLAMA_KEEP_ALIVE=10m`.

### 4. 수집기를 지키는 상한

systemd drop-in으로:

- 메모리: `MemoryHigh`·`MemoryMax`는 "OS가 보는 RAM − 8GiB"를 넘지 않게(예: OS 26GiB → `MemoryMax=18G`), `MemorySwapMax=0`(스왑으로 밀려 전체가 느려지지 않게), `OOMScoreAdjust=900`(메모리가 모자라면 Ollama가 먼저 죽는다).
- CPU: `CPUQuota=1000%`(16스레드 중 10), `CPUWeight=20`, `Nice=15`.
- 디스크: `IOWeight=20`, `IOSchedulingClass=idle`.

### 5. 시간 창 — 장중 금지

- `ollama.service`는 enable하지 않는다. 타이머가 켜고 끈다.
  - 켜기: 매일 20:15 뉴욕(`OnCalendar=*-*-* 20:15 America/New_York`, systemd 255에서 확인).
  - 끄기: 매일 03:30 뉴욕(04:00 수집 시작 30분 전).
- `ExecCondition`의 확인 스크립트가 뉴욕 03:30~20:15(월~금)이면 시작을 건너뛴다(실패로 치지 않으므로 `Restart=`가 되풀이하지 않는다). 손으로 `systemctl start` 해도 장중에는 뜨지 않는다. 주말은 허용한다(미국 공휴일은 따지지 않는다 — 보수적으로 평일과 같이 막는다).
- 장 뒤 처리를 부르는 쪽(배치 스크립트)도 같은 시간 창을 지킨다. 처리 중 03:30이 되면 서비스가 멈추고 남은 건은 다음 창으로 넘긴다.

### 6. 측정 (설치 뒤, 장 밖)

공개 예시(뉴스 기사, SEC 공시 S-1·424B·8-K 일부)로 모델마다, CPU만과 Vulkan 각각:

- 입력 처리 속도(tokens/s), 출력 속도(tokens/s), 첫 응답까지 시간 — Ollama API 응답의 `prompt_eval_count/duration`, `eval_count/duration`.
- 메모리 피크: `systemctl show ollama -p MemoryPeak`, `mem_info_gtt_used`·`mem_info_vram_used`, `free`.
- 같은 시각 SIW 서비스: `NRestarts`, 로그의 오류·재시작, 모의 실행기 heartbeat. 시험은 장 밖이라 수집기는 `waiting`이지만, 다음 장 세션 기록에 빈틈이 없는지도 본다.
- 품질은 이 ADR에서 판정하지 않는다. Local AI Gateway의 평가(기존 news-analysis·희석 평가 세트)로 본다.

### 7. 되돌리기

타이머·서비스 정지와 해제 → drop-in·타이머·확인 스크립트 삭제 → `/usr/bin/ollama`·`/usr/lib/ollama` 삭제 → `ollama` 사용자·그룹 삭제 → 모델 폴더 삭제(`/data/ollama`). SIW 서비스와 파일은 건드리지 않는다. 명령은 런북 8절.

## Alternatives

- **설치하지 않음(클라우드 유지):** 지금 비용 상한(NIR 월 $15)이 작아 절감 폭이 작다. 상담 회신이 이쪽이면 이 ADR은 rejected로 닫는다.
- **llama.cpp 직접 빌드:** Vulkan 설정을 더 세밀히 고를 수 있지만 빌드·갱신 부담이 크다. Ollama가 780M을 못 잡을 때 다시 본다.
- **ROCm:** gfx1103 공식 지원이 없고 드라이버 설치 위험이 커서 뺀다.
- **Mac에서 로컬 LLM:** Mac은 밤에 꺼진다(ADR 0059). 장 뒤 처리 시간과 맞지 않는다.
- **장중에도 상한을 두고 허용:** GTT 메모리가 cgroup 상한 밖일 수 있고, 수집기 기록이 최우선이라 뺀다.

## Consequences

- 미니PC에 sudo로 설치하는 시스템 서비스가 하나 늘어난다. 설치·갱신은 사용자가 한다.
- 장 뒤 처리는 뉴욕 20:15~03:30(KST 약 10:15~17:30, 서머타임 때 한 시간 빠름)으로 묶인다.
- 로컬 결과를 쓰는 작업은 모델·프롬프트 판·런타임 판·CPU/GPU 여부를 결과와 같이 남긴다.

## 다시 볼 조건

- 모델 배정 회신을 받았을 때(이 ADR을 accepted 또는 rejected로).
- 측정에서 수집기·실행기에 재시작·빈틈이 한 번이라도 생기면 → 상한을 낮추거나 중단.
- Vulkan에서 `MemoryPeak`와 실제 사용(free 기준)이 크게 다르면 → GTT가 상한 밖이라는 뜻이므로 CPU만으로 바꾸거나 모델을 줄인다.
- 하루 처리량이 시간 창(약 7시간) 안에 끝나지 않으면.

## 출처

- Ollama 문서: [Linux 설치](https://docs.ollama.com/linux), [GPU](https://docs.ollama.com/gpu), [FAQ](https://docs.ollama.com/faq) (2026-12-02 읽음, 판 표시 없음)
- 모델 크기: [ollama.com/library/gpt-oss:20b](https://ollama.com/library/gpt-oss:20b), [ollama.com/library/gemma4:26b](https://ollama.com/library/gemma4:26b) (검색 결과 요약으로 확인, 페이지 직접 대조는 설치 때)

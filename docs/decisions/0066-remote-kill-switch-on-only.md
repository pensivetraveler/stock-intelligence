# ADR 0066 — 원격 킬 스위치는 켜기만: 제한된 SSH 키의 강제 명령

- **Status:** accepted(2026-12-08)
- **Date:** 2026-12-08
- **Related:** [ADR 0037](0037-paper-order-execution.md)(모의 킬 스위치), [ADR 0044](0044-paper-protective-orders.md)(킬 스위치 중 보호 청산), [ADR 0047](0047-live-orders-per-order-confirmation.md)(실계좌), [ADR 0059](0059-market-hours-collectors-on-mini-pc.md)(미니PC 장중 상주), [ADR 0060](0060-live-unattended-execution-stage3.md)(실계좌 무인), 요청 #mac-rdp-2

## Context

- **사용자 결정(2026-12-07):** "미니PC AI 허용 = 킬 스위치 켜기만".
- **mac-rdp 설계 공격(D12, high):** RDP 화면에서 OCR로 버튼을 확인하고 좌표를 누르는 방식에는 문제가 있다. 확인과 클릭 사이에 화면이 바뀌면 같은 자리가 주문 승인이나 킬 스위치 끄기가 될 수 있다. 화면 문구도 원격이 꾸밀 수 있다. 그래서 mac-rdp는 미니PC로 가는 AI 입력을 0(보기만)으로 정했다.
- 그러면 밖에서 킬 스위치를 켤 길이 필요하다. 그 길로는 다른 일을 할 수 없어야 한다.

## Decision

- **사용자 결정(2026-12-08):** "켜기 전용 만듦".
- **경로:** 미니PC에 이 용도 전용 SSH 키 하나를 둔다. `authorized_keys`에 강제 명령과 `restrict`를 건다. 클라이언트는 다른 명령, 셸, pty, 포트 포워딩, 에이전트 전달을 쓸 수 없다.

  ```
  command="/path/to/repo/scripts/siw-kill-on /path/to/SIW_DATA_DIR",restrict ssh-ed25519 AAAA… siw-kill-on
  ```

  데이터 폴더는 호스트 주인이 `authorized_keys`에 적는다. 클라이언트가 고르지 않는다.

- **명령:** `scripts/siw-kill-on`이 `python -m services.control.remote_halt`를 실행한다.
  - `SSH_ORIGINAL_COMMAND`가 정확히 `paper` 또는 `live` 한 단어일 때만 그 실행기의 킬 스위치를 켠다(`ssh -i <키> <미니PC> paper`).
  - **끄기는 없다.** `off`·`release`·대문자·여러 단어·옵션은 모두 거부한다. 보낸 글자는 되돌려 보여 주지 않는다.
  - 켜기는 저장소의 `halt`를 그대로 쓴다. 새 주문이 멈추고 실행기 무장이 풀린다. 걸린 주문은 두고, 모의 보호 청산은 계속된다(ADR 0037·0044).
  - 켠 시각과 출처는 `control_events`에 남는다(`source = "ssh-forced from <접속 IP>"`).
  - 증권사로는 아무것도 보내지 않는다.
- **결과(JSON 한 줄 + 종료 코드):**

  | `result`     | 종료 | 뜻                                                        |
  | ------------ | ---- | --------------------------------------------------------- |
  | `engaged`    | 0    | 꺼져 있던 스위치를 켰다                                   |
  | `already_on` | 0    | 이미 켜져 있어 바꾸지 않았다                              |
  | `refused`    | 2    | 단어가 `paper`·`live`가 아니다                            |
  | `failed`     | 1    | 그 데이터 폴더에 원장이 없다(새로 만들지 않음), 쓰기 실패 |

  모든 결과에 `account`(`paper`·`live`·null)와 `at_utc`가 붙는다.

- **키 관리:** 키는 앱이 갖고 정해진 인자만 보낸다. AI는 키를 보지 않는다. 미니PC 쪽 키 등록과 `authorized_keys` 설정은 SIW 운영 인프라가 맡는다.
- **끄기:** 지금처럼 SIW Agent 앱이나 미니PC에서 사람이 직접 한다.

## Alternatives

- **보기만, 원격 킬 스위치 없음:** 가장 단순하다. 하지만 밖에서 급히 멈출 길이 없다.
- **RDP 화면 클릭:** D12 위험(확인과 클릭 사이 화면 변화, 꾸민 문구) 때문에 쓰지 않는다.
- **API를 외부에 열기:** 로컬 API(127.0.0.1)를 밖에 노출하면 공격 면이 넓어진다.

## Trade-offs

- 키가 새면 남이 매매를 멈출 수 있다. 하지만 주문을 내거나 킬 스위치를 끌 수는 없다. 멈추는 쪽은 안전한 방향이라고 본다.
- 강제 명령은 SSH 서버 설정에 기댄다. `restrict`를 빼먹으면 포워딩 같은 다른 기능이 열릴 수 있다. 그래서 설정은 운영 인프라 런북에 적고 점검한다.

## Revisit when

- mac-rdp 말고 다른 클라이언트가 이 키를 쓰려 할 때.
- 실계좌 무인(ADR 0060)을 열 때: heartbeat 킬과 함께 다시 본다.
- 끄기를 원격으로 하자는 요구가 나올 때: 이 ADR은 끄기를 열지 않는다.

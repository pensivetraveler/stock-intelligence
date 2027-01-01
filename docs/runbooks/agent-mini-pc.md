# 런북 — SIW Agent 미니PC 설치 (Ubuntu 24.04)

- **기준 결정:** [ADR 0045](../decisions/0045-agent-on-linux.md)(Linux 실행, systemd 사용자 서비스)
- **작성:** 2026-11-20
- **기기:** GMKtec K12. 지금 512GB SSD와 16GB RAM이고, 2026-12에 2TB SSD와 16GB RAM을 더할 예정이다.
- **네트워크:** iMac과 같은 사설 LAN

이 문서는 순서와 확인 항목이다. 실제 기기에서 확인한 결과는 마지막 절의 표와 `docs/PROJECT_STATE.md`에 적는다.

## 0. 안전 원칙

- 미니PC 쪽 자동 로그인(GDM)과 `loginctl enable-linger`를 쓰지 않는다. 실행기는 로그인해야 열리는 키링에서 키를 읽는다. 재부팅 뒤 로그인할 때까지 실행기는 멈추고 주문도 나가지 않는다(ADR 0045).
- 로그인은 기기 앞이나 원격 로그인(2a절)으로 한다. 2026-12-07부터는 **Mac RDP 앱 Harbor(옛 이름 mac-rdp, `~/Programming/Projects-AI/harbor`)이 Mac 키체인의 자격 증명으로 로그인할 수 있다.** AI 세션이 요청한 로그인도 포함한다(ADR 0045 2026-12-07 개정). 그러면 재부팅 뒤 사람 없이 실행기가 다시 돈다. 코딩 Agent·AI 세션은 비밀번호를 보지 않고, 앱이 키체인에서 직접 채운다. 앱은 로그인할 때마다 기록하고 알린다.
- 키·계좌번호는 앱의 키 화면에만 넣는다. 셸 기록, 파일, 이 문서에 남기지 않는다.
- 로컬 API는 `127.0.0.1:8765`에만 연다. 방화벽을 바꿔 LAN에 열지 않는다.
- 코딩 Agent(SSH 접속 세션 포함)는 실계좌 주문을 내거나 실계좌 엔드포인트를 시험하지 않는다(AGENTS.md).

## 1. OS 설치 (사용자)

1. iMac에서 Ubuntu 24.04 LTS **데스크톱** amd64 ISO를 ubuntu.com에서 받아 USB 설치 디스크를 만든다. Server판이나 다른 배포판은 화면(WebKitGTK)과 키링 경로를 다시 시험해야 하므로 쓰지 않는다.
2. K12 BIOS에서 확인한다.
   - USB 부팅 순서
   - 정전 뒤 자동 켜짐(Restore on AC Power Loss → Power On). 켜져도 로그인 전까지 실행기는 멈춰 있다.
3. 설치 프로그램에서 고른다.
   - 디스크: 지금 있는 512GB에 설치한다. 출고 때 깔린 Windows는 지워진다.
   - 디스크 암호화(LUKS): 선택이다. 켜면 부팅할 때마다 기기 앞에서 암호를 넣어야 한다. 로그인도 기기 앞에서 해야 하므로 추가 부담은 작다.
   - 계정: 로그인 비밀번호를 정하고, **자동 로그인은 끈다.** 키링이 이 비밀번호로 열린다.
4. 설치 뒤 업데이트한다.

   ```bash
   sudo apt update && sudo apt full-upgrade -y
   ```

5. 자동 절전을 끈다. 장중에 잠들면 실행기도 멈춘다. 화면 잠금은 켜 둬도 된다.

   ```bash
   gsettings set org.gnome.settings-daemon.plugins.power sleep-inactive-ac-type 'nothing'
   ```

6. 시간 동기화를 확인한다. `System clock synchronized: yes`와 `NTP service: active`가 나와야 한다.

   ```bash
   timedatectl
   ```

## 2. 네트워크와 SSH (사용자)

1. 유선 LAN에 연결하고, 공유기에서 이 기기의 MAC 주소로 **DHCP 고정 IP를 예약**한다.
2. SSH 서버를 설치한다.

   ```bash
   sudo apt install -y openssh-server
   ```

3. iMac에서 공개키를 복사한 뒤 접속을 확인한다. 주소와 계정은 실제 값으로 바꾼다.

   ```bash
   ssh-copy-id <계정>@<미니PC IP>
   ```

4. 키 접속이 되면 비밀번호 로그인을 끈다.

   ```bash
   echo 'PasswordAuthentication no' | sudo tee /etc/ssh/sshd_config.d/10-no-password.conf && sudo systemctl restart ssh
   ```

5. 방화벽으로 LAN의 SSH만 허용한다. 대역은 실제 LAN 대역으로 바꾼다.

   ```bash
   sudo ufw allow from 192.168.0.0/24 to any port 22 proto tcp && sudo ufw enable
   ```

여기까지 되면 이후 단계는 iMac의 세션이 SSH로 같이 진행할 수 있다. 앱 화면 확인과 키 등록은 기기 앞이나 원격 화면(2a절)에서 한다.

## 2a. 원격 화면 (사용자)

GNOME 원격 데스크톱(RDP)의 두 기능을 포트를 나눠 함께 쓴다. **xrdp는 설치하지 않는다.** 3389를 두고 충돌한다(2026-11-20 실제로 겪음).

| 기능                         | 붙는 화면                      | 포트 | 쓰는 때                                                   |
| ---------------------------- | ------------------------------ | ---- | --------------------------------------------------------- |
| 원격 로그인(시스템 서비스)   | GDM 로그인 화면 → 원격 세션    | 3389 | 재부팅 뒤 기기 앞에 가지 않고 로그인할 때, 평소 원격 작업 |
| 데스크톱 공유(사용자 서비스) | 기기 앞에서 이미 로그인한 세션 | 3390 | 기기 앞에서 로그인했을 때 그 화면을 볼 때                 |

1. 방화벽에 3389·3390을 LAN에만 연다.

   ```bash
   sudo ufw allow from 192.168.0.0/24 to any port 3389 proto tcp && sudo ufw allow from 192.168.0.0/24 to any port 3390 proto tcp
   ```

2. 데스크톱 공유를 3390으로 옮긴다: `grdctl rdp set-port 3390 && systemctl --user restart gnome-remote-desktop.service`
3. 기기 앞(또는 3390)에서 **설정 → 시스템 → 원격 데스크톱 → 원격 로그인** 탭을 잠금 해제하고 켠다. 접속용 사용자 이름·비밀번호는 여기서 정한다. 명령줄(`grdctl --system rdp set-credentials`)은 비밀번호가 셸 기록에 남으므로 쓰지 않는다.
4. iMac에서 접속한다. **Mac용 Windows App은 원격 로그인에 쓸 수 없다.** 서버가 연결을 넘겨준 두 번째 연결의 인증에서 실패해 검은 화면이 된다(미니PC 로그 `NTLM ... MIC verification failed`, 계정을 "필요할 때 묻기"로 바꿔도 같음, 2026-11-22). FreeRDP를 쓴다. Intel Mac에서는 Homebrew가 완성본을 주지 않아 MacPorts로 설치했다(의존 패키지는 완성본, FreeRDP 본체만 소스 빌드).

   ```bash
   sudo /opt/local/bin/port -N install FreeRDP
   ```

   ```bash
   /opt/local/bin/sdl3-freerdp /v:<미니PC IP> /u:<원격 로그인 사용자> /cert:tofu /dynamic-resolution /size:1600x1000
   ```

   비밀번호는 FreeRDP 창이 묻는다. Domain은 비운다. 연결이 넘겨질 때마다 창이 다시 열려 모니터를 옮겨 다닐 수 있다(고장 아님). 이어서 GDM에서 Ubuntu 계정으로 로그인한다.

알아 둘 것:

- 원격 로그인은 **기기 앞의 로컬 세션이 없을 때** 쓴다. 같은 사용자가 기기 앞에서 로그인해 있으면 3389 접속이 검은 화면이 된다.
- FreeRDP 창을 닫아도 원격 세션은 남고, 다시 접속하면 같은 바탕화면으로 돌아온다. 창을 닫는 것과 로그아웃은 다르다. 로그아웃하면 실행기도 멈춘다.
- 데스크톱 공유는 **화면이 잠긴 세션에 새 접속을 받지 않는다**(로그 `Session creation inhibited`). SSH에서 `loginctl list-sessions`로 세션 번호를 찾아 `loginctl unlock-session <번호>`로 풀 수 있다. 그동안 기기 모니터 화면도 풀려 있다.
- Mac RDP 앱 Harbor(옛 이름 mac-rdp)은 3389에 키체인 자격 증명으로 접속·로그인할 수 있고, AI 세션의 요청으로도 한다(ADR 0045 2026-12-07 개정). 이 앱의 미니PC 연결에서 AI가 할 수 있는 조작은 화면 보기와 SIW Agent 킬 스위치 켜기뿐이다. 8765 포트 포워딩은 막는다. 앱이 붙으면 이미 있는 원격 세션에 다시 붙는다. 세션을 끝내거나 로그아웃하지 않는다.
- 이전 실패 시도에서 남은 빈 로그인 화면 세션(gdm, `c2` 같은 번호)은 해가 없고 재부팅 때 사라진다.

## 2b. 킬 스위치 켜기 전용 SSH 키 (ADR 0066)

mac-rdp 앱(과 그 앱의 AI 통로)이 미니PC의 SIW Agent 킬 스위치를 **켜기만** 할 수 있게 하는 전용 키다. 이 키로는 끄기, 셸, 포트 포워딩, 다른 명령이 모두 막힌다. 끄는 것은 사람이 SIW Agent 앱에서만 한다.

1. 키쌍은 mac-rdp 쪽에서 ed25519로 만든다. 코멘트는 `siw-kill-on`이다. 개인키는 mac-rdp 앱만 갖고, 코딩 Agent·AI 세션은 보지 않는다. 미니PC에는 공개키만 넣는다.
2. `~/.ssh/authorized_keys`에 한 줄을 넣는다. 데이터 폴더는 이 줄에 고정하고 클라이언트가 바꿀 수 없다.

   ```text
   command="/home/kwlee/stock-intelligence/scripts/siw-kill-on /home/kwlee/stock-intelligence/data",restrict ssh-ed25519 AAAA… siw-kill-on
   ```

   - 넣기 전에 백업한다: `cp -p ~/.ssh/authorized_keys ~/.ssh/authorized_keys.bak-<날짜>`.
   - 저장소에 `.venv`가 있어야 한다(래퍼가 `.venv/bin/python`을 부른다).

3. 앱이 보내는 명령은 `ssh -i <키> kwlee@192.168.0.113 paper`(또는 `live`)다. 응답은 JSON 한 줄이다.

| 보낸 것                            | 결과                                            | 종료 코드 |
| ---------------------------------- | ----------------------------------------------- | --------- |
| `paper`(꺼져 있을 때)              | `engaged`                                       | 0         |
| `paper`(이미 켜져 있을 때)         | `already_on`                                    | 0         |
| `off`, 명령 없음(셸), 그 밖의 명령 | `refused`                                       | 2         |
| `-L` 포트 포워딩                   | 서버가 채널 거부(`administratively prohibited`) | —         |

**점검 항목**(키를 넣거나 바꿀 때마다, 그리고 분기마다):

- [ ] 그 줄에 `restrict`가 있다. 빠지면 이 키로 셸과 포워딩이 열린다.
- [ ] `command="…/scripts/siw-kill-on <데이터 폴더>"`의 두 경로가 지금 저장소와 `SIW_DATA_DIR`(`.env`)와 같다.
- [ ] 위 표대로 동작한다. 시험하면 모의 킬 스위치가 실제로 켜지므로, 시험한 뒤 사람이 SIW Agent 앱에서 끈다.
- [ ] `grep -c siw-kill-on ~/.ssh/authorized_keys`가 1이다(예전 키가 남아 있지 않다).

**확인 기록(2026-12-09):** 0a5358e로 갱신한 뒤 임시 시험 키를 같은 줄로 넣어 확인했다. 시험이 끝난 뒤 그 줄은 지웠다.

- `paper`: `engaged` → `already_on`.
- `off`, 셸, `id; ls`: `refused`(종료 2).
- `-L 18765:127.0.0.1:8765`: 서버가 채널을 거부했다(`administratively prohibited`).
- `live`는 실계좌 킬 스위치라 시험하지 않았다.
- 모의 킬 스위치는 시험으로 켜진 상태다. 사람이 앱에서 끈다.

## 3. 개발 도구와 빌드

CI의 `agent-linux` 작업(`.github/workflows/ci.yml`)과 같은 구성이다. 앱은 실행할 때 저장소가 필요하므로 이 기기에서 빌드한다.

1. 시스템 패키지:

   ```bash
   sudo apt install -y git libwebkit2gtk-4.1-dev build-essential curl wget file libxdo-dev libssl-dev libayatana-appindicator3-dev librsvg2-dev fonts-noto-cjk
   ```

2. 도구: 각 공식 설치 방법을 따른다.
   - Rust: rustup
   - Python: uv(`.python-version` = 3.10)
   - Node `22.23.2`, pnpm `11.25.0`(CI와 같은 버전)
3. 저장소 복제와 빌드:

   ```bash
   git clone https://github.com/pensivetraveler/stock-intelligence.git ~/stock-intelligence
   ```

   ```bash
   cd ~/stock-intelligence && pnpm install --frozen-lockfile && cd apps/desktop && pnpm exec tauri build --bundles deb
   ```

4. 만들어진 `.deb`를 설치한다(`apps/desktop/src-tauri/target/release/bundle/deb/`).

   ```bash
   sudo apt install ./apps/desktop/src-tauri/target/release/bundle/deb/*.deb
   ```

5. `.env`를 만든다. 없으면 API가 `SIW_DATA_DIR` 없이 떠서 모의투자 API가 모두 503(`paper_storage_unconfigured`)을 돌려준다. 키는 `.env`에 넣지 않는다(키 화면 → 키링).

   ```bash
   cd ~/stock-intelligence && cp .env.example .env && chmod 600 .env
   ```

   공백이 든 값은 큰따옴표로 감싼다(예: `SIW_SEC_USER_AGENT="이름 메일"`). 수집기 유닛은 `uv run --env-file .env`로 읽는데, uv는 따옴표 없는 공백 값에서 `Failed to parse environment file` 경고만 내고 **그 줄부터 끝까지 모든 변수를 버린다**(2026-11-25 미니PC uv 0.13.9 실측). `set -a; . ./.env`를 쓰는 스크립트는 같은 줄에서 종료 127로 끝난다. 확인: `grep -nE '^[A-Z_]+=[^"#]*[[:space:]]' .env`가 아무것도 내지 않아야 한다.

6. API가 쓸 Python 환경을 미리 만든다. 앱이 처음 뜰 때 기다리는 시간이 줄어든다.

   ```bash
   cd ~/stock-intelligence && uv sync
   ```

2026-11-20 실측: Ubuntu 24.04.5(커널 7.0), Rust 1.100, uv 0.13.9, Node 22.23.2(nvm), pnpm 11.25.0에서 `tauri build --bundles deb` 71초, 결과 `SIW Agent_0.4.0-dev_amd64.deb`(2.93 MiB, 패키지 이름 `siw-agent`, 실행 파일 `/usr/bin/stock-intelligence-workstation`).

## 4. 첫 실행 (기기 앞에서)

1. SIW Agent를 열고 API가 자동으로 뜨는지 확인한다.
2. 키는 Mac에서 옮겨지지 않는다. SIW Agent의 **"키" 탭**에서 **데모(모의) 키부터** 등록한다(PR #209, ADR 0036 2026-11-20 개정). 키 탭이 없는 이전 빌드라면 미니PC에서 저장소의 Research 웹을 임시로 띄워(`cd ~/stock-intelligence/apps/desktop && pnpm exec vite --host 127.0.0.1 --port 5173`) Firefox로 `http://127.0.0.1:5173`의 키 화면을 쓰고, 등록 뒤 끈다.
3. 실행기 설치 버튼을 눌러 systemd 사용자 서비스로 등록한다. 모의 실행기는 `com.pensivetraveler.siw.agent.runner.service`, 실계좌 실행기는 `com.pensivetraveler.siw.agent.live-runner.service`다. 서비스 파일은 `~/.config/systemd/user/`, 로그는 `$XDG_STATE_HOME/siw-agent`(보통 `~/.local/state/siw-agent`)에 있다.
4. 키움 모의 호출이 되는지 본다. 같은 공유기 뒤라 공인 IP가 iMac과 같으면 등록한 IP가 그대로 통할 가능성이 크지만 확인 전이다.
5. 로그인하면 SIW Agent가 자동으로 뜨게 한다. 로컬 API(`127.0.0.1:8765`)는 독립 서비스가 아니라 앱이 자식 프로세스로 띄우므로, 앱이 닫혀 있으면 API도 없다(실행기와 수집기는 앱과 따로 도는 서비스라 영향이 없다). 재부팅 뒤 앱을 열지 않아 8765가 비어 있던 일이 있었다(2026-12-20).

   ```bash
   mkdir -p ~/.config/autostart && { sed '/^Categories=/d' "/usr/share/applications/SIW Agent.desktop"; echo X-GNOME-Autostart-enabled=true; echo X-GNOME-Autostart-Delay=10; } > ~/.config/autostart/siw-agent.desktop && desktop-file-validate ~/.config/autostart/siw-agent.desktop
   ```

   자동 시작은 앱을 열기만 한다. 무장·실행 승인·킬 스위치 상태는 바꾸지 않는다. 끄려면 이 파일을 지운다. 2026-12-20 미니PC에 넣었고, 같은 세션에서 앱을 띄워 `curl -s http://127.0.0.1:8765/health`가 `{"status":"ok"}`인 것을 확인했다. 실제 로그인 때 자동으로 뜨는지는 다음 재부팅 시험(5절)에서 확인한다(미확인). SSH에서 `systemd-run --user … gio launch`로 시험하면 임시 유닛이 끝날 때 앱도 함께 끝나므로 자동 시작 시험으로 쓰지 않는다.

## 4a. 장중 수집기 (ADR 0059 1단계)

`watch-condition`(키움 실시간 조건검색)과 `watch-halts`(Alpaca SIP 거래정지)를 이 기기의 systemd 사용자 서비스로 돌린다. 규칙은 실행기와 같다. 로그인해야 키링이 열리고, linger는 쓰지 않으며, 유닛 파일에는 키가 없다.

**같은 계좌로 두 기기에서 동시에 돌리지 않는다.** 키움과 Alpaca는 실시간 연결을 하나만 받아, 두 번째 연결이 열리면 먼저 열린 쪽이 끊긴다(ADR 0051).

1. **키 (기기 앞이나 원격 화면에서):** SIW Agent "키" 탭에서 다음을 등록한다.
   - **키움 실계좌 키**: `watch-condition`은 실계좌 키로 조건검색을 구독한다(조회만 하고 주문은 없다). 키움에 등록한 IP에서만 통한다.
   - **Alpaca 키**: `watch-halts`가 쓴다.
2. **Mac의 수집기를 멈추고 자동 시작을 막는다 (iMac 터미널):** plist는 남겨 둔다. 되돌릴 때 다시 올린다. `bootout`만 하면 plist의 `RunAtLoad`·`KeepAlive` 때문에 Mac을 재부팅하거나 다시 로그인할 때 다시 떠서 미니PC와 연결을 다툰다(2026-11-28 확인). 그래서 `disable`도 한다.

   ```bash
   launchctl bootout gui/$(id -u)/com.siw.collector.watch-condition; launchctl bootout gui/$(id -u)/com.siw.collector.watch-halts
   ```

   ```bash
   launchctl disable gui/$(id -u)/com.siw.collector.watch-condition; launchctl disable gui/$(id -u)/com.siw.collector.watch-halts
   ```

3. **미니PC에 설치한다 (SSH 가능):** 데이터 폴더는 `.env`의 `SIW_DATA_DIR`이다. 키 탭이 쓰는 API와 같은 곳이어야 키 목록을 읽는다. 먼저 `print`로 유닛을 확인하고 설치한다.

   ```bash
   cd ~/stock-intelligence && git pull && uv sync && uv run python -m services.collector.systemd print
   ```

   ```bash
   cd ~/stock-intelligence && uv run python -m services.collector.systemd install
   ```

   - 유닛: `~/.config/systemd/user/com.pensivetraveler.siw.collector.watch-condition.service`, `…watch-halts.service`
   - 로그: `~/.local/state/siw-collector/watch-condition.log`, `watch-halts.log`
   - 상태는 `uv run python -m services.collector.systemd status`로 본다. 장 밖에서는 로그에 `"status":"waiting"`이 찍힌다.
   - 키가 없거나 키링이 잠겨 있으면 수집기가 종료되고, 60초 뒤 다시 시작한다(`Restart=always`).

4. **첫 장 세션 확인:** 다음 날 프리마켓부터 기록이 쌓였는지 미니PC에서 본다. 날짜는 뉴욕 기준이다.

   ```bash
   cd ~/stock-intelligence && uv run python -m services.collector export-condition --date <YYYY-MM-DD> --data-dir data | head -40
   ```

   - SSH 명령 한 줄로 부르면 로그인 셸이 아니어서 `uv`가 PATH에 없다(`uv: command not found`). 그때는 `~/.local/bin/uv`로 부른다.
   - 기록 DB는 `data/screeners/kiwoom_condition_watch.sqlite3`(`watches`·`watch_events`·`entry_quotes`)와 `data/screeners/sip_status_watch.sqlite3`(`listens`·`status_changes`)다. 직접 들여다볼 때는 `sqlite3.connect("file:<경로>?mode=ro", uri=True)`처럼 읽기 전용으로 연다. 경로를 틀리게 주면 일반 연결은 빈 파일을 새로 만든다.

5. 정상이면 Mac의 LaunchAgent plist를 지운다(`~/Library/LaunchAgents/com.siw.collector.watch-*.plist`). Mac 화면에서 미니PC 기록을 보려면 아래 4b절로 사본을 받는다.

**되돌리기:** 미니PC에서 `uv run python -m services.collector.systemd uninstall`을 실행하고, Mac에서 막은 것을 풀고 다시 올린다.

```bash
launchctl enable gui/$(id -u)/com.siw.collector.watch-condition; launchctl enable gui/$(id -u)/com.siw.collector.watch-halts
```

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.siw.collector.watch-condition.plist; launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.siw.collector.watch-halts.plist
```

## 4b. 미니PC 기록을 Mac으로 받기 (ADR 0059 2단계)

Mac 저장소에서 실행한다. 미니PC의 수집기는 멈추지 않는다. 미니PC에서는 기록을 읽기 전용으로 열어 임시 백업을 만들고, 받은 뒤 지운다.

```bash
uv run python -m services.collector.pull_records --host 192.168.0.113 --data-dir data
```

- 사본은 `data/screeners/pulled/mini-pc/`에 생기고 `pull.json`에 받은 시각과 백업한 시각이 남는다. Mac의 원래 `data/screeners/*.sqlite3`(2026-11-27까지 Mac 기록)는 그대로 둔다.
- 종료 코드 0은 두 파일 모두 받음, 1은 하나라도 실패(출력 `errors`), 2는 인자 오류. sha256이나 `integrity_check`가 맞지 않으면 그 파일은 이전 사본을 그대로 둔다.
- 회차마다 기록이 `data/screeners/pulled/mini-pc/attempts/YYYY-MM.jsonl`에 두 줄(`started`·`finished`) 쌓인다. `finished`가 없는 회차는 중간에 끊겼거나 기록하지 못한 회차다. 시각은 나노초 정수(`utc_ns`·`mono_ns`)다. 한 회차가 약 4.5KB라, Mac을 종일 켜 두면 하루 1.3MB쯤 쌓인다. 자동으로 지우지 않는다.
  - `clock`은 미니PC 시계에서 Mac 시계를 뺀 값의 범위다. `status`가 `unknown`이면 `reasons`에 이유가 있고 숫자는 비어 있다.
  - `delays`는 시계차를 뺀 지연의 범위다. `raw_ns`는 두 시각을 그냥 뺀 값이라 시계차가 섞여 있다.
  - 기록에 실패하면 복사는 계속하고, 로그에 `this run's record is incomplete`가 남는다.
- Mac API는 세션마다 기록이 있는 파일 하나를 읽는다. 후보 패널의 "기록: mini-pc 사본, … 기준, N분 전" 줄과 빈틈 "미니PC에서 아직 받지 않음"으로 사본이 얼마나 오래됐는지 본다. 장중에 최신으로 보려면 다시 받는다.
- **주기적으로 받기(LaunchAgent `com.siw.collector.pull-records`, 2026-12-01 사용자 결정 "설치해"):** 상주 API와 같은 배포본에서 설치한다. 로그인할 때 한 번, 그 뒤 5분(`--interval`, 최소 60초)마다 받는다. 앞 실행이 끝나기 전에는 다음 실행이 시작되지 않는다. plist에는 배포본·Python·데이터 폴더·호스트만 있고 키는 없다. SSH 키는 암호 없는 `~/.ssh/id_ed25519`를 쓴다.

  ```bash
  cd ~/.local/share/siw/collector-app && .venv/bin/python -m services.collector.launchd install --host 192.168.0.113 --data-dir /Users/kwlee/Programming/Projects-AI/stock_intelligence_workstation_codex_starter_v1_5/data
  ```

  - 확인: `.venv/bin/python -m services.collector.launchd status`(`runs`·`last exit code`), 로그 `~/Library/Logs/siw/pull-records.log`. 설치 전 내용은 `print`로 본다.
  - 멈추기: `.venv/bin/python -m services.collector.launchd uninstall`(plist를 지운다). 미니PC가 꺼져 있으면 실행마다 종료 코드 1로 끝나고 이전 사본이 남는다.

## 4c. 마감 뒤 후보 전체 1분봉 채우기 (ADR 0069)

Mac에서 돈다. 4b로 받은 조건검색 기록과 수동 추가 종목을 읽어 그 세션 후보 전체의 04:00~20:00 ET 1분봉을 시장 데이터 저장소에 채운다. REST만 쓰고 실시간 연결은 열지 않는다.

```bash
cd ~/.local/share/siw/collector-app && .venv/bin/python -m services.collector.launchd install --job fill-candidates --data-dir /Users/kwlee/Programming/Projects-AI/stock_intelligence_workstation_codex_starter_v1_5/data --env-file /Users/kwlee/Programming/Projects-AI/stock_intelligence_workstation_codex_starter_v1_5/.env
```

- 매일 10:30(Mac 현지 시각)과 로그인 때 실행한다. 최근 5세션 가운데 끝나지 않은 세션만 처리한다.
- 손으로 돌리기: 같은 폴더에서 `.venv/bin/python -m services.collector fill-candidates --date 2026-12-29 --data-dir … --env-file …`. 기간은 `--from-date`·`--to-date`.
- 종료 코드: 0 모두 끝남, 1 실패·미시도가 남았거나 기록 사본이 세션 끝까지 오지 않음, 2 인자·설정 오류.
- 결과: `data/candidate_bars.sqlite3`의 `candidate_bars`(종목일별 상태·봉 수·거래 없는 분·보강 시각)와 `candidate_sessions`(기록의 빈틈). 다른 프로그램은 읽기 전용으로 연다.
- 확인·멈추기: `… launchd status --job fill-candidates`, `… launchd uninstall --job fill-candidates`. 로그 `~/Library/Logs/siw/fill-candidates.log`.

## 5. 실기기 확인표 (ADR 0045 미검증 항목)

| 항목                                                                              | 결과                                                                                                                                                                                                                                                                                                                 | 날짜       |
| --------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------- |
| Wayland·실제 GPU에서 화면 렌더링, 한글 표시                                       | 통과(Wayland, AMD Phoenix3, 사용자 눈 확인)                                                                                                                                                                                                                                                                          | 2026-11-20 |
| 로그인 직후 실행기와 키링의 시작 순서, 키 읽기 성공                               | 미실행                                                                                                                                                                                                                                                                                                               |            |
| 키링이 잠겼을 때 비밀번호 창 동작                                                 | 미실행                                                                                                                                                                                                                                                                                                               |            |
| 재부팅 → 로그인 뒤 실행기 자동 재기동                                             | 통과(2026-12-20 12:00 재부팅, 12:01:20 기기 앞 로그인과 함께 실행기·수집기 2개 시작, 실행기 `idle`). 키 읽기는 이 기록으로 확인 안 됨                                                                                                                                                                                |
| 로그인 뒤 SIW Agent 자동 시작과 8765 API(4절 5)                                   | 미실행(2026-12-20 자동 시작 항목 추가, 수동 실행으로 API `ok`만 확인)                                                                                                                                                                                                                                                |
| 재부팅 → 원격 로그인(3389, FreeRDP), 키링 열림, 끊어도 세션 유지·같은 세션 재접속 | 통과(원격 Wayland 세션, 키링 `Locked=false`). 실행기 미설치 상태라 재기동은 미확인                                                                                                                                                                                                                                   | 2026-11-23 |
| 앱 종료 때 앱이 띄운 API 정지                                                     | 통과(종료 뒤 uv·uvicorn 프로세스 사라짐, 재실행 때 새로 뜸)                                                                                                                                                                                                                                                          | 2026-11-20 |
| Linux에서 키움 모의 서버 호출(IP 등록 포함)                                       | 통과(키 탭 등록 키를 키링에서 읽어 `mockapi.kiwoom.com` 토큰 발급, 공인 IP는 iMac과 같음)                                                                                                                                                                                                                            | 2026-11-28 |
| 킬 스위치: 화면 버튼, SSH의 `systemctl --user stop`                               | SSH stop 통과(1초, `paper runner stopped`). 화면 버튼 통과(`POST /v1/paper/kill` 200, 상태 `halted=true`, 실행기 heartbeat 계속). 앱 "설치하고 시작"의 `restart`가 한 번 90초 멈췄던 문제는 PR #268로 고침(아래 주)                                                                                                  | 2026-11-28 |
| 장중 수집기 설치, 미니PC 공인 IP에서 키움 실계좌 조건검색 구독                    | 통과. 설치(2026-11-28): 두 유닛 active, 키링에서 키 읽고 `waiting`. 구독(뉴욕 2026-11-30): `environment=real`로 `SIW_당일급등주` 구독, 30분마다 갱신(watch 33개)                                                                                                                                                     | 2026-12-01 |
| 미니PC 수집기로 첫 장 세션 기록(프리마켓~애프터마켓)                              | 통과(뉴욕 2026-11-30). 조건검색: 09:01Z~01:00Z(뉴욕 04:01~20:00), 이벤트 2263건(편입 562), 끊김은 22:53Z 한 번(`ConnectionClosedOK`, 5초 뒤 다시 구독). 편입 시세 `entry_quotes` 562건 모두 `ok`. SIP 상태: 08:58Z~01:00Z 한 번의 연결로 끊김 없이 들음, 상태 변화 5854건. `export-condition --date 2026-11-30` 정상 | 2026-12-01 |

주(2026-11-28): systemd 기본 `KillMode=control-group`은 SIGTERM을 `uv`와 Python 자식 모두에 보내고, `uv`가 받은 신호를 자식에게 다시 넘긴다. 그래서 Python은 SIGTERM을 두 번 받는다. 신호 처리기가 `threading.Event.set()`을 부르던 고치기 전 코드(모의·실계좌 실행기, 수집기)는 두 번째 신호가 첫 처리기 안에서 끼어들면 Event 잠금에서 교착한다. Mac 재현: SIGTERM 세 번이면 200회 중 15회 멈춤, 한 번이면 0회. 멈추면 `TimeoutStopSec`(90초) 뒤 SIGKILL로 끝나고 종료 기록이 남지 않는다. macOS launchd는 주 프로세스에만 보내 해당하지 않는다. PR #268(머지 576951a)에서 고쳤다. 미니PC 확인(2026-11-28): `git pull` 뒤 실행기 `restart` 20회 모두 0.1초 안, 정지 로그 남음, SIGKILL 없음(실행기 유닛은 아직 `KillMode` 없는 옛 앱이 쓴 것이라 신호 두 번 받는 조건 그대로 시험했다). 수집기는 `install`로 `KillMode=mixed`가 들어갔고 restart 0.1초. 실행기 유닛은 앱을 새로 빌드해(576951a, `tauri build` 19초) `.deb`를 다시 설치하고 "설치하고 시작"을 눌러 `KillMode=mixed`가 들어갔고, restart 0.09초였다(2026-11-28). 반복 시험 때 알아 둘 것: 10초 안에 다섯 번 넘게 시작하면 systemd가 `start-limit-hit`으로 멈춘다. `systemctl --user reset-failed <유닛> && systemctl --user start <유닛>`으로 되살린다.

## 6. 2026-12 하드웨어 증설 (사용자)

전원을 끄고 전원선을 뺀 뒤 작업한다. 실행기가 돌고 있으면 앱에서 먼저 정지한다.

- **RAM:** K12의 출고 램 구성(한 개 또는 두 개)은 확인하지 않았다. 슬롯이 둘 다 차 있으면 16GB를 더하려면 교체해야 한다. 증설 뒤 `free -h`로 용량을 확인한다.
- **2TB SSD:** OS는 512GB에 그대로 둔다. 2TB는 ext4로 포맷해 `/data`처럼 붙이고, `/etc/fstab`에는 UUID로 적는다. 시세 저장(`SIW_DATA_DIR`) 등을 옮길지는 그때 정한다. 옮기기 전의 데이터 경로와 백업을 먼저 확인한다.
- **BIOS 내장 GPU 고정 배정:** 지금 6GB(`/sys/class/drm/card1/device/mem_info_vram_total`, 2026-12-02)라 16GB 중 OS는 9.5GiB만 본다. 증설 때 BIOS의 UMA Frame Buffer 값을 적어 두고, 바꾸지는 않는다(ADR 0062 2절 — 로컬 LLM 측정 뒤 정함).
- 증설 뒤 5절의 재부팅 → 로그인 항목을 한 번 더 확인한다.

## 7. 실계좌 운영 전에 남은 일

- Mac의 SIW Research에서 승인한 전략 버전을 미니PC로 옮기는 경로가 없다. 네트워크 파일시스템으로 SQLite를 공유하는 방식은 지원하지 않는다.
- 원격 화면은 2a절(원격 로그인)로 생겼다. 원격 킬 스위치는 없다. 당장은 SSH에서 `systemctl --user stop com.pensivetraveler.siw.agent.runner.service com.pensivetraveler.siw.agent.live-runner.service`가 대안이다. 다시 로그인했을 때 주문을 막는 것은 DB의 정지 상태다.
- ADR 0047(실계좌, 주문마다 승인)이 열렸으므로 ADR 0045의 재검토 조건에 해당한다. 특히 재부팅 뒤 로그인 전까지 보호 주문(ADR 0044) 감시가 멈추는 문제를 다시 본다.

## 8. 로컬 LLM (ADR 0062, 설치 전 — 계획)

장 뒤 텍스트 처리(뉴스 2단계 분류, 희석 공시 JSON 추출, 영문 공시 한국어 요약)를 위한 보조 경로다. 검토 결과와 이유는 [ADR 0062](../decisions/0062-mini-pc-local-llm.md)에 있다. 주문 판단·실행 경로에는 쓰지 않는다.

**아직 설치하지 않는다.** 다음이 모두 갖춰져야 한다: 모델 배정 회신이 ADR 0062에 적히고 사용자가 확정함, RAM 32GB 증설과 `free -h` 확인, 2TB SSD `/data` 마운트, BIOS 내장 GPU 고정 배정 확인(6절). 장중(뉴욕 04:00~20:00)에는 설치·다운로드·모델 로드·측정을 하지 않는다. 수집기와 실행기는 멈추거나 재시작하지 않는다.

아래 명령은 sudo가 필요하므로 **사용자가 미니PC 터미널(SSH 가능)에서** 실행한다. `<모델>`은 확정된 모델 태그로 바꾼다.

### 8.0 설치 전 확인

```bash
free -h; df -h /data; TZ=America/New_York date
```

- `free -h`의 total이 약 26GiB(BIOS 고정 배정 6GB를 둔 경우) 이상, `/data`가 2TB 디스크, 뉴욕 시각이 20:15~03:30(또는 주말)이어야 한다.
- 남은 gdm 로그인 화면 세션(`loginctl list-sessions`의 gdm `c2`~)은 하나에 약 240MiB씩 쓴다(2026-12-02, 6개). 증설 재부팅 때 사라진다.

### 8.1 런타임 설치

```bash
curl -fsSL https://ollama.com/download/ollama-linux-amd64.tar.zst | sudo tar x -C /usr
```

```bash
sudo useradd -r -s /bin/false -U -m -d /usr/share/ollama ollama && sudo usermod -a -G render,video ollama
```

```bash
sudo install -d -o ollama -g ollama -m 750 /data/ollama /data/ollama/models
```

- `kwlee`는 `ollama` 그룹에 넣지 않는다(모델 폴더는 서비스만 쓴다). CLI는 API로 붙으므로 그룹이 필요 없다.
- ROCm 압축본(`ollama-linux-amd64-rocm.tar.zst`)은 받지 않는다. 780M(gfx1103)은 지원 표에 없다(ADR 0062).

### 8.2 서비스·상한·시간 창

서비스 유닛(공식 문서 기준, enable하지 않는다):

```bash
sudo tee /etc/systemd/system/ollama.service >/dev/null <<'UNIT'
[Unit]
Description=Ollama Service (SIW after-hours only, ADR 0062)
After=network-online.target

[Service]
ExecCondition=/usr/local/libexec/siw-ollama-window-check
ExecStart=/usr/bin/ollama serve
User=ollama
Group=ollama
Restart=on-failure
RestartSec=10
Environment="PATH=/usr/local/bin:/usr/bin:/bin"
UNIT
```

상한과 환경(drop-in). `MemoryHigh`·`MemoryMax`는 `free -h` total − 8GiB를 넘지 않게 맞춘다(아래는 total 26GiB 기준):

```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d && sudo tee /etc/systemd/system/ollama.service.d/siw-limits.conf >/dev/null <<'UNIT'
[Service]
Environment="OLLAMA_HOST=127.0.0.1:11434"
Environment="OLLAMA_MODELS=/data/ollama/models"
Environment="OLLAMA_NO_CLOUD=1"
Environment="OLLAMA_MAX_LOADED_MODELS=1"
Environment="OLLAMA_NUM_PARALLEL=1"
Environment="OLLAMA_CONTEXT_LENGTH=8192"
Environment="OLLAMA_KEEP_ALIVE=10m"
MemoryHigh=16G
MemoryMax=18G
MemorySwapMax=0
OOMScoreAdjust=900
CPUQuota=1000%
CPUWeight=20
Nice=15
IOWeight=20
IOSchedulingClass=idle
UNIT
```

시간 창 확인 스크립트. 뉴욕 월~금 03:30~20:15면 시작을 거부한다:

```bash
sudo install -d /usr/local/libexec && sudo tee /usr/local/libexec/siw-ollama-window-check >/dev/null <<'SH'
#!/bin/sh
# ADR 0062: refuse to start during the collector window (New York Mon-Fri 03:30-20:15).
dow=$(TZ=America/New_York date +%u)
hm=$(TZ=America/New_York date +%H%M)
if [ "$dow" -le 5 ] && [ "$hm" -ge 330 ] && [ "$hm" -lt 2015 ]; then
  echo "siw-ollama: market-hours window (New York $hm, day $dow), refusing to start" >&2
  exit 1
fi
exit 0
SH
sudo chmod 755 /usr/local/libexec/siw-ollama-window-check
```

켜고 끄는 타이머:

```bash
sudo tee /etc/systemd/system/siw-ollama-start.timer >/dev/null <<'UNIT'
[Unit]
Description=Start Ollama after US extended hours (ADR 0062)

[Timer]
OnCalendar=*-*-* 20:15 America/New_York
Unit=ollama.service

[Install]
WantedBy=timers.target
UNIT
sudo tee /etc/systemd/system/siw-ollama-stop.service >/dev/null <<'UNIT'
[Unit]
Description=Stop Ollama before US premarket collectors (ADR 0062)

[Service]
Type=oneshot
ExecStart=/usr/bin/systemctl stop ollama.service
UNIT
sudo tee /etc/systemd/system/siw-ollama-stop.timer >/dev/null <<'UNIT'
[Unit]
Description=Stop Ollama at 03:30 New York (ADR 0062)

[Timer]
OnCalendar=*-*-* 03:30 America/New_York
Unit=siw-ollama-stop.service

[Install]
WantedBy=timers.target
UNIT
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now siw-ollama-start.timer siw-ollama-stop.timer && systemctl list-timers 'siw-ollama-*' --no-pager
```

확인:

- `systemctl is-enabled ollama.service`가 `disabled`여야 한다(부팅 때 저절로 뜨지 않음).
- `ExecCondition`이라 장중에는 실패가 아니라 "조건 불충족"으로 건너뛴다(`Restart=`가 되풀이하지 않는다).
- 장중에 `sudo systemctl start ollama.service`가 서비스를 띄우지 않고 `journalctl -u ollama -n 5`에 `refusing to start`가 남아야 한다(장중 확인은 가벼운 조회라 해도 된다).
- `ss -ltnp | grep 11434`가 `127.0.0.1:11434`만 보여야 한다.

### 8.3 모델 받기와 GPU 확인 (장 밖)

```bash
sudo systemctl start ollama.service && ollama pull <모델> && ollama run <모델> --verbose "Say OK."
```

```bash
ollama ps
```

- PROCESSOR 칸이 `100% GPU`면 Vulkan, `100% CPU`면 CPU다. 결과를 5절 표에 적는다.
- CPU만으로 비교할 때는 drop-in에 `Environment="OLLAMA_VULKAN=0"`을 더해 `daemon-reload` 뒤 재시작한다.

### 8.4 측정 (장 밖, ADR 0062 6절)

공개 예시(뉴스 기사, S-1·424B·8-K 발췌)를 하나씩 API로 보내고 응답의 `prompt_eval_count`·`prompt_eval_duration`·`eval_count`·`eval_duration`으로 입력·출력 속도를 계산한다(시간 단위는 나노초).

```bash
curl -s http://127.0.0.1:11434/api/generate -d '{"model":"<모델>","prompt":"<예시>","stream":false}' | python3 -c 'import json,sys; r=json.load(sys.stdin); print(r["prompt_eval_count"]/r["prompt_eval_duration"]*1e9, r["eval_count"]/r["eval_duration"]*1e9)'
```

같이 본다:

- `systemctl show ollama.service -p MemoryPeak`, `cat /sys/class/drm/card1/device/mem_info_gtt_used /sys/class/drm/card1/device/mem_info_vram_used`, `free -h`. Vulkan에서 GTT는 cgroup 상한에 안 잡힐 수 있다(ADR 0062).
- SIW 서비스: `systemctl --user show com.pensivetraveler.siw.collector.watch-condition.service com.pensivetraveler.siw.collector.watch-halts.service com.pensivetraveler.siw.agent.runner.service -p NRestarts -p MemoryCurrent`. 측정 전후 `NRestarts`가 같아야 한다.
- 다음 장 세션 뒤 4a절 4번의 `export-condition`으로 기록에 빈틈이 없는지 본다.

### 8.5 되돌리기

```bash
sudo systemctl disable --now siw-ollama-start.timer siw-ollama-stop.timer && sudo systemctl stop ollama.service
```

```bash
sudo rm -f /etc/systemd/system/ollama.service /etc/systemd/system/siw-ollama-start.timer /etc/systemd/system/siw-ollama-stop.timer /etc/systemd/system/siw-ollama-stop.service /usr/local/libexec/siw-ollama-window-check && sudo rm -rf /etc/systemd/system/ollama.service.d && sudo systemctl daemon-reload
```

```bash
sudo rm -f /usr/bin/ollama && sudo rm -rf /usr/lib/ollama && sudo userdel ollama; sudo groupdel ollama; sudo rm -rf /usr/share/ollama
```

모델까지 지우려면 `sudo rm -rf /data/ollama`. 공식 문서의 `$(which ollama | tr 'bin' 'lib')`는 글자 단위 치환이라 쓰지 않고 경로를 직접 적었다. SIW 사용자 서비스와 `~/stock-intelligence`는 건드리지 않는다.

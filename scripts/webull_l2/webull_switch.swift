#!/usr/bin/env swift
// webull_switch.swift — Webull L2 패널 종목 전환기
//
// 용도: Webull Order Book (L2) 패널의 종목을 바꾼다.
//       OCR로 변경을 확인하고, 실패하면 Escape를 누르고 종료한다.
//
// 컴파일:
//   swiftc webull_switch.swift -o webull_switch
//
// 실행:
//   ./webull_switch --layout layout_7_panels.json \
//       --panel 1 --symbol LABT \
//       --window-id 7153          # 선택: 여러 Webull 창이 있을 때
//
// 필수 권한: 시스템 설정 > 개인정보 보호 및 보안 > 손쉬운 사용
//
// 안전 규칙:
//   - 클릭은 패널 헤더 띠 안에서만 (y: header.y ± header.h/2 범위)
//   - 입력 가능한 키: 영문 대문자, 마침표, 하이픈, Backspace, Return, Escape
//   - Webull 창 경계 밖은 절대 클릭하지 않음
//   - OCR 검증 실패 시 Escape 후 종료 코드 2 반환
//   - 로그: 모든 클릭·입력 행위를 stderr 에 기록

import ApplicationServices
import AppKit
import Foundation

// MARK: - 오류 타입

enum SwitchError: Error, CustomStringConvertible {
    case noWebull
    case noWindow
    case layoutReadFailed(String)
    case badSymbol(String)
    case badPanel(Int, Int)
    case headerOutOfBounds
    case searchFieldNotFound
    case verifyFailed(String, String)   // expected, actual
    case ocrFailed(String)

    var description: String {
        switch self {
        case .noWebull: return "Webull이 실행되어 있지 않습니다"
        case .noWindow: return "Webull 창을 찾을 수 없습니다"
        case .layoutReadFailed(let p): return "레이아웃 파일 읽기 실패: \(p)"
        case .badSymbol(let s): return "허용되지 않는 종목 심볼: \(s)"
        case .badPanel(let n, let max): return "패널 번호 \(n) 범위 초과 (1–\(max))"
        case .headerOutOfBounds: return "헤더 클릭 위치가 Webull 창 밖입니다"
        case .searchFieldNotFound: return "접근성 API로 검색 필드를 찾지 못했습니다 — 좌표 모드로 재시도합니다"
        case .verifyFailed(let exp, let got): return "OCR 검증 실패: 기대 \(exp), 실제 '\(got)'"
        case .ocrFailed(let msg): return "OCR 오류: \(msg)"
        }
    }
}

// MARK: - 명령행 인수

struct Args {
    var layoutPath: String = ""
    var panel: Int = 0
    var symbol: String = ""
    var windowId: CGWindowID? = nil
    var skipVerify: Bool = false
    var dryRun: Bool = false
}

func parseArgs() throws -> Args {
    var a = Args()
    var rest = Array(CommandLine.arguments.dropFirst())
    while !rest.isEmpty {
        let key = rest.removeFirst()
        switch key {
        case "--layout":
            guard !rest.isEmpty else { throw SwitchError.layoutReadFailed("--layout 값 없음") }
            a.layoutPath = rest.removeFirst()
        case "--panel":
            guard !rest.isEmpty, let n = Int(rest.first!) else { throw SwitchError.badPanel(0, 0) }
            a.panel = n; rest.removeFirst()
        case "--symbol":
            guard !rest.isEmpty else { throw SwitchError.badSymbol("") }
            a.symbol = rest.removeFirst()
        case "--window-id":
            guard !rest.isEmpty, let n = UInt32(rest.first!) else { break }
            a.windowId = CGWindowID(n); rest.removeFirst()
        case "--skip-verify":
            a.skipVerify = true
        case "--dry-run":
            a.dryRun = true
        default:
            fputs("경고: 알 수 없는 인수 \(key)\n", stderr)
        }
    }
    return a
}

// MARK: - 심볼 검증

// 허용: 1–6자 영문 대문자, 마침표, 하이픈 (예: AAPL, BRK.A, BRK-B)
let symbolPattern = try! NSRegularExpression(pattern: "^[A-Z][A-Z.\\-]{0,5}$")

func validateSymbol(_ s: String) throws -> String {
    let upper = s.uppercased()
    let range = NSRange(upper.startIndex..., in: upper)
    guard symbolPattern.firstMatch(in: upper, range: range) != nil else {
        throw SwitchError.badSymbol(s)
    }
    return upper
}

// 입력 가능한 키 집합 (영문 대문자, 마침표, 하이픈, Backspace, Return)
let allowedInputChars = CharacterSet.uppercaseLetters.union(CharacterSet(charactersIn: ".-\r\u{7f}"))

// MARK: - 레이아웃 JSON

struct PanelLayout: Decodable {
    let x: Int
    let w: Int
    let header_y: Int?   // row 2 오버라이드 (없으면 전역 header.y 사용)
}
struct HeaderLayout: Decodable {
    let y: Int
    let h: Int
}
struct Layout: Decodable {
    let header: HeaderLayout
    let table: HeaderLayout  // h 만 사용
    let panels: [PanelLayout]
}

func loadLayout(_ path: String) throws -> Layout {
    let url: URL
    if path.hasPrefix("/") {
        url = URL(fileURLWithPath: path)
    } else {
        url = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
            .appendingPathComponent(path)
    }
    guard let data = try? Data(contentsOf: url) else {
        throw SwitchError.layoutReadFailed(url.path)
    }
    return try JSONDecoder().decode(Layout.self, from: data)
}

// MARK: - Webull 창 찾기

func findWebullWindow(windowId: CGWindowID?) -> (pid: pid_t, frame: CGRect)? {
    let apps = NSWorkspace.shared.runningApplications
    guard let app = apps.first(where: {
        $0.localizedName?.lowercased().contains("webull") == true
    }) else { return nil }

    let pid = app.processIdentifier

    // window-id 지정 시 optionIncludingWindow로 직접 쿼리 (최소화·비활성 창도 포함)
    // 미지정 시 optionOnScreenOnly로 화면에 보이는 창 전체 조회
    let queryOpt: CGWindowListOption
    let queryId: CGWindowID
    if let wid = windowId {
        queryOpt = [.optionIncludingWindow]
        queryId  = wid
    } else {
        queryOpt = [.optionOnScreenOnly]
        queryId  = kCGNullWindowID
    }

    guard let list = CGWindowListCopyWindowInfo(queryOpt, queryId) as? [[String: Any]] else {
        return nil
    }

    for info in list {
        guard let ownerPid = info[kCGWindowOwnerPID as String] as? Int32,
              ownerPid == pid else { continue }

        if let boundsDict = info[kCGWindowBounds as String] as? [String: Any],
           let rect = CGRect(dictionaryRepresentation: boundsDict as CFDictionary) {
            // 너무 작은 창(팝업 등) 제외
            if rect.width > 400 { return (pid, rect) }
        }
    }
    return nil
}

// MARK: - 접근성 API: 검색 필드 탐색

func axAttr(_ el: AXUIElement, _ key: String) -> AnyObject? {
    var val: AnyObject?
    AXUIElementCopyAttributeValue(el, key as CFString, &val)
    return val
}

func axChildren(_ el: AXUIElement) -> [AXUIElement] {
    (axAttr(el, kAXChildrenAttribute) as? [AXUIElement]) ?? []
}

func axFrame(_ el: AXUIElement) -> CGRect {
    var pos = CGPoint.zero
    var sz = CGSize.zero
    if let p = axAttr(el, kAXPositionAttribute) { AXValueGetValue(p as! AXValue, .cgPoint, &pos) }
    if let s = axAttr(el, kAXSizeAttribute)    { AXValueGetValue(s as! AXValue, .cgSize, &sz)   }
    return CGRect(origin: pos, size: sz)
}

/// 패널 헤더 띠 안에 있는 텍스트 필드/검색 필드를 찾는다.
/// headerBand: 화면 좌표 (CGWindowListCopyWindowInfo 기준, 좌상단 원점)
func findSearchField(
    in app: AXUIElement,
    headerBand: CGRect,
    maxDepth: Int = 8
) -> AXUIElement? {
    func search(_ el: AXUIElement, depth: Int) -> AXUIElement? {
        guard depth <= maxDepth else { return nil }
        let role = (axAttr(el, kAXRoleAttribute) as? String) ?? ""
        if role == kAXTextFieldRole || role == "AXSearchField" || role == "AXComboBox" {
            let f = axFrame(el)
            // 헤더 띠 Y 범위 안에 있는지 확인
            if headerBand.intersects(f) { return el }
        }
        for child in axChildren(el) {
            if let found = search(child, depth: depth + 1) { return found }
        }
        return nil
    }
    return search(app, depth: 0)
}

// MARK: - CGEvent 합성 입력 (좌표 기반 폴백)

/// 주어진 화면 좌표를 클릭한다 (Quartz 좌표계 — 좌상단 원점).
func syntheticClick(at point: CGPoint, log: Bool = true) {
    let src = CGEventSource(stateID: .hidSystemState)
    let down = CGEvent(mouseEventSource: src, mouseType: .leftMouseDown,
                       mouseCursorPosition: point, mouseButton: .left)
    let up   = CGEvent(mouseEventSource: src, mouseType: .leftMouseUp,
                       mouseCursorPosition: point, mouseButton: .left)
    down?.post(tap: .cghidEventTap)
    Thread.sleep(forTimeInterval: 0.05)
    up?.post(tap: .cghidEventTap)
    if log {
        fputs("[CLICK] (\(Int(point.x)), \(Int(point.y)))\n", stderr)
    }
}

/// 키 코드를 합성 입력한다.
/// keyCode: macOS virtual key codes
func syntheticKey(_ keyCode: CGKeyCode, flags: CGEventFlags = [], log: String? = nil) {
    let src = CGEventSource(stateID: .hidSystemState)
    let down = CGEvent(keyboardEventSource: src, virtualKey: keyCode, keyDown: true)
    let up   = CGEvent(keyboardEventSource: src, virtualKey: keyCode, keyDown: false)
    down?.flags = flags
    up?.flags   = flags
    down?.post(tap: .cghidEventTap)
    Thread.sleep(forTimeInterval: 0.03)
    up?.post(tap: .cghidEventTap)
    if let desc = log {
        fputs("[KEY] \(desc)\n", stderr)
    }
}

/// 텍스트를 키보드 이벤트로 입력한다. 허용된 문자만 보낸다.
func syntheticType(_ text: String) {
    let src = CGEventSource(stateID: .hidSystemState)
    for ch in text.unicodeScalars {
        guard allowedInputChars.contains(ch) else {
            fputs("[WARN] 허용되지 않는 문자 '\(ch)' — 건너뜀\n", stderr)
            continue
        }
        let ev = CGEvent(keyboardEventSource: src, virtualKey: 0, keyDown: true)
        var utf16 = [UniChar(ch.value)]
        ev?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &utf16)
        let evUp = CGEvent(keyboardEventSource: src, virtualKey: 0, keyDown: false)
        evUp?.keyboardSetUnicodeString(stringLength: 1, unicodeString: &utf16)
        ev?.post(tap: .cghidEventTap)
        Thread.sleep(forTimeInterval: 0.04)
        evUp?.post(tap: .cghidEventTap)
        Thread.sleep(forTimeInterval: 0.04)
    }
    fputs("[TYPE] \(text)\n", stderr)
}

// MARK: - vision_ocr 로 헤더 종목 읽기

func readHeaderSymbol(
    windowId: CGWindowID,
    panelX: Int,
    panelW: Int,
    headerY: Int,
    headerH: Int,
    binDir: String
) throws -> String {
    // screencapture 로 패널 헤더만 캡처
    let tmpImg = "/tmp/webull_switch_verify_\(Int(Date().timeIntervalSince1970)).png"
    defer { try? FileManager.default.removeItem(atPath: tmpImg) }

    let sc = Process()
    sc.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
    sc.arguments = ["-l", String(windowId), "-o", "-x", tmpImg]
    try sc.run(); sc.waitUntilExit()
    guard sc.terminationStatus == 0 else {
        throw SwitchError.ocrFailed("screencapture 실패 (\(sc.terminationStatus))")
    }

    // vision_ocr ocr <img> x,y,w,h
    let ocrBin = "\(binDir)/vision_ocr"
    // layout JSON의 x, w, header_y, header_h는 Retina px 단위 — 추가 ×2 불필요
    let cx = panelX, cy = headerY
    let cw = panelW, ch = headerH
    let crop = "\(cx),\(cy),\(cw),\(ch)"

    let ocrProc = Process()
    ocrProc.executableURL = URL(fileURLWithPath: ocrBin)
    ocrProc.arguments = ["ocr", tmpImg, crop]
    let pipe = Pipe()
    ocrProc.standardOutput = pipe
    try ocrProc.run(); ocrProc.waitUntilExit()

    let raw = String(data: pipe.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
    // panel_symbol 과 같은 로직: 첫 단어 중 "Q"를 건너뛴 대문자 티커
    let tickerRe = try! NSRegularExpression(pattern: "^[A-Z][A-Z.]{0,5}$")
    for token in raw.split(separator: "\n").flatMap({ $0.split(separator: " ") }) {
        let t = String(token)
        if t == "Q" { continue }
        let r = NSRange(t.startIndex..., in: t)
        if tickerRe.firstMatch(in: t, range: r) != nil { return t }
    }
    return ""
}

// MARK: - 메인

func main() throws {
    let args = try parseArgs()

    // 필수 인수 확인
    guard !args.layoutPath.isEmpty else {
        fputs("사용법: webull_switch --layout <json> --panel <n> --symbol <SYM>\n", stderr)
        exit(1)
    }
    let symbol = try validateSymbol(args.symbol)
    let layout = try loadLayout(args.layoutPath)

    guard args.panel >= 1, args.panel <= layout.panels.count else {
        throw SwitchError.badPanel(args.panel, layout.panels.count)
    }
    let panelIdx = args.panel - 1
    let panel = layout.panels[panelIdx]
    let header = layout.header
    // row 2 패널은 header_y 오버라이드 사용 (없으면 전역 header.y)
    let panelHeaderY = panel.header_y ?? header.y

    // Webull 창 찾기
    guard let (pid, winFrame) = findWebullWindow(windowId: args.windowId) else {
        throw SwitchError.noWebull
    }
    fputs("[INFO] Webull 창: PID \(pid), (\(Int(winFrame.minX)),\(Int(winFrame.minY))) \(Int(winFrame.width))×\(Int(winFrame.height))\n", stderr)

    // 헤더 클릭 위치 계산 (창 상대 → 화면 절대 좌표, 포인트 단위)
    // layout JSON의 좌표는 창 내부 픽셀 (@2x). 포인트로 변환: ÷2
    let headerCenterX = winFrame.minX + CGFloat(panel.x + panel.w / 2) / 2.0
    let headerCenterY = winFrame.minY + CGFloat(panelHeaderY + header.h / 2) / 2.0
    let clickPoint    = CGPoint(x: headerCenterX, y: headerCenterY)

    // 안전 검사: 클릭 위치가 창 안에 있는지
    let headerBand = CGRect(
        x: winFrame.minX + CGFloat(panel.x) / 2.0,
        y: winFrame.minY + CGFloat(panelHeaderY) / 2.0,
        width:  CGFloat(panel.w) / 2.0,
        height: CGFloat(header.h) / 2.0
    )
    guard winFrame.contains(clickPoint) else {
        throw SwitchError.headerOutOfBounds
    }

    fputs("[INFO] 패널 \(args.panel), 종목 → \(symbol)\n", stderr)
    fputs("[INFO] 헤더 클릭 예정: (\(Int(clickPoint.x)), \(Int(clickPoint.y)))\n", stderr)

    if args.dryRun {
        fputs("[DRY-RUN] 실제 입력을 보내지 않습니다.\n", stderr)
        print("DRY-RUN OK: panel=\(args.panel) symbol=\(symbol) click=(\(Int(clickPoint.x)),\(Int(clickPoint.y)))")
        return
    }

    // 접근성 허가 확인
    let trusted = AXIsProcessTrustedWithOptions(nil)
    guard trusted else {
        fputs("손쉬운 사용 권한이 없습니다. 시스템 설정 > 개인정보 보호 및 보안 > 손쉬운 사용에서 이 터미널 앱을 허용하세요.\n", stderr)
        exit(1)
    }

    // 1단계: 접근성 API로 검색 필드 시도
    var usedAX = false
    let axApp = AXUIElementCreateApplication(pid)
    if let field = findSearchField(in: axApp, headerBand: headerBand) {
        // AX 필드에 직접 값 쓰기 (클릭 없이)
        let setResult = AXUIElementSetAttributeValue(field, kAXValueAttribute as CFString, symbol as CFTypeRef)
        if setResult == .success {
            fputs("[AX] 검색 필드에 직접 값 설정: \(symbol)\n", stderr)
            usedAX = true
            // Enter로 검색 확정
            Thread.sleep(forTimeInterval: 0.1)
            syntheticKey(0x24, log: "Return (AX 확정)")
        } else {
            fputs("[AX] 직접 쓰기 실패 (\(setResult.rawValue)) — 클릭 모드로 전환\n", stderr)
        }
    } else {
        fputs("[AX] 검색 필드 미발견 — 좌표 클릭 모드\n", stderr)
    }

    // 2단계: AX 실패 시 좌표 기반 입력
    if !usedAX {
        // Webull 창을 앞으로
        AXUIElementSetAttributeValue(axApp, kAXFrontmostAttribute as CFString, true as CFTypeRef)
        Thread.sleep(forTimeInterval: 0.15)

        // 헤더 클릭 (검색 필드 활성화)
        syntheticClick(at: clickPoint)
        Thread.sleep(forTimeInterval: 0.25)

        // 기존 텍스트 모두 선택 후 삭제 (Cmd+A, Backspace)
        syntheticKey(0x00, flags: .maskCommand, log: "Cmd+A")
        Thread.sleep(forTimeInterval: 0.08)
        syntheticKey(0x33, log: "Backspace")
        Thread.sleep(forTimeInterval: 0.08)

        // 종목 입력
        syntheticType(symbol)
        Thread.sleep(forTimeInterval: 0.15)

        // Enter로 검색 확정
        syntheticKey(0x24, log: "Return")
    }

    Thread.sleep(forTimeInterval: 0.6)   // 패널 갱신 대기

    // 3단계: OCR로 종목 확인
    if args.skipVerify {
        fputs("[INFO] 검증 생략\n", stderr)
        print("OK: panel=\(args.panel) symbol=\(symbol) (검증 생략)")
        return
    }

    // vision_ocr 바이너리 위치 추측
    let scriptDir = URL(fileURLWithPath: CommandLine.arguments[0])
        .deletingLastPathComponent().path
    let binCandidates = [
        "\(scriptDir)/../../../Library/Application Support/siw-webull-l2-trial/bin",
        "\(scriptDir)/bin",
        "\(NSHomeDirectory())/Library/Application Support/siw-webull-l2-trial/bin",
    ]
    let binDir = binCandidates.first {
        FileManager.default.fileExists(atPath: "\($0)/vision_ocr")
    } ?? ""

    guard !binDir.isEmpty else {
        fputs("[WARN] vision_ocr 바이너리를 찾지 못해 OCR 검증을 건너뜁니다.\n", stderr)
        print("OK (검증 불가): panel=\(args.panel) symbol=\(symbol)")
        return
    }

    // 창 ID 가져오기 (OCR용)
    var actualWindowId: CGWindowID = args.windowId ?? 0
    if actualWindowId == 0 {
        if let list = CGWindowListCopyWindowInfo(
            [.optionOnScreenOnly], kCGNullWindowID
        ) as? [[String: Any]] {
            for info in list {
                if let ownerPid = info[kCGWindowOwnerPID as String] as? Int32,
                   ownerPid == pid,
                   let wid = info[kCGWindowNumber as String] as? Int {
                    actualWindowId = CGWindowID(wid)
                    break
                }
            }
        }
    }

    guard actualWindowId != 0 else {
        fputs("[WARN] 창 ID를 얻지 못해 OCR 검증을 건너뜁니다.\n", stderr)
        print("OK (검증 불가): panel=\(args.panel) symbol=\(symbol)")
        return
    }

    let got = try readHeaderSymbol(
        windowId: actualWindowId,
        panelX: panel.x,
        panelW: panel.w,
        headerY: panelHeaderY,
        headerH: header.h,
        binDir: binDir
    )
    fputs("[OCR] 패널 헤더 종목: '\(got)'\n", stderr)

    if got == symbol {
        print("OK: panel=\(args.panel) symbol=\(symbol)")
    } else {
        // OCR 불일치 → Escape 보내고 오류
        fputs("[ERROR] 종목 불일치 — Escape 전송\n", stderr)
        syntheticKey(0x35, log: "Escape (복구)")
        throw SwitchError.verifyFailed(symbol, got)
    }
}

// MARK: - 진입점

do {
    try main()
} catch {
    fputs("오류: \(error)\n", stderr)
    exit(2)
}

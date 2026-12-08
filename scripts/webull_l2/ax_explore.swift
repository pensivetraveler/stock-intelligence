#!/usr/bin/env swift
// ax_explore.swift — Webull 접근성 트리 탐색기
// 용도: Webull이 AXUIElement를 통해 어떤 UI 요소를 드러내는지 확인한다.
//       webull_switch 를 만들기 전에 이 도구를 먼저 실행한다.
// 컴파일: swiftc ax_explore.swift -o ax_explore
// 실행:   ./ax_explore [--max-depth N] [--find TEXT]
//
// 필수 권한: 시스템 설정 > 개인정보 보호 및 보안 > 손쉬운 사용
//           이 바이너리를 실행하는 앱(터미널 등)에 권한을 부여해야 한다.

import ApplicationServices
import AppKit
import Foundation

// MARK: - 명령행 인수

var maxDepth = 6
var findText: String? = nil
var args = CommandLine.arguments.dropFirst()
while !args.isEmpty {
    let arg = args.removeFirst()
    switch arg {
    case "--max-depth":
        if let v = args.first, let n = Int(v) { maxDepth = n; args.removeFirst() }
    case "--find":
        if let v = args.first { findText = v.lowercased(); args.removeFirst() }
    default:
        fputs("알 수 없는 옵션: \(arg)\n", stderr)
    }
}

// MARK: - 접근성 API 허가 확인

let trusted = AXIsProcessTrustedWithOptions(
    [kAXTrustedCheckOptionPrompt.takeRetainedValue() as String: true] as CFDictionary
)
if !trusted {
    fputs("손쉬운 사용 권한이 없습니다. 시스템 설정 > 개인정보 보호 및 보안 > 손쉬운 사용에서 이 터미널 앱을 허용하세요.\n", stderr)
    exit(1)
}

// MARK: - Webull 프로세스 찾기

func findWebull() -> AXUIElement? {
    let apps = NSWorkspace.shared.runningApplications
    for app in apps {
        guard let name = app.localizedName,
              name.lowercased().contains("webull") else { continue }
        print("▶ Webull 프로세스 발견: \(name) (PID \(app.processIdentifier))")
        return AXUIElementCreateApplication(app.processIdentifier)
    }
    return nil
}

guard let webullApp = findWebull() else {
    fputs("Webull이 실행되어 있지 않습니다.\n", stderr)
    exit(1)
}

// MARK: - 속성 읽기 헬퍼

func attr(_ el: AXUIElement, _ key: String) -> AnyObject? {
    var val: AnyObject?
    AXUIElementCopyAttributeValue(el, key as CFString, &val)
    return val
}

func strAttr(_ el: AXUIElement, _ key: String) -> String {
    (attr(el, key) as? String) ?? ""
}

func children(_ el: AXUIElement) -> [AXUIElement] {
    guard let arr = attr(el, kAXChildrenAttribute) as? [AXUIElement] else { return [] }
    return arr
}

func frame(_ el: AXUIElement) -> CGRect {
    var pos = CGPoint.zero
    var size = CGSize.zero
    if let p = attr(el, kAXPositionAttribute) {
        AXValueGetValue(p as! AXValue, .cgPoint, &pos)
    }
    if let s = attr(el, kAXSizeAttribute) {
        AXValueGetValue(s as! AXValue, .cgSize, &size)
    }
    return CGRect(origin: pos, size: size)
}

// MARK: - 트리 출력

var matchCount = 0

func walk(_ el: AXUIElement, depth: Int, prefix: String) {
    guard depth <= maxDepth else { return }

    let role = strAttr(el, kAXRoleAttribute)
    let title = strAttr(el, kAXTitleAttribute)
    let value = strAttr(el, kAXValueAttribute)
    let desc = strAttr(el, kAXDescriptionAttribute)
    let placeholder = strAttr(el, kAXPlaceholderValueAttribute)
    let f = frame(el)

    var parts: [String] = [role]
    if !title.isEmpty { parts.append("title=\(title.prefix(60))") }
    if !value.isEmpty { parts.append("value=\(value.prefix(60))") }
    if !desc.isEmpty { parts.append("desc=\(desc.prefix(60))") }
    if !placeholder.isEmpty { parts.append("placeholder=\(placeholder.prefix(40))") }
    if f != .zero { parts.append("@(\(Int(f.minX)),\(Int(f.minY)) \(Int(f.width))×\(Int(f.height)))") }

    let line = prefix + parts.joined(separator: " | ")

    if let needle = findText {
        let hay = line.lowercased()
        if hay.contains(needle) {
            print(line)
            matchCount += 1
        }
    } else {
        print(line)
    }

    for child in children(el) {
        walk(child, depth: depth + 1, prefix: prefix + "  ")
    }
}

// MARK: - 실행

if let needle = findText {
    print("# \"\(needle)\" 포함 요소 검색 (최대 깊이 \(maxDepth))…\n")
} else {
    print("# Webull 접근성 트리 (최대 깊이 \(maxDepth))\n")
    print("실행 팁: 시간이 오래 걸리면 --max-depth 3 으로 줄이거나 --find 'textfield' 로 검색하세요.\n")
}

walk(webullApp, depth: 0, prefix: "")

if let needle = findText {
    print("\n# 검색 결과: \"\(needle)\" 일치 \(matchCount)개")
}

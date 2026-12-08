// Local helper for the Webull L2 screen trial (ADR 0065): list windows and read text with
// Apple Vision. Nothing leaves this Mac; it only reads windows and image files.
//
//   vision_ocr windows [owner-substring]        -> JSON list of on-screen windows
//   vision_ocr ocr <image.png> [x,y,w,h]        -> JSON {width, height, items[]}
//
// OCR boxes are in image pixels with the origin at the top left. The optional crop is in
// pixels of the input image.
import AppKit
import CoreGraphics
import Foundation
import Vision

func emit(_ value: Any) {
    guard let data = try? JSONSerialization.data(withJSONObject: value, options: [.sortedKeys]),
          let text = String(data: data, encoding: .utf8)
    else {
        FileHandle.standardError.write("could not encode JSON\n".data(using: .utf8)!)
        exit(3)
    }
    print(text)
}

func fail(_ message: String, code: Int32 = 2) -> Never {
    FileHandle.standardError.write("\(message)\n".data(using: .utf8)!)
    exit(code)
}

func listWindows(owner: String?) {
    let options: CGWindowListOption = [.optionOnScreenOnly, .excludeDesktopElements]
    let info = CGWindowListCopyWindowInfo(options, kCGNullWindowID) as? [[String: Any]] ?? []
    var out: [[String: Any]] = []
    for window in info {
        let ownerName = window[kCGWindowOwnerName as String] as? String ?? ""
        if let owner, !ownerName.localizedCaseInsensitiveContains(owner) { continue }
        if (window[kCGWindowLayer as String] as? Int ?? 0) != 0 { continue }
        let bounds = window[kCGWindowBounds as String] as? [String: Any] ?? [:]
        out.append([
            "id": window[kCGWindowNumber as String] as? Int ?? 0,
            "owner": ownerName,
            "title": window[kCGWindowName as String] as? String ?? "",
            "x": bounds["X"] as? Double ?? 0,
            "y": bounds["Y"] as? Double ?? 0,
            "width": bounds["Width"] as? Double ?? 0,
            "height": bounds["Height"] as? Double ?? 0,
        ])
    }
    emit(out)
}

func loadImage(_ path: String) -> CGImage {
    guard let image = NSImage(contentsOfFile: path),
          let cgImage = image.cgImage(forProposedRect: nil, context: nil, hints: nil)
    else { fail("cannot read image \(path)") }
    return cgImage
}

func parseCrop(_ text: String) -> CGRect {
    let parts = text.split(separator: ",").compactMap { Double($0) }
    guard parts.count == 4 else { fail("crop must be x,y,w,h in pixels") }
    return CGRect(x: parts[0], y: parts[1], width: parts[2], height: parts[3])
}

func read(_ source: CGImage, crop: CGRect?) -> [String: Any] {
    var cgImage = source
    if let crop {
        guard let cropped = source.cropping(to: crop) else { fail("crop is outside the image") }
        cgImage = cropped
    }
    let width = Double(cgImage.width)
    let height = Double(cgImage.height)
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false  // tickers, MPIDs and numbers are not words
    request.recognitionLanguages = ["en-US"]
    do {
        try VNImageRequestHandler(cgImage: cgImage, options: [:]).perform([request])
    } catch {
        fail("Vision failed: \(error)", code: 4)
    }
    var items: [[String: Any]] = []
    for observation in request.results ?? [] {
        guard let best = observation.topCandidates(1).first else { continue }
        let box = observation.boundingBox  // normalized, origin bottom left
        items.append([
            "text": best.string,
            "confidence": Double(best.confidence),
            "x": box.minX * width,
            "y": (1 - box.maxY) * height,
            "w": box.width * width,
            "h": box.height * height,
        ])
    }
    return ["width": width, "height": height, "items": items]
}

/// Decode the screenshot once and read many crops of it in parallel (one frame = ~30 crops).
func readMany(path: String, crops: [CGRect]) {
    let source = loadImage(path)
    var results = [[String: Any]](repeating: [:], count: crops.count)
    let lock = NSLock()
    DispatchQueue.concurrentPerform(iterations: crops.count) { index in
        let result = read(source, crop: crops[index])
        lock.lock()
        results[index] = result
        lock.unlock()
    }
    emit(["results": results])
}

let args = CommandLine.arguments
let usage = "usage: vision_ocr windows [owner] | ocr <image> [x,y,w,h] | ocr-many <image> <x,y,w,h>..."
guard args.count >= 2 else { fail(usage) }
switch args[1] {
case "windows":
    listWindows(owner: args.count >= 3 ? args[2] : nil)
case "ocr":
    guard args.count >= 3 else { fail("usage: vision_ocr ocr <image> [x,y,w,h]") }
    emit(read(loadImage(args[2]), crop: args.count >= 4 ? parseCrop(args[3]) : nil))
case "ocr-many":
    guard args.count >= 4 else { fail(usage) }
    readMany(path: args[2], crops: args[3...].map(parseCrop))
default:
    fail("unknown command \(args[1])")
}

// figure: for every picture of a movie the mask of whoever stands in front (Vision: the subject and the person, one after the other), for fluid.py
// usage: figure MOVIE OUT WIDTH     writes OUT.mask (bytes: pictures * 2 * height * WIDTH) and prints: pictures WIDTH height
import AVFoundation
import Foundation
import Vision

let A = CommandLine.arguments, W = Int(A[3])!
let asset = AVURLAsset(url: URL(fileURLWithPath: A[1])), wait = DispatchSemaphore(value: 0)
var track: AVAssetTrack?
Task { track = try? await asset.loadTracks(withMediaType: .video).first; wait.signal() }
wait.wait()
guard let track, let reader = try? AVAssetReader(asset: asset) else { print("no movie"); exit(2) }
let film = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.add(film); reader.startReading()
FileManager.default.createFile(atPath: A[2] + ".mask", contents: nil)
let file = FileHandle(forWritingAtPath: A[2] + ".mask")!
var H = 0, n = 0

func shrink(_ p: CVPixelBuffer) -> [UInt8] {                    // each point is the mean of what lies under it
    CVPixelBufferLockBaseAddress(p, .readOnly); defer { CVPixelBufferUnlockBaseAddress(p, .readOnly) }
    let w = CVPixelBufferGetWidth(p), h = CVPixelBufferGetHeight(p), row = CVPixelBufferGetBytesPerRow(p), bytes = CVPixelBufferGetPixelFormatType(p) == kCVPixelFormatType_OneComponent8
    let base = CVPixelBufferGetBaseAddress(p)!; var out = [UInt8](repeating: 0, count: W * H)
    for y in 0..<H {
        let y0 = y * h / H, y1 = max(y0 + 1, (y + 1) * h / H)
        for x in 0..<W {
            let x0 = x * w / W, x1 = max(x0 + 1, (x + 1) * w / W); var sum: Float = 0
            for v in y0..<y1 { let r = base + v * row; for u in x0..<x1 { sum += bytes ? Float(r.assumingMemoryBound(to: UInt8.self)[u]) / 255 : r.assumingMemoryBound(to: Float32.self)[u] } }
            out[y * W + x] = UInt8(max(0, min(255, sum / Float((y1 - y0) * (x1 - x0)) * 255)))
        }
    }
    return out
}

while let sample = film.copyNextSampleBuffer() {
    autoreleasepool {
        guard let p = CMSampleBufferGetImageBuffer(sample) else { return }
        H = Int((Double(W * CVPixelBufferGetHeight(p)) / Double(CVPixelBufferGetWidth(p))).rounded())
        let ask = VNImageRequestHandler(cvPixelBuffer: p, options: [:]), subject = VNGenerateForegroundInstanceMaskRequest(), person = VNGeneratePersonSegmentationRequest()
        person.qualityLevel = .accurate; person.outputPixelFormat = kCVPixelFormatType_OneComponent8
        try? ask.perform([subject, person])
        let none = [UInt8](repeating: 0, count: W * H)
        if let r = subject.results?.first, let m = try? r.generateScaledMaskForImage(forInstances: r.allInstances, from: ask) { file.write(Data(shrink(m))) } else { file.write(Data(none)) }
        if let r = person.results?.first { file.write(Data(shrink(r.pixelBuffer))) } else { file.write(Data(none)) }
        n += 1
    }
}
file.closeFile(); print(n, W, H)

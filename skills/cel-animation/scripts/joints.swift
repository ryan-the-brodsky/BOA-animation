// joints FILM.mp4 OUT.csv FROM TO [EVERY] : where are head, shoulders, elbows, wrists and hips of every person in every picture? Apple's own detector (Vision). One line for each person and picture.
import AVFoundation
import Foundation
import Vision
let a = CommandLine.arguments
let url = URL(fileURLWithPath: a[1]), from = Int(a[3])!, to = Int(a[4])!, every = a.count > 5 ? Int(a[5])! : 1
let asset = AVURLAsset(url: url)
let sem = DispatchSemaphore(value: 0)
var track: AVAssetTrack!, fps: Float = 24, size = CGSize.zero
Task { track = try await asset.loadTracks(withMediaType: .video)[0]; fps = try await track.load(.nominalFrameRate); size = try await track.load(.naturalSize); sem.signal() }
sem.wait()
let reader = try AVAssetReader(asset: asset)
let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
reader.timeRange = CMTimeRange(start: CMTime(seconds: (Double(from) - 0.5) / Double(fps), preferredTimescale: 90000), end: CMTime(seconds: (Double(to) + 0.5) / Double(fps), preferredTimescale: 90000))
reader.add(out); reader.startReading()
let names: [(String, VNHumanBodyPoseObservation.JointName)] = [("nose", .nose), ("neck", .neck), ("ls", .leftShoulder), ("rs", .rightShoulder), ("le", .leftElbow), ("re", .rightElbow), ("lw", .leftWrist), ("rw", .rightWrist), ("root", .root), ("lh", .leftHip), ("rh", .rightHip), ("lear", .leftEar), ("rear", .rightEar)]
var text = "frame,person," + names.map { "\($0.0)_x,\($0.0)_y,\($0.0)_c" }.joined(separator: ",") + "\n"
while let s = out.copyNextSampleBuffer() {
    let n = Int((CMSampleBufferGetPresentationTimeStamp(s).seconds * Double(fps)).rounded())
    if n < from || n >= to || (n - from) % every != 0 { continue }
    guard let p = CMSampleBufferGetImageBuffer(s) else { continue }
    let r = VNDetectHumanBodyPoseRequest()
    try VNImageRequestHandler(cvPixelBuffer: p, options: [:]).perform([r])
    for (i, o) in (r.results ?? []).enumerated() {
        let q = try o.recognizedPoints(.all)
        text += "\(n),\(i)," + names.map { m in if let v = q[m.1], v.confidence > 0.05 { return String(format: "%.1f,%.1f,%.2f", v.location.x * size.width, (1 - v.location.y) * size.height, v.confidence) } else { return ",,0" } }.joined(separator: ",") + "\n"
    }
}
try text.write(toFile: a[2], atomically: true, encoding: .utf8)

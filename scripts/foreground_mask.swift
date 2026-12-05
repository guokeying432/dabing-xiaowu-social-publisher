import CoreImage
import Darwin
import Foundation
import Vision

guard #available(macOS 14.0, *), CommandLine.arguments.count == 3 else { exit(1) }
let input = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
let handler = VNImageRequestHandler(url: input)
let request = VNGenerateForegroundInstanceMaskRequest()

do {
    try handler.perform([request])
    guard let result = request.results?.first, !result.allInstances.isEmpty else { exit(1) }
    let mask = try result.generateScaledMaskForImage(forInstances: result.allInstances, from: handler)
    let context = CIContext()
    try context.writePNGRepresentation(
        of: CIImage(cvPixelBuffer: mask),
        to: output,
        format: .RGBA8,
        colorSpace: CGColorSpaceCreateDeviceRGB()
    )
} catch {
    exit(1)
}

import CoreGraphics
import Foundation
import ImageIO

let source = URL(fileURLWithPath: CommandLine.arguments[1])
let destination = URL(fileURLWithPath: CommandLine.arguments[2])
guard let input = CGImageSourceCreateWithURL(source as CFURL, nil),
      let original = CGImageSourceCreateImageAtIndex(input, 0, nil),
      original.width == original.height else {
    fatalError("A square PNG is required for the application icon.")
}

func representation(pixels: Int) -> Data {
    guard let canvas = CGContext(data: nil, width: pixels, height: pixels,
        bitsPerComponent: 8, bytesPerRow: 0,
        space: CGColorSpace(name: CGColorSpace.sRGB)!,
        bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
        fatalError("Unable to create the icon canvas.")
    }
    canvas.interpolationQuality = .high
    canvas.draw(original, in: CGRect(x: 0, y: 0, width: pixels, height: pixels))
    let png = NSMutableData()
    guard let bitmap = canvas.makeImage(),
          let output = CGImageDestinationCreateWithData(png, "public.png" as CFString, 1, nil) else {
        fatalError("Unable to encode the icon.")
    }
    CGImageDestinationAddImage(output, bitmap, nil)
    guard CGImageDestinationFinalize(output) else { fatalError("Icon export failed.") }
    return png as Data
}

func block(_ type: String, _ contents: Data) -> Data {
    var data = Data(type.utf8)
    data.append(withUnsafeBytes(of: UInt32(contents.count + 8).bigEndian) { Data($0) })
    data.append(contents)
    return data
}

var representations = Data()
for (type, pixels) in [
    ("icp4", 16), ("icp5", 32), ("ic07", 128), ("ic08", 256), ("ic09", 512),
    ("ic11", 32), ("ic12", 64), ("ic13", 256), ("ic14", 512), ("ic10", 1024)
] {
    representations.append(block(type, representation(pixels: pixels)))
}
try block("icns", representations).write(to: destination, options: .atomic)

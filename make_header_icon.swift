import AppKit

let input = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
guard let data = try? Data(contentsOf: input), let bitmap = NSBitmapImageRep(data: data) else {
    fatalError("Cannot read the application artwork")
}
// Preserve the supplied pixels; set the image's natural size for inline use.
bitmap.size = NSSize(width: 18, height: 18)
guard let png = bitmap.representation(using: .png, properties: [:]) else {
    fatalError("Cannot encode the inline icon")
}
try png.write(to: output)
guard let image = NSImage(contentsOf: output), abs(image.size.width - 18) < 0.01,
      abs(image.size.height - 18) < 0.01 else {
    fatalError("The inline icon has an incorrect natural size")
}

import CryptoKit
import Foundation

let arguments = CommandLine.arguments
guard arguments.count >= 4 else {
    fatalError("Use keygen <private-key> <public-key> or sign <private-key> <archive>.")
}

let keyURL = URL(fileURLWithPath: arguments[2])
switch arguments[1] {
case "keygen":
    let key: Curve25519.Signing.PrivateKey
    if FileManager.default.fileExists(atPath: keyURL.path) {
        key = try Curve25519.Signing.PrivateKey(rawRepresentation: Data(contentsOf: keyURL))
    } else {
        try FileManager.default.createDirectory(at: keyURL.deletingLastPathComponent(), withIntermediateDirectories: true)
        key = Curve25519.Signing.PrivateKey()
        try key.rawRepresentation.write(to: keyURL, options: .atomic)
    }
    try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: keyURL.path)
    let publicKey = key.publicKey.rawRepresentation.base64EncodedString()
    try (publicKey + "\n").write(toFile: arguments[3], atomically: true, encoding: .utf8)
case "sign":
    let key = try Curve25519.Signing.PrivateKey(rawRepresentation: Data(contentsOf: keyURL))
    let archive = try Data(contentsOf: URL(fileURLWithPath: arguments[3]))
    let signature = try key.signature(for: archive)
    guard key.publicKey.isValidSignature(signature, for: archive) else { fatalError("Signature verification failed.") }
    print(signature.base64EncodedString())
default:
    fatalError("Unknown operation.")
}

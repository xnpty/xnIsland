import AppKit
import Darwin

@_silgen_name("XNAcquireInstanceLockAtPath")
private func acquireInstanceLock(_ path: UnsafePointer<CChar>) -> Int32

enum SingleInstance {
    static func enforce() {
        guard Bundle.main.bundleIdentifier == "com.xnisland.app",
              Bundle.main.executableURL?.lastPathComponent == "xnIsland" else { return }
        do {
            let directory = FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0]
                .appendingPathComponent("com.xnisland.app", isDirectory: true)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
            let result = directory.appendingPathComponent("instance.lock").path.withCString(acquireInstanceLock)
            if result == 0 { Darwin.exit(0) }
            if result == 1 {
                DispatchQueue.main.async {
                    let ownPID = ProcessInfo.processInfo.processIdentifier
                    for identifier in ["com.xnisland.app", "com.CanopyV2.canopy"] {
                        for application in NSRunningApplication.runningApplications(withBundleIdentifier: identifier)
                        where application.processIdentifier != ownPID {
                            application.terminate()
                        }
                    }
                }
            }
        } catch {
            NSLog("xnIsland: instance lock could not be created: %@", error.localizedDescription)
        }
    }
}

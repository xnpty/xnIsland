import AppKit
import Foundation
import ObjectiveC.runtime

private let languageMenuTag = 0x584E4C

private final class LanguageMenuController: NSObject {
    static let shared = LanguageMenuController()
    private var preparing = false
    private var observers: [NSObjectProtocol] = []

    private var language: String {
        (UserDefaults.standard.stringArray(forKey: "AppleLanguages")?.first ?? Locale.preferredLanguages.first ?? "vi")
            .hasPrefix("vi") ? "vi" : "en"
    }

    func install() {
        if let original = class_getInstanceMethod(NSMenu.self, #selector(NSMenu.update)),
           let replacement = class_getInstanceMethod(NSMenu.self, #selector(NSMenu.xn_update)) {
            method_exchangeImplementations(original, replacement)
        }
        if let original = class_getInstanceMethod(NSMenu.self, #selector(NSMenu.popUp(positioning:at:in:))),
           let replacement = class_getInstanceMethod(NSMenu.self, #selector(NSMenu.xn_popUp(positioning:at:in:))) {
            method_exchangeImplementations(original, replacement)
        }
        let center = NotificationCenter.default
        observers.append(center.addObserver(forName: NSMenu.didBeginTrackingNotification, object: nil, queue: .main) { note in
            if let menu = note.object as? NSMenu { self.prepare(menu) }
        })
        observers.append(center.addObserver(forName: NSWindow.didBecomeKeyNotification, object: nil, queue: .main) { note in
            if let window = note.object as? NSWindow {
                window.title = window.title.replacingOccurrences(of: "Canopy", with: "xnIsland", options: .caseInsensitive)
            }
        })
        if let main = NSApp.mainMenu {
            prepare(main)
            for item in main.items { if let menu = item.submenu { prepare(menu) } }
        }
    }

    func prepare(_ menu: NSMenu) {
        guard Thread.isMainThread, !preparing else { return }
        preparing = true
        defer { preparing = false }
        for item in menu.items {
            if item.title.localizedCaseInsensitiveContains("Portal") {
                menu.removeItem(item)
            } else {
                item.title = item.title.replacingOccurrences(of: "Canopy", with: "xnIsland", options: .caseInsensitive)
            }
        }
        if let existing = menu.item(withTag: languageMenuTag) {
            for item in existing.submenu?.items ?? [] {
                item.state = (item.representedObject as? String) == language ? .on : .off
            }
            return
        }
        let quit = menu.items.firstIndex { item in
            item.action == #selector(NSApplication.terminate(_:)) ||
            item.title.localizedCaseInsensitiveContains("Quit xnIsland") ||
            item.title.localizedCaseInsensitiveContains("Thoát xnIsland")
        }
        let hasSettings = menu.items.contains { item in
            ["Settings", "Preferences", "Cài đặt"].contains { item.title.localizedCaseInsensitiveContains($0) }
        }
        guard quit != nil || (menu.supermenu == nil && hasSettings) else { return }
        let parent = NSMenuItem(title: "EN / VI", action: nil, keyEquivalent: "")
        parent.tag = languageMenuTag
        let choices = NSMenu(title: "EN / VI")
        choices.autoenablesItems = false
        for (code, title) in [("en", "EN — English"), ("vi", "VI — Tiếng Việt")] {
            let item = NSMenuItem(title: title, action: #selector(selectLanguage(_:)), keyEquivalent: "")
            item.target = self
            item.representedObject = code
            item.state = language == code ? .on : .off
            choices.addItem(item)
        }
        parent.submenu = choices
        menu.insertItem(parent, at: quit ?? menu.numberOfItems)
    }

    @objc private func selectLanguage(_ item: NSMenuItem) {
        guard let code = item.representedObject as? String, ["en", "vi"].contains(code), code != language else { return }
        UserDefaults.standard.set([code], forKey: "AppleLanguages")
        UserDefaults.standard.synchronize()
        let restart = Process()
        restart.executableURL = URL(fileURLWithPath: "/bin/sh")
        restart.arguments = ["-c", "while /bin/kill -0 \"$1\" 2>/dev/null; do /bin/sleep 0.2; done\nexec /usr/bin/open \"$2\"", "xnIsland-language", String(ProcessInfo.processInfo.processIdentifier), Bundle.main.bundleURL.path]
        restart.standardOutput = FileHandle.nullDevice
        restart.standardError = FileHandle.nullDevice
        do {
            try restart.run()
            NSApp.terminate(nil)
        } catch {
            NSLog("xnIsland: language saved; restart the application to apply it.")
        }
    }
}

private extension NSMenu {
    @objc func xn_update() {
        LanguageMenuController.shared.prepare(self)
        xn_update()
    }

    @objc func xn_popUp(positioning item: NSMenuItem?, at point: NSPoint, in view: NSView?) -> Bool {
        LanguageMenuController.shared.prepare(self)
        return xn_popUp(positioning: item, at: point, in: view)
    }
}

@_cdecl("XNInstallLanguageMenu")
public func installLanguageMenu() {
    SingleInstance.enforce()
    StatusIconController.installHooks()
    DispatchQueue.main.async { LanguageMenuController.shared.install() }
}

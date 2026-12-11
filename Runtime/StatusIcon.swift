import AppKit
import ObjectiveC.runtime

private final class MenuBarImage: NSImage {
    override var isTemplate: Bool {
        get { true }
        set { super.isTemplate = true }
    }
}

final class StatusIconController {
    static let shared = StatusIconController()
    private let buttons = NSHashTable<NSStatusBarButton>.weakObjects()
    private var observations: [NSKeyValueObservation] = []
    private lazy var image: NSImage? = {
        guard let url = Bundle.main.url(forResource: "MenuBarIcon", withExtension: "png"),
              let image = MenuBarImage(contentsOf: url) else { return nil }
        image.size = NSSize(width: 18, height: 18)
        image.isTemplate = true
        return image
    }()

    static func installHooks() {
        if let original = class_getInstanceMethod(NSStatusBar.self, #selector(NSStatusBar.statusItem(withLength:))),
           let replacement = class_getInstanceMethod(NSStatusBar.self, #selector(NSStatusBar.xn_statusItem(withLength:))) {
            method_exchangeImplementations(original, replacement)
        }
        let selector = #selector(setter: NSButton.image)
        if let original = class_getInstanceMethod(NSStatusBarButton.self, selector),
           let replacement = class_getInstanceMethod(NSStatusBarButton.self, #selector(NSStatusBarButton.xn_setImage(_:))) {
            class_addMethod(NSStatusBarButton.self, selector, method_getImplementation(original), method_getTypeEncoding(original))
            if let own = class_getInstanceMethod(NSStatusBarButton.self, selector) {
                method_exchangeImplementations(own, replacement)
            }
        }
    }

    func register(_ item: NSStatusItem) {
        guard let button = item.button, let image else { return }
        buttons.add(button)
        button.image = image
        button.imageScaling = .scaleProportionallyDown
        observations.append(button.observe(\.image, options: .new) { [weak self] button, _ in
            guard let image = self?.image, button.image !== image else { return }
            button.image = image
        })
    }

    func replacement(for button: NSStatusBarButton, proposed: NSImage?) -> NSImage? {
        buttons.contains(button) ? image ?? proposed : proposed
    }
}

private extension NSStatusBar {
    @objc func xn_statusItem(withLength length: CGFloat) -> NSStatusItem {
        let item = xn_statusItem(withLength: length)
        StatusIconController.shared.register(item)
        return item
    }
}

private extension NSStatusBarButton {
    @objc func xn_setImage(_ proposed: NSImage?) {
        xn_setImage(StatusIconController.shared.replacement(for: self, proposed: proposed))
    }
}

//
//  KeyboardCapture.swift
//  Glide (iOS remote)
//
//  An invisible first-responder that turns the on-screen (or hardware)
//  keyboard into Glide events.
//
//  We use a hidden UITextField that actually edits a buffer of zero-width
//  spaces and report the *delta* on every change (via .editingChanged). This
//  is more robust than vetoing edits: because the field really deletes a
//  character on each backspace, the system's press-and-hold auto-repeat keeps
//  firing, and we refill the buffer so there's always something to delete.
//

import SwiftUI
import UIKit

struct KeyboardCapture: UIViewRepresentable {
    @Binding var isActive: Bool
    let send: (GlideMessage) -> Void

    func makeUIView(context: Context) -> KeyInputView {
        let view = KeyInputView()
        view.send = send
        view.onDeactivate = { isActive = false }
        return view
    }

    func updateUIView(_ uiView: KeyInputView, context: Context) {
        uiView.send = send
        if isActive, !uiView.isFirstResponder {
            _ = uiView.becomeFirstResponder()
        } else if !isActive, uiView.isFirstResponder {
            _ = uiView.resignFirstResponder()
        }
    }
}

final class KeyInputView: UITextField {
    var send: ((GlideMessage) -> Void)?
    var onDeactivate: (() -> Void)?

    /// A buffer of zero-width spaces. Invisible, and big enough that several
    /// fast backspaces (before we refill) still have something to delete.
    private static let bufferLength = 24
    private static let baseline = String(repeating: "\u{200B}", count: bufferLength)

    /// True while we programmatically reset the buffer, so the resulting change
    /// notification is ignored.
    private var isResetting = false

    override init(frame: CGRect) {
        super.init(frame: frame)
        addTarget(self, action: #selector(editingChanged), for: .editingChanged)
        // Keep keystrokes literal and predictable for a remote keyboard.
        autocorrectionType = .no
        autocapitalizationType = .none
        smartQuotesType = .no
        smartDashesType = .no
        smartInsertDeleteType = .no
        spellCheckingType = .no
        keyboardType = .default
        returnKeyType = .default
        tintColor = .clear
        textColor = .clear
        text = Self.baseline
        moveCaretToEnd()
    }

    @available(*, unavailable)
    required init?(coder: NSCoder) { fatalError() }

    override var canBecomeFirstResponder: Bool { true }

    override func becomeFirstResponder() -> Bool {
        let ok = super.becomeFirstResponder()
        resetBuffer()
        return ok
    }

    // MARK: - Change → Glide events

    @objc private func editingChanged() {
        guard !isResetting else { return }
        let current = text ?? ""
        let base = Self.baseline

        if current.count > base.count {
            // Inserted text is appended past the buffer (caret is kept at end).
            let inserted = String(current.dropFirst(base.count))
            if !inserted.isEmpty { send?(.text(inserted)) }
        } else if current.count < base.count {
            let deletions = base.count - current.count
            for _ in 0..<deletions { send?(.key(.delete, [])) }
        }
        Haptics.soft()
        resetBuffer()
    }

    /// Return is delivered as a newline insertion on a single-line field, which
    /// `editingChanged` won't see, so handle it via the insert path instead.
    override func insertText(_ text: String) {
        if text == "\n" {
            send?(.key(.return, []))
            Haptics.soft()
            return
        }
        super.insertText(text)
    }

    private func resetBuffer() {
        isResetting = true
        text = Self.baseline
        moveCaretToEnd()
        isResetting = false
    }

    private func moveCaretToEnd() {
        if let end = position(from: endOfDocument, offset: 0) {
            selectedTextRange = textRange(from: end, to: end)
        }
    }

    override func resignFirstResponder() -> Bool {
        let result = super.resignFirstResponder()
        if result { onDeactivate?() }
        return result
    }

    // MARK: - Hardware keyboard extras

    /// Navigation keys an on-screen keyboard can't produce (arrows, esc, tab)
    /// when a physical keyboard is attached. Character keys fall through to the
    /// editing path above so they aren't sent twice.
    override func pressesBegan(_ presses: Set<UIPress>, with event: UIPressesEvent?) {
        var handled = false
        for press in presses {
            guard let key = press.key else { continue }
            let mods = modifiers(from: key.modifierFlags)
            switch key.keyCode {
            case .keyboardEscape:     send?(.key(.escape, mods)); handled = true
            case .keyboardTab:        send?(.key(.tab, mods));    handled = true
            case .keyboardLeftArrow:  send?(.key(.left, mods));   handled = true
            case .keyboardRightArrow: send?(.key(.right, mods));  handled = true
            case .keyboardUpArrow:    send?(.key(.up, mods));     handled = true
            case .keyboardDownArrow:  send?(.key(.down, mods));   handled = true
            default: break
            }
        }
        if !handled { super.pressesBegan(presses, with: event) }
    }

    private func modifiers(from flags: UIKeyModifierFlags) -> GlideModifiers {
        var mods: GlideModifiers = []
        if flags.contains(.command)   { mods.insert(.command) }
        if flags.contains(.shift)     { mods.insert(.shift) }
        if flags.contains(.alternate) { mods.insert(.option) }
        if flags.contains(.control)   { mods.insert(.control) }
        return mods
    }
}

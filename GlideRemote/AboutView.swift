//
//  AboutView.swift
//  Glide (iOS remote)
//
//  Version, links, the short version of the privacy policy, and credits.
//

import SwiftUI

enum GlideLinks {
    static let site = URL(string: "https://glide.d4mr.com")!
    static let privacy = URL(string: "https://glide.d4mr.com/privacy")!
    static let support = URL(string: "https://glide.d4mr.com/support")!
    static let source = URL(string: "https://github.com/d4mr/glide")!
}

struct AboutView: View {
    @Environment(\.dismiss) private var dismiss

    private var version: String {
        let info = Bundle.main.infoDictionary
        let short = info?["CFBundleShortVersionString"] as? String ?? ""
        let build = info?["CFBundleVersion"] as? String ?? ""
        return "\(short) (\(build))"
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Link("Get Glide for Mac", destination: GlideLinks.site)
                    Link("Help", destination: GlideLinks.support)
                    Link("Source code", destination: GlideLinks.source)
                    LabeledContent("Version", value: version)
                }
                Section {
                    Text("Glide collects nothing. What you type and touch goes straight to your Mac over your own network, encrypted. The last Mac you paired with and its code stay on this device.")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                    Link("Privacy policy", destination: GlideLinks.privacy)
                } header: {
                    Text("Privacy")
                }
                Section {
                    DisclosureGroup("Receptor") {
                        Text(Self.receptorLicense)
                            .font(.caption.monospaced())
                            .foregroundStyle(.secondary)
                    }
                } header: {
                    Text("Credits")
                } footer: {
                    Text("The trackpad’s dot field is inspired by Receptor. Glide itself is open source under the MIT license.")
                }
            }
            .scrollContentBackground(.hidden)
            .navigationTitle("Glide")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }

    private static let receptorLicense = """
    MIT License

    Copyright (c) 2026 Flew

    Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
    """
}

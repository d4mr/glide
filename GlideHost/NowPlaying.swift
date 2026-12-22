//
//  NowPlaying.swift
//  Glide (macOS host)
//
//  Reads what the Mac's own Now Playing control shows. The framework behind
//  it is private, and since macOS 15.4 it only answers Apple's own programs,
//  so a small script run by `osascript` asks on our behalf and prints a line
//  whenever the answer changes. If Apple closes that too, the script reports
//  nothing and phones fall back to a plain play/pause button.
//
//  Runs only while a phone has its Remote tab open.
//

import Foundation

@MainActor
final class NowPlayingReader {
    /// Nil when macOS won't say.
    private(set) var current: GlideNowPlaying?
    var onChange: ((GlideNowPlaying?) -> Void)?
    private var process: Process?

    func start() {
        guard process == nil else { return }
        let process = Process(), output = Pipe()
        process.executableURL = URL(fileURLWithPath: "/usr/bin/osascript")
        process.arguments = ["-l", "JavaScript", "-e", Self.script]
        process.standardOutput = output
        process.standardError = FileHandle.nullDevice
        process.standardInput = FileHandle.nullDevice
        do { try process.run() } catch {
            NSLog("Glide: can't read Now Playing: \(error)")
            return
        }
        self.process = process
        Task { [weak self] in
            do {
                for try await line in output.fileHandleForReading.bytes.lines {
                    guard let self, self.process === process else { return }
                    self.publish(Self.parse(line))
                }
            } catch {}
            // It ended without being asked to: macOS no longer answers.
            guard let self, self.process === process else { return }
            self.process = nil
            self.publish(nil)
        }
    }

    func stop() {
        process?.terminate()
        process = nil
        current = nil
    }

    private func publish(_ value: GlideNowPlaying?) {
        current = value
        onChange?(value)
    }

    nonisolated static func parse(_ line: String) -> GlideNowPlaying? {
        struct Report: Decodable { var known: Bool; var playing: Bool?; var title, artist, app: String? }
        guard let report = try? JSONDecoder().decode(Report.self, from: Data(line.utf8)),
              report.known, let playing = report.playing else { return nil }
        return GlideNowPlaying(playing: playing, title: report.title ?? "",
                               artist: report.artist ?? "", app: report.app ?? "")
    }

    /// Stops by itself when Glide is gone, since its parent changes.
    private static let script = """
    ObjC.import('Foundation')
    ObjC.bindFunction('getppid', ['int', []])
    $.NSBundle.bundleWithPath('/System/Library/PrivateFrameworks/MediaRemote.framework/').load
    const request = $.NSClassFromString('MRNowPlayingRequest')
    const out = $.NSFileHandle.fileHandleWithStandardOutput
    const text = v => { try { return v.isNil() ? '' : String(ObjC.unwrap(v)) } catch (e) { return '' } }
    const parent = $.getppid()
    let last
    while ($.getppid() === parent) {
      const now = { known: !request.isNil() }
      if (now.known) {
        try { now.playing = Boolean(request.localIsPlaying) } catch (e) { now.known = false }
        try { now.app = text(request.localNowPlayingPlayerPath.client.displayName) } catch (e) {}
        try {
          const info = request.localNowPlayingItem.nowPlayingInfo
          now.title = text(info.valueForKey('kMRMediaRemoteNowPlayingInfoTitle'))
          now.artist = text(info.valueForKey('kMRMediaRemoteNowPlayingInfoArtist'))
        } catch (e) {}
      }
      const line = JSON.stringify(now)
      if (line !== last) {
        last = line
        out.writeData($(line + '\\n').dataUsingEncoding($.NSUTF8StringEncoding))
      }
      $.NSThread.sleepForTimeInterval(0.3)
    }
    """
}

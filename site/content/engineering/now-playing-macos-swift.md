title: Read Now Playing on macOS 15.4 and later (MediaRemote fix)
h1: How to read what a Mac is playing since macOS 15.4 broke MediaRemote
description: Since macOS 15.4, MediaRemote only answers Apple’s own programs. Asking through osascript still works on macOS 27.3. Here’s the script, and how to fail gracefully.
updated: 2026-12-25
order: 6

Since macOS 15.4, the private MediaRemote framework only answers Apple’s own programs, so your app gets nothing back. `osascript` is one of Apple’s own programs, so a small JavaScript run through it can still ask. We checked this on macOS 27.3.

:::ask
:::

[Glide](/) uses it to show the song or film your Mac is playing on your iPhone.

## Try it in Terminal

:::code
```bash
osascript -l JavaScript -e "
ObjC.import('Foundation');
\$.NSBundle.bundleWithPath('/System/Library/PrivateFrameworks/MediaRemote.framework/').load;
const r = \$.NSClassFromString('MRNowPlayingRequest');
JSON.stringify({ found: !r.isNil(), playing: Boolean(r.localIsPlaying) })"
```
:::

With nothing playing, you’ll see `{"found":true,"playing":false}`.

## Get the title, artist and app

:::code
```js
const request = $.NSClassFromString('MRNowPlayingRequest')
const text = v => { try { return v.isNil() ? '' : String(ObjC.unwrap(v)) } catch { return '' } }

const app = text(request.localNowPlayingPlayerPath.client.displayName)
const info = request.localNowPlayingItem.nowPlayingInfo
const title = text(info.valueForKey('kMRMediaRemoteNowPlayingInfoTitle'))
const artist = text(info.valueForKey('kMRMediaRemoteNowPlayingInfoArtist'))
```
:::

Any of these can be missing, so wrap them. A browser tab may give a title and no artist.

## Use it from an app

Start `/usr/bin/osascript` once with `Process` and leave it running, rather than starting it for every question. Glide’s script checks about three times a second and prints a line of JSON only when something changes. The app reads those lines from a pipe.

:::poll
:::

- **Stop it when nobody is looking.** Glide runs it only while a phone has the Remote tab open.
- **Let it end by itself.** The script remembers its parent’s process ID with `getppid()` and quits when that changes, so a crash doesn’t leave it behind.
- **Expect it to stop working.** This is a private framework. If the script ends or finds nothing, Glide shows a plain play/pause button that works without knowing what’s on.

The whole thing is in [NowPlaying.swift](https://github.com/d4mr/glide/blob/main/GlideHost/NowPlaying.swift).

## Playing and pausing needs none of this

To press play, post the same event the keyboard’s media key makes. It’s an `NSEvent` of type `.systemDefined` with subtype 8 and one of these key codes. macOS sends it to whichever app is playing.

| Key | Code |
| --- | --- |
| Play/pause | 16 |
| Next | 17 |
| Previous | 18 |

## Questions

### Why does MRMediaRemoteGetNowPlayingInfo return nothing?

From macOS 15.4, MediaRemote ignores requests from programs that aren’t Apple’s. The call still exists, but your app gets no information.

### Is this allowed on the Mac App Store?

We wouldn’t count on it. It uses a private framework, and Apple’s review rules only allow public ones. Glide’s Mac app is distributed outside the Mac App Store.

### Is there a public API for this?

Not that we’ve found. `MPNowPlayingInfoCenter` is for telling the system what your own app is playing, not for reading other apps.

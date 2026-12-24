title: Pair an iPhone and a Mac with a code: TLS-PSK in Swift
h1: How to pair an iPhone and a Mac with a six-digit code (TLS-PSK in Swift)
description: Encrypt a local connection with a short code and no certificates, using pre-shared keys in Apple’s Network framework. Working Swift, and its limits.
updated: 2026-12-25
order: 5

Derive a 256-bit key from the code, give it to both devices as a TLS pre-shared key, and use a cipher suite with an ephemeral key exchange. A device without the code can’t finish the handshake. You need no certificates, no accounts and no server.

[Glide](/) pairs an iPhone with a Mac this way, for both its TCP and its UDP channel.

:::handshake
:::

## The code

:::code
```swift
import CryptoKit
import Foundation
import Network
import Security

func tlsOptions(code: String) -> NWProtocolTLS.Options {
    let options = NWProtocolTLS.Options()
    let key = HKDF<SHA256>.deriveKey(
        inputKeyMaterial: SymmetricKey(data: Data(code.utf8)),
        salt: Data("com.example.myapp.v1".utf8),
        info: Data("pairing".utf8),
        outputByteCount: 32)
    let secret = key.withUnsafeBytes { DispatchData(bytes: $0) }
    let identity = Data("myapp".utf8).withUnsafeBytes { DispatchData(bytes: $0) }

    let sec = options.securityProtocolOptions
    sec_protocol_options_add_pre_shared_key(sec, secret as __DispatchData, identity as __DispatchData)
    // TLS_ECDHE_PSK_WITH_CHACHA20_POLY1305_SHA256
    sec_protocol_options_append_tls_ciphersuite(sec, tls_ciphersuite_t(rawValue: 0xCCAC)!)
    sec_protocol_options_set_min_tls_protocol_version(sec, .TLSv12)
    return options
}

let parameters = NWParameters(tls: tlsOptions(code: "407193"), tcp: NWProtocolTCP.Options())
```
:::

Use the same parameters for the `NWListener` on the Mac and the `NWConnection` on the iPhone. For UDP, use `NWParameters(dtls:udp:)` and set the minimum version to `.DTLSv12`.

## Why the cipher suite matters

Many examples use a plain PSK suite. With those, anyone who records the traffic and later learns the code can decrypt all of it. A six-digit code is easy to try in full, so that’s a real risk.

`ECDHE_PSK` adds a fresh key exchange to every connection. A recording can’t be opened later, even with the code.

:::attacks
:::

## What a short code can’t do

Six digits is a million possibilities. That’s enough to stop a neighbour or a colleague from connecting by accident or by guessing a few times. It isn’t a strong password, and someone skilled who is on the same network and actively attacks it is a different matter.

So be sensible about it:

- Generate the code at random. Don’t let people choose it.
- Make it easy to replace. In Glide, a new code disconnects every phone.
- Limit wrong codes. Glide gives each device five, then one more every 30 seconds, with a second limit shared by everyone who hasn’t paired.
- Limit them on UDP too. When we tested ours, a wrong code failed at once over TLS, but over DTLS the Mac just went quiet, so there was no failure to count. Glide only opens its DTLS channel to a phone that’s already connected over TLS.
- If your app protects something valuable, use a proper password-authenticated key exchange, or swap long random keys during pairing and stop using the code.

## Questions

### Do I need certificates for TLS between two devices on a local network?

No. A pre-shared key authenticates both sides, so neither needs a certificate.

### Does TLS-PSK work with TLS 1.3 in Network framework?

Glide uses TLS 1.2 and DTLS 1.2, because the `ECDHE_PSK` suite above belongs to those versions. We haven’t shipped a TLS 1.3 version.

### Is Bonjour encrypted?

No. Bonjour only announces that a service exists, along with its name. Everything after that goes through the encrypted connection.

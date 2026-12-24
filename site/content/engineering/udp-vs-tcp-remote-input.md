title: UDP or TCP for remote mouse input? Use both
h1: UDP or TCP for remote mouse input? Why Glide uses both
description: Pointer movement goes over UDP because a late move is useless. Clicks and keys go over TCP because a lost one is a bug. Here’s the 7-byte wire format we settled on.
updated: 2026-12-25
order: 3

Send movement over UDP and everything else over TCP. If a movement packet is lost, the next one makes up for it, and waiting for a resend would only add lag. A lost click or key press is a bug, so those need a channel that always delivers, in order.

That’s how [Glide](/) carries an iPhone’s touches to a Mac. Both channels are encrypted.

## What goes wrong with TCP alone

TCP delivers bytes in order. When one packet is lost, everything behind it waits until the missing one is sent again. For a pointer that means it freezes, then jumps. On Wi-Fi, lost packets are ordinary.

With UDP, the packets behind the lost one are used as soon as they arrive. You lose one frame of movement, which you won’t notice.

## What goes wrong with UDP alone

Clicks, text and shortcuts can’t go missing, and they have to stay in order. You’d end up writing acknowledgements and resends yourself. TCP already does that.

## The awkward case: dragging

A drag starts with a button press, followed at once by movement. If the press goes over TCP and the movement over UDP, they can arrive in the wrong order, and the first part of the drag becomes plain pointer movement.

Glide sends button down and button up on both channels. The Mac applies whichever comes first and ignores the copy. So the press stays in step with the motion, and it still arrives if the UDP packet is lost.

## Keep the packet small

A move is seven bytes:

| Bytes | Field | Format |
| --- | --- | --- |
| 1 | Type | `01` for a move |
| 2 | Distance across | Signed 16-bit, in 1/16 point |
| 2 | Distance down | Signed 16-bit, in 1/16 point |
| 2 | Time the finger was sampled | 16-bit clock, in 1/4 ms |

A click is one byte. There’s no length field for these, because the type alone tells the Mac how many bytes to read. Types from `80` up carry a length, so an older app can skip a message it doesn’t know.

Three details turned out to matter:

- **Carry the rounding error forward.** Rounding each move to 1/16 point and forgetting the rest makes slow movement drift. Glide adds the remainder to the next move.
- **Send distance, not position.** The phone and the Mac’s screen have different shapes, and the real trackpad can move the pointer too.
- **Send the time.** Acceleration depends on finger speed. Arrival times on Wi-Fi are too uneven to work it out from, so each move says when it was sampled. The clock wraps about every 16 seconds, which is fine because only the gaps matter.

The full format is documented at the top of [GlideProtocol.swift](https://github.com/d4mr/glide/blob/main/Shared/GlideProtocol.swift).

## Settings worth changing

- On TCP, set `noDelay` so small writes aren’t held back to be batched.
- Turn on keepalive, so the Mac notices a phone that vanished. If it was dragging, let go of the button.
- Fall back to TCP for movement if the UDP channel can’t be opened. It’s worse, but it works.

## Questions

### Is UDP faster than TCP for mouse input?

On a perfect network they’re about the same. The difference shows when a packet is lost: TCP holds back everything after it, and UDP doesn’t.

### Can UDP be encrypted?

Yes, with DTLS, which is TLS for UDP. On Apple platforms the Network framework supports it through `NWParameters(dtls:udp:)`.

### How much data does a phone trackpad use?

Very little. Each touch sample is seven bytes plus network and encryption overhead, and nothing is sent while your fingers are still.

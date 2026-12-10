# EffectCraft Gotchas

Behavior that upstream does not document and that cost real debugging time. Each entry gives the symptom, the cause as far as it is known, and the fix. The common workflow is in [EffectCraft](effectcraft.md).

- **A new Null layer's anchor point defaults to `[50,50]`, not `[0,0]`.** Every layer parented to it is silently offset, more with each level of chaining, which breaks a hand-built joint rig. Zero it right after creating any null used as a joint or parent: `null.anchorPoint.setValue([0,0])`.
- **WebM VP9 alpha exports correctly, but ffmpeg's default decoder drops it.** `render --format webm --channels rgba` writes real per-pixel alpha (verified by reading decoded pixel values). A plain `ffmpeg -i file.webm ...` picks ffmpeg's native VP9 decoder, which reports the file as fully opaque, with no error. Decode with `-c:v libvpx-vp9` before concluding an alpha export is broken.
- **CC Particle World: animating `birthRate` down to 0 makes particles vanish early**, instead of letting the existing particles live out their `longevity` (root cause not isolated). To end a burst cleanly, fade the particle layer's `transform/opacity` instead.

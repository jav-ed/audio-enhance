# Decisions

The settled choices of this project, each with its reason and the options dropped. A decision changes only with a new reason, written here in the same change; the evidence behind each lives in `Investigation/`.

- [Natural](natural.md): the current voice chain, why rumble is cut before pause detection and how gentler compression compared with the earlier default.
- [Processing, safety and tooling policy](processing_Policy.md): the contracts the CLI keeps: a single file picks its mode by extension while folders need `audio` or `video`, `--denoise` or `--no-denoise` is required, hot float input is fitted rather than rejected, the high-pass only cuts rumble, outputs are mono and never overwrite, sources go only with `--delete-source`, one chain with `--fast` and `--target-lufs`, video audio at the source's codec and bit rate, the chain is for speech only and never for Quran recitation, and why the Python CLI went. Read it before changing what the CLI accepts, writes or deletes.
- [Noise model](noise_Model.md): why the chain moved from DeepFilterNet 3 to DPDFNet-8 with a per-recording tone match and a pause reducer, and dropped chain E's mud cut (2026-12-05, chosen by listening), the faster DPDFNet-2 option, what was tried and rejected, and what the switch cost. Read it before touching the denoiser or the stages around it.

# Convert and place

What happens to a generated PNG once it is approved, whether Codex saved it into your `Scratch/Images/Codex_<n>/Output/` folder or a person handed it back. All paths are relative to the repository root. The encoding rules behind the command (formats, flags, reshaping) are the `web-media` skill's; how an Astro page loads the file is the `astro` skill's.

## The common case

1. **Check the content again.** Open the PNG and look for faces, hands, a pretended real place, watermarks and anything the project's `Project_Manag/Docs/Brand/imagery_Brief_*.md` excludes. If something slipped through, have it made again; do not ship it.
2. **Check the aspect ratio** against the slot that shows it:

   ```bash
   identify -format "%w × %h  (ratio %[fx:w/h])\n" input.png
   ```

   A wrong shape is reshaped first (the `web-media` skill has the recipes) or made again.
3. **Convert** with one command. The WebP is a master the build encodes again, so it gets high quality:

   ```bash
   cwebp -q 90 -m 6 -mt -sharp_yuv -metadata none <input.png> -o <output.webp>
   ```

4. **Place it** under `src/Assets/Imgs/<page-or-feature>/<name>.webp`, never in the bare `src/Assets/Imgs/` folder, or beside a post in its `Post_Assets/<post-folder>/` when the project keeps post images there. The name describes what is visible, in the project's file naming (`empty_Reading_Room.webp`), never `0.webp`.
5. **Verify:** `bun run build`, then look at the page itself at the widths and themes it is shown in. The image alone looking right is not enough: crop, surrounding type and dark mode decide.

## One image per surface

Only the file that ships goes into the production folder. Some components load every `*.webp` in a folder, so a spare version there still ends up in the build. Keep other versions with their source PNGs in `Scratch/`.

## Numbered files from a person

A person usually hands back `0.png`, `1.png` and so on. Which goes where is your call:

1. Open each image.
2. Match its subject to the open prompt files in `Scratch/Img_Prompts/`; each names its surface and output file.
3. If two files fit one surface, ask which one ships; do not choose for the person.
4. When nothing matches, ask. A wrong placement costs a regeneration; a question costs nothing.

## Size after conversion

```bash
stat -c "%n  %s bytes" output.webp
```

For a source about 1600 px wide at `-q 90`: simple compositions 80 to 200 KB, detailed scenes 200 to 400 KB. Above 600 KB, look again: re-encode at `-q 85` or accept it knowingly.

## Keep the source

Keep the PNG: a later correction starts from the original, not from a re-encoded WebP. Codex's sources already sit in your Codex folder. A person's delivery goes into `Scratch/Images/Delivered_<date>/` rather than staying in a downloads folder that the next delivery reuses.

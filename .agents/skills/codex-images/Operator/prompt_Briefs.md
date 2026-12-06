# Prompts for a person

The second way to make an image: the agent writes copy-paste prompts and a person runs them in their own image tool, then hands the PNGs back. Use it when Codex is not available or the user wants to generate the images themselves. When Codex is available, the common case in SKILL.md is shorter and needs no one in between.

The content rules in SKILL.md and the project's `Project_Manag/Docs/Brand/imagery_Brief_*.md` apply here exactly as they do for Codex. Once the files come back, [Convert and place](../Placement/convert_And_Place.md) takes over.

## The prompt file

Write one Markdown file per surface into `Scratch/Img_Prompts/` (relative to the repository root), named in the project's file naming, generic role first: `blog_Cover_Self_Hosted_Mail.md`, `page_Hero_Contact.md`. Keep the reasoning outside the prompt blocks, so the person copies only the prompt.

````markdown
# Image prompts: <page or surface>

## Surface

- Consumer: `<component or content file that shows the image>`
- Output file: `<where the WebP will live, e.g. src/Assets/Imgs/<page>/<name>.webp>`
- Intended use: `<blog cover / inline image / page hero / ...>`
- Aspect ratio: `<16:9 / 4:3 / ...>`
- Target size: `<W × H; ask for a source at least 1.5 times larger>`
- Rationale: `<one sentence for the person, not part of the prompt>`

## Prompt: <short label>

```text
<the prompt body to copy>
```
````

## What every prompt body holds

- **The subject**, framed clearly: what is in the picture, from where it is seen, what is left out. "An empty reading room in morning light." "A wooden desk with a closed laptop and a cup of tea, no people."
- **The aspect ratio**, stated in the prompt itself; why that ratio was chosen goes into the surface notes.
- **The safety clause**, in every prompt, whatever the tool:

```text
No people, no animals, no faces, no hands, no human or animal figures with visible features. Subject must be non-living or fully faceless.
```

Loosen the clause only where the project's imagery brief explicitly allows faceless figures, and then keep "no faces, no hands".

## Choosing the aspect ratio

Know the surface before writing the prompt.

- **Blog covers** follow the project's cover contract; in the `astro-blog` skill's post covers page that is one `16:9` source, also cropped into a smaller slot, so ask for a crop-safe composition with the subject away from the edges.
- **Inline images in a post:** `4:3` reads well in a prose column; use another shape when the content needs it.
- **Anything else:** look at the consumer. A wrapper with a fixed aspect and `object-cover` crops to that slot, so generate for it. An image with `w-full h-auto` keeps its own shape, so choose what serves the content.

## Before handing it over

- Every prompt body has the subject, the aspect ratio and the safety clause.
- The surface notes name the consumer, the output file and the target size.

## Example

````markdown
# Image prompts: self-hosted mail post cover

## Surface

- Consumer: `src/Content/<collection>/en/0007_Self_Hosted_Mail.mdx`
- Output file: `src/Content/<collection>/Post_Assets/0007_Self_Hosted_Mail/cover.webp`
- Intended use: blog cover, also the index thumbnail
- Aspect ratio: `16:9`
- Target size: 1920 × 1080 (source at least 2880 × 1620)
- Rationale: covers have one 16:9 source that the index crops smaller.

## Prompt: Letters on a desk

```text
16:9 landscape image. A calm still life of sealed paper letters and a brass letter opener on a dark wooden desk, soft evening light from the side. Quiet, editorial, realistic. Crop-safe composition with the objects away from the edges. No people, no animals, no faces, no hands, no human or animal figures with visible features. Subject must be non-living or fully faceless.
```
````

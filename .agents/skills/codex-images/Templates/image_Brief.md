# Image brief template

The `brief.md` an agent writes before starting or resuming Codex (see the common case in SKILL.md): into `Scratch/Images/Codex_<n>/` for the first topic, into `Scratch/Images/Codex_<n>/<Topic>/` for each further one. Copy the block below, fill in the angle brackets, and delete what the job does not need. A small job can be five lines; the length follows what Codex has to know.

Codex reads the first brief with no other context, so that one must say everything: where to save, which ratio, which rules. Write the content rules out even when Codex could find them itself; a rule that is only implied gets dropped. A brief for a further topic in the same session only names what is new and says that the earlier rules still hold.

````markdown
# Image brief: <short name of the job>

This brief is for you, Codex. Read the project's docs first, the way its `AGENTS.md` tells you (the `doc-start` skill and `Project_Manag/Docs/doc_Start.md`), and follow the project's own image rules where they apply. All paths are relative to the repository root. Save everything into `<folder>/Output/`.

## The goal

<Where the images go and what they must do there: the page, the reader, the feeling. Two or three sentences. This is what lets Codex judge and propose, so do not skip it.>

## Rules for every image

- <The content rules that apply, written out, e.g.: People are faceless: no face of any living creature, in any style, also not in the background, blurred or as a silhouette.>
- <The rest of the content rules in SKILL.md and the project's own `imagery_Brief_*.md`, written out, e.g. no hands, no text in the image, no logos.>
- Highest quality. If you cannot reach the size asked for, deliver the largest you can and say so in your reply.

## Reference images (optional)

- `<path>`: <what to take from it: style, palette, light, framing; and what not to copy>.

## First: your own ideas (optional)

Before you make what I ask for below, think about the goal yourself and make <two> images of your own choice that you believe would serve it best, as different from each other and from my request as you find useful. Save them as `idea_1.png`, `idea_2.png`, <ratio>.

## Image 1: <short name>

- Subject: <what is in the picture, from where it is seen, what is left out>.
- Aspect ratio: <e.g. 16:9>.
- Size needed: <e.g. at least 1920×1080>.
- Save as: `<file_Name>.png`.

## Image 2: <short name>

<Same fields.>

## When you are done

Reply with one line per saved image: its path, its pixel size, anything you could not do as asked, and for your own ideas one sentence on what each is and why you chose it.
````

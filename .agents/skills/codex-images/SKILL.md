---
name: codex-images
description: Makes AI-generated images for a project under one set of content rules, by driving the Codex CLI from the terminal through brief files and a resumable session, or by writing copy-paste prompts when a person generates them, and then converts the delivered PNGs to WebP and places them. Use when a page needs a new AI-generated image, when continuing an earlier Codex image session, when briefing a person to generate one, or when delivered PNGs must be converted and placed in a project.
---

# codex-images

Codex (the `codex` CLI) can generate images with its built-in image tool, and it is a capable agent besides. This skill is the whole path of an AI-generated image: the content rules every image meets, making it, and bringing it into the project. The common case hands the job to Codex without a person in between. The agent writes a brief into its own folder under `Scratch/Images/` and starts Codex on it. It stores the session ID, checks the saved files, and resumes the same session for corrections or the next topic. A resumed session already knows the project, the rules and the images so far, so a follow-up can be one sentence.

Treat Codex as a colleague, not a printer. Give it the goal and what the images must do, not only a subject list, and ask for its own ideas when variety helps (see [Codex's own ideas](#codexs-own-ideas)).

## Content rules for every image

These are a floor; they hold whoever makes the image, Codex or a person, and they are checked again on every delivered file.

- **No face of any living creature,** in any style: foreground, background, blurred or as a silhouette.
- **No hands or fingers,** even on a faceless figure.
- **No photo-like real people:** no invented staff, customers, patients or before-and-after pictures.
- **No pretended real place:** never present a picture as the project's own room, building or premises.
- **Allowed when faceless:** objects, plants, architecture, empty rooms, landscapes, textures, abstract patterns, shadows, back-turned figures and figures cropped above the shoulders. The style is free (photographic, illustrated, abstract); the visible face is the line.

**The project's own rules win.** A project keeps its image rules (look, palette, light, subjects, rules of its field) in `Project_Manag/Docs/Brand/imagery_Brief_*.md`, relative to the repository root. Read every such file before writing a brief or accepting a delivered image: what it says wins, and the floor above applies where it is silent. No such file means the floor above is all there is. Where the image goes and what it is for comes from the project's docs, found through its `Project_Manag/Docs/doc_Start.md`.

## Your folder

Every agent claims one numbered folder, `Scratch/Images/Codex_<n>/`, so two agents talking to Codex never mix their files. It is the channel between you and Codex: briefs, references, answers and outputs all live there. Inside it, give each topic its own subfolder when you work on more than one. One topic needs no subfolder.

```
Scratch/Images/Codex_2/
├── session_Id.txt          # the session all topics below share
├── brief.md                # first topic: brief, runs, output at the top
├── run_1.jsonl
├── Output/
└── Contact/                # a further topic: its own brief, runs and output
    ├── brief.md
    ├── run_1.jsonl
    └── Output/
```

A topic that should run at the same time as another, or that has nothing in common with the first, gets its own session. Its `session_Id.txt` then lives in its own subfolder. Never resume one session from two runs at once.

## The common case

All paths and commands are relative to the repository root, and every command runs from there: a resumed session is only found from the folder it started in.

**1. Claim your folder.** Take the next free number. `mkdir` without `-p` fails if another agent took that number first, so the loop moves on to the next one.

```bash
n=1; until mkdir -p Scratch/Images && mkdir Scratch/Images/Codex_$n 2>/dev/null; do n=$((n+1)); done; mkdir Scratch/Images/Codex_$n/Output; echo Scratch/Images/Codex_$n
```

**2. Write the brief** to `brief.md` from the [Image brief template](Templates/image_Brief.md). Say the goal, the rules that apply (for example faceless people), and per image the subject, aspect ratio, size and output file. References and length are your call: add a reference image when a look must be matched, leave it out when it would only narrow Codex's ideas. A small job can be a few lines.

**3. Start Codex** on the brief. A run takes about two to five minutes, longer than many tool timeouts: start it in the background, or give the command a timeout of ten minutes.

```bash
d=Scratch/Images/Codex_<n>
codex exec -m gpt-6.1-sol -c model_reasoning_effort="high" --dangerously-bypass-approvals-and-sandbox -C "$PWD" --json -o $d/last_Message.md "Read $d/brief.md and do what it asks." < /dev/null > $d/run_1.jsonl 2> $d/run_1.err
```

- `-m gpt-6.1-sol -c model_reasoning_effort="high"` is always passed, also on `resume`. Codex is only a helpful colleague on its strongest model, and `high` is the effort for image work: `xhigh` makes a run take much longer for pictures that are no better. Never go below `high`; use `xhigh` only when the user asks for it. The user's `~/.codex/config.toml` may already set both, but name them in the command so a changed default cannot lower them. To check what a run used, see [Codex CLI facts](Codex/cli_Facts.md).

- `--dangerously-bypass-approvals-and-sandbox` is always passed: Codex must never stop to ask for a permission, since nobody is there to answer.
- `< /dev/null` is required: without it Codex waits for more input and the run never ends.
- `--json` writes the events, including the session ID; `-o` saves Codex's final reply.

**4. Store the session ID** at once, beside the brief. Every later step reads it from this file; nobody should have to search for it again.

```bash
jq -r 'select(.type=="thread.started").thread_id' $d/run_1.jsonl > $d/session_Id.txt
```

**5. Check every image yourself.** Open each file in `Output/` and compare it with the brief: subject, style, ratio, and the content rules. `file $d/Output/*` shows the pixel sizes. `last_Message.md` holds Codex's reply; `run_1.err` explains a non-zero exit.

**6. Resume** for corrections, more images or the next topic, numbering the runs on (`run_2.jsonl`). Keep the earlier output: ask for a new file name.

```bash
codex exec resume -m gpt-6.1-sol -c model_reasoning_effort="high" --dangerously-bypass-approvals-and-sandbox --json -o $d/last_Message.md "$(cat $d/session_Id.txt)" "<message>" < /dev/null > $d/run_2.jsonl 2> $d/run_2.err
```

**7. Bring the approved images into the project:** convert each PNG to WebP and place it as [Convert and place](Placement/convert_And_Place.md) says. Codex's PNGs stay in your folder as the source.

## Message or file

Both ways reach the same session; choose by what you send.

- **A message in the resume command** for anything short: a correction, one more image, a question. Name exactly what is wrong and what stays ("the boy on the left has no clear body; make him sit upright, keep everything else, save as `family_Reading_Home_2.png`"). In testing this changed only what was named.
- **A file in your folder** for anything with structure: a new topic, several images, rules, references. Write `<Topic>/brief.md` (or `brief_2.md`) and send only "New topic: read `<path>` and do what it asks." A file also stays readable afterwards, for you and for the user.

Codex can write files back the same way. Ask it to put a longer answer, such as a list of ideas or a question it has, into a file in the folder.

## Codex's own ideas

Codex can propose images, not only draw them. When variety or a fresh angle helps, add a section to the brief that gives it the goal and asks for a few images of its own choice before the ones you ask for, each with one sentence on why. Making its own first keeps your request from steering its ideas; asking after works too. In testing, the own ideas were usable and different from the request (an open envelope and two cups of tea for a contact page). This is an option, not a step: skip it when the images are fully decided.

When a person will choose among the results, ask for two or three clearly different versions of each image (another angle, distance or instant), saved under numbered names, and show them side by side. One output per image leaves nothing to choose from.

## Size and quality

Ask for the aspect ratio and the size the page needs, and say highest quality. Codex's built-in image tool has no size or quality setting, so it may deliver less (1254×1254 square, 1672×941 for 16:9, 1024×1536 for 2:3 in testing). That is accepted: say what is needed, take what comes, and report the delivered size. Codex's other route allows larger sizes but needs an API key and is billed per image; use it only when the user asks.

## Gotchas found in testing

- **A run that never ends** is waiting on stdin: `< /dev/null` is missing.
- **A run cut off after two minutes** was killed by the calling tool's timeout, not by Codex. Run it in the background or with a longer timeout.
- **`resume` cannot find the session** when it runs from another folder: it has no `-C` and only lists sessions started in the current folder. Run it from the repository root.
- **Codex does not overwrite files.** It copies with no-clobber, so asking to save under an existing name can fail or leave the old image. Use a new name per version.
- **A long session gets expensive.** Each turn resends the whole conversation, images included: the input grew from about 170,000 tokens on the first run to about 1.5 million on the fourth, mostly cached. Keep related topics in one session for a shared style; start a new session for unrelated work.
- **`-o` is overwritten each run.** The reply of each run stays in its `run_<k>.jsonl`, or give `-o` a per-run name when you want to keep every reply.

## Navigation

- [Prompts for a person](Operator/prompt_Briefs.md): the other way to make an image, when Codex is not available or the user wants to generate it in their own tool. How to write a copy-paste prompt file in `Scratch/Img_Prompts/` with the surface notes, the aspect-ratio judgement, the safety clause every prompt carries and a worked example. Read it only for that route; the Codex brief is in the template below.
- [Convert and place](Placement/convert_And_Place.md): what happens to a delivered PNG, from Codex or a person: matching numbered files to their surface, checking the aspect ratio, the one `cwebp` command, the folder and naming rules under `src/Assets/Imgs/`, size budgets, keeping the source PNG, and the checks before calling it done (content rules again, build, a look on the page). Read it once an image is approved and goes into the project.

- [Image brief template](Templates/image_Brief.md): the `brief.md` to copy into a new Codex folder or topic subfolder, with the goal, the rule lines, optional references, the optional own-ideas section, the fields per image and the reply Codex should give. Read it before writing a first brief.
- [Codex CLI facts](Codex/cli_Facts.md): further facts from testing the CLI: where Codex keeps every generated image (`~/.codex/generated_images/<session-id>/`), the JSON event lines, `--last` and `--all`, finding a lost session, `fork`, attaching an image with `-i`, and what to do when a run fails or saves nothing. Read it when a step of the common case does not behave as written, or for options beyond it.

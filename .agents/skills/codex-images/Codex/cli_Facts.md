# Codex CLI facts

What testing the `codex` CLI (version 0.167) showed beyond the common case in SKILL.md. Read it when a step there does not behave as written, or when you need an option it does not use. For the full option list, run `codex exec --help` and `codex exec resume --help`.

## Where the images are

- Codex first saves every generated image to `~/.codex/generated_images/<session-id>/` under a generated name (`exec-<uuid>.png`), then copies it to the path the brief names. If a run ends and `Output/` is empty, look there before running again: the image may exist and only the copy failed.
- The built-in tool returns PNG; the sizes it delivers are in SKILL.md under "Size and quality".
- Codex's image skill also knows a CLI route with explicit sizes (up to 3840 px on the long edge) and quality levels. It needs `OPENAI_API_KEY` and is billed per image, so use it only when the user asks.

## Sessions

- A session ID is a UUID. With `--json` the first line is `{"type":"thread.started","thread_id":"<id>"}`; `turn.completed` carries the token usage; each `item.completed` is a message or a shell command Codex ran.
- `codex exec resume <id> "<prompt>"` continues the session with everything it knew. It has no `-C` option and filters sessions by the current folder, so run it from the folder the session started in (the repository root). `--all` drops that filter.
- `codex exec resume --last "<prompt>"` takes the newest session from this folder. Avoid it when another agent may also have started one: use the saved ID.
- Lost the ID? Every session is stored as `~/.codex/sessions/<yyyy>/<mm>/<dd>/rollout-<time>-<id>.jsonl`. Search those files for the brief's path to find which one it was.
- `codex exec fork <id>` starts a new session from a copy of an old one, useful to try a different direction without changing the original.
- `codex archive <id>` hides a finished session; `codex delete <id>` removes it for good and is not needed for normal work.

## Other options

- `-i <file>` attaches an image to the prompt (also on `resume`). Naming the path in the brief works as well, since Codex can open images itself.
- `-m <model>` picks the model and `-c model_reasoning_effort="<level>"` the effort. Image work always passes `-m gpt-6.1-sol -c model_reasoning_effort="high"` (SKILL.md, step 3). To see what a run really used: `grep -o '"model":"[^"]*"\|"reasoning_effort":"[^"]*"' ~/.codex/sessions/<yyyy>/<mm>/<dd>/rollout-*<session-id>.jsonl | sort | uniq -c`.
- `--ephemeral` saves no session, so the job cannot be resumed. Do not use it for image work.

## When a run goes wrong

The common gotchas (a run that never ends, a timeout, a session not found, no overwrite, cost) are in SKILL.md. Beyond those:

- **Non-zero exit:** read `run_<k>.err`. A login problem shows there; the user has to run `codex login` themselves.
- **Output folder empty after exit 0:** look in `~/.codex/generated_images/<session-id>/` (above) and copy the file yourself, or resume and ask Codex to save it.
- **It asks a question instead of working:** the brief left something open. Answer it in a resume and add the missing field to the brief next time.

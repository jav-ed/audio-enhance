---
name: web-dev
description: "Our own layer over the upstream web development skills, starting with playwright-cli: where its run output belongs and the gaps it leaves on these machines, such as driving the owner's signed-in Brave. Use when a task drives a browser with playwright-cli, needs the owner's own Brave, or finds the playwright-cli binary or skill outdated."
---

# web-dev

Some web skills come from upstream and are never edited, so an update cannot erase anything. What we add to them lives here: how we use them on these machines, and the gaps they leave.

## Using playwright-cli

`playwright-cli` drives a browser from the shell: open, click, fill, read, screenshot. The `playwright-cli` skill is its command reference; load it for any browser task.

Its run output is never part of a repository or a skill. It writes page snapshots (`page-*.yml`), console logs and traces to `.playwright-cli/` in the folder it runs from, so run it from the project root, where `.playwright*` is gitignored, and send screenshots to `Scratch/Screenshots/`. Never run it from inside a skill folder: the snapshots would then sit in the skill and travel with it to every repository.

- [The owner's own Brave](Playwright/owner_Brave.md): a task needs the owner's signed-in browser (a site behind his login, a download only his session gets). The upstream skill only knows Chrome and Edge, so attaching fails until Brave's path is set. The page compares the two ways in in one table (his running Brave through the Playwright extension, whose token a script reads from his Brave so he is not needed, or a saved sign-in file), says which to choose, gives their verified limits, and holds the rules for his token and sign-ins.
- [Saved sign-in file](Playwright/saved_Session.md): a task needs a signed-in site without a token or a window on his screen, or a login wall or a 403 shows up in a headless run. Where the file lives (`Scratch/Profile/auth.json`, never tracked), the export from his live Brave with one `state-save`, trimming it to the needed sites, loading it headless with the ready user-agent config, cookie expiry, the restart fallback and the age encryption for a server.

## When playwright-cli is outdated

A newer npm release, new commits upstream, or a command the skill does not know: the binary and the skill are updated in the skill vault, never in a project, since the next sync would overwrite a project's copy. The vault's own docs hold the steps, under `Project_Manag/Docs/Setup/External_Skills/Playwright_Cli/` (the vault's path is in `~/.config/skillmirror/vault`).

# EffectCraft

Motion graphics and compositing, driven headlessly through `effectcraft-cli`. It is the craft tool used most so far. Installing and the general discovery commands are in `SKILL.md`. This page covers the common case: build a project from a script, apply effects, render.

## Scripting and rendering

- Script with an After-Effects-style object model: `effectcraft-cli script file.jsx --save-as project.ecproj`, using `app.project`, `comp.layers.addShape/addSolid/addText(...)` and `layer.position/.opacity.setValuesAtTimes([...], [...])`.
- Render with `effectcraft-cli render --project p.ecproj --comp <Name> --out out.mp4 --format ...`. Pass the comp's actual name, not `-`: a project built headlessly has no active comp.
- Built-in effects: `app.run("effect.apply", {layer, effect: "<Display Name>"})`. Read the exact parameter paths with `effectcraft-cli props <comp> <layer>` instead of guessing them, and set them with `app.run("prop.set", {layer, path: "effects/#1/<param>", value})`.
- Effect catalog with every parameter's default, minimum and maximum: `effectcraft-cli --empty exec effect.list --params '{"filter": "particle"}'`.
- Engine-command registry, the same ids scripts use: `effectcraft-cli commands --filter <text>`.

## More

- [Gotchas](gotchas.md): behavior that is not documented upstream and cost real debugging time: a Null layer's anchor point that offsets every child, WebM alpha that ffmpeg's default decoder hides, and CC Particle World particles vanishing early when `birthRate` reaches 0. Read it before building a rig with nulls, exporting with alpha, or ending a particle burst.

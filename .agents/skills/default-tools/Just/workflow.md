# Just Workflow

Use Just as the public command interface for local development, validation, builds, and operator workflows. Mise can continue to own tool installation and version selection; do not remove or replace that role without explicit review.

## File tree

```text
repo-root/
  justfile                 # small command index and default help recipe
  Code/Just/
    quality.just           # formatting, tests, linting, complete local gate
    build.just             # builds and clean release checks
    development.just       # local servers and disposable dependencies
    deployment.just        # only when this repository owns deployment
```

Create only the purpose files the repository needs. Keep a small command surface in the root file when splitting would add trivial forwarding layers.

## Root index

```just
set shell := ["bash", "-euo", "pipefail", "-c"]

# Keep the root readable as the operator command map grows.
import 'Code/Just/quality.just'
import 'Code/Just/build.just'

default: help

[doc('List every project command with its description and command group.')]
[group('help')]
help:
    @just --list --list-heading 'Available project commands:\n'
```

## Recipe rules

- Add `[doc(...)]` and `[group(...)]` to every public recipe.
- Comment non-obvious safety, ownership, and architecture decisions directly above the affected recipe or command.
- Make one recipe own the complete local gate, normally `just verify`. CI should call that same recipe.
- Keep building separate from deployment. A release recipe should reject dirty source and verify artifact provenance when the build system supports it.
- Use shebang recipes with `set -euo pipefail` for multi-step Bash logic.
- Reject missing, malformed, relative, unsupported, or contradictory input with a descriptive non-zero error.
- Pin transient `go run`, `bunx`, or similar module invocations to reviewed versions instead of resolving `latest` during the gate.
- Let Just invoke the tools selected by the repository's existing tool/version setup, including Mise where configured.
- Do not make a production daemon run through Just. systemd or the owning runtime must execute the real binary directly.

## Adding Just alongside Mise

1. Inventory the existing commands, `mise.toml` tasks, and documentation references.
2. Expose the repository command interface through the root `justfile` and purpose-shaped `Code/Just/` files when needed.
3. Keep Mise's tool and version configuration intact unless the user separately approves changing it.
4. Run `just --list`, the complete local gate, and deliberate failure cases.

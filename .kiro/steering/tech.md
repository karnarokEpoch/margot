---
inclusion: auto
description: >
  Runtime, toolchain, validation commands, technical constraints, and release workflow
  for margot.
---

<!-- markdownlint-disable-file MD041 -->

# Technology Context

## Runtime and stack

- Python 3.12 or newer; dependencies and virtual environments are managed with `uv`.
- Typer provides the CLI, Rich provides terminal rendering, dynaconf supplies layered configuration, oras-py performs
  OCI registry operations, and LinkML validates Margo application descriptions.
- Use `uv sync` for setup and invoke project tools through `uv run` or Make targets.

### Design choices

**Typer over raw Click:** Type annotations become CLI args automatically, keeping code minimal. Rich output integration
is first-class.

**dynaconf over custom config parser:** Supports `settings.toml` + `settings.local.toml` + env vars (`MARGOT_` prefix) +
CLI flags with priority layering, no bespoke code needed.

**oras-py over ORAS CLI subprocess:** The official Python SDK from the ORAS project (CNCF sandbox). Actively maintained,
programmatic control of credential lifecycle, and no external binary dependency.

## Standard checks

- `make test` — pytest with the required coverage threshold.
- `make lint` — Ruff checks for `src/` and `tests/` without auto-fixing.
- `make check` — lint followed by tests.
- `make docs-check` — strict MkDocs build after public documentation changes.

## Example projects

- `docs/_examples/` contains complete, ready-to-run Margo projects: `minimal`, `basic-quadlet`,
  `image-search-replace`, and `full`. They are the canonical source files included by the snippets in
  `docs/examples/`; edit these files rather than duplicating their content in Markdown.
- Run them without writing build output into the repository:
  - `margot verify --project-dir docs/_examples/minimal`
  - `margot describe --project-dir docs/_examples/full`
  - `margot build --project-dir docs/_examples/minimal --build-dir /tmp/margot-minimal`
- Use a different `--build-dir` per example. `make docs-check` verifies that all snippet includes resolve.

## Technical constraints

Use the layered dependency direction defined in `structure.md`. OCI operations go through oras-py, not an ORAS CLI
subprocess. Build and push validate tags before work begins; artifact type belongs in OCI metadata, not tag suffixes.
Registry calls perform the credential-expiry check first.

Detailed implementation conventions belong to `code-conventions.md`, display safety to `rich-rendering.md`, OCI
media-type values to `oci-media-types.md`, and documentation rules to `documentation.md`.

## Release workflow

Versioning comes from git tags through Hatch VCS. Release changes use a `release/<version>` branch and PR; merging it to
`main` triggers the release workflow to create the tag, build artifacts, generate notes, and publish the GitHub release.
A manual run of that workflow on `main` releases an already-tagged commit instead (e.g. promoting `0.12.1-rc0` to
`0.12.1`).
Do not create or push release tags manually. `CONTRIBUTING.md` owns the complete process.

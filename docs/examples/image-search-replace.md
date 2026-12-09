# Image search-and-replace — Compose

A `compose` component whose `compose.yaml` is runnable locally as-is against a dev-local image.
`margot build` swaps that dev-local reference for the target registry image — no manual editing,
no drift between what you run locally and what gets pushed.

## Project tree

```tree
myapp-compose/
├── Containerfile
├── margo.yaml
├── margo/
│   └── app.yaml.jinja
└── compose/
    └── compose.yaml
```

The `bash` tabs below create `myapp-compose/` under your current directory. Run each tab from the same parent directory.
The canonical project files live in `docs/_examples/image-search-replace/` in the repository.

<!-- markdownlint-disable MD046 -->

## Containerfile

=== "Raw file"

    ```dockerfile
    --8<-- "_examples/image-search-replace/Containerfile:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p myapp-compose
    cat > myapp-compose/Containerfile <<'EOF'
    --8<-- "_examples/image-search-replace/Containerfile:1:-2"
    EOF
    ```

## Before: run it locally

Create the files in the `bash` tabs below, then build the dev-local image and run the stack exactly as checked in:

```bash
cd myapp-compose
podman build -t localhost/myapp:dev .
docker compose -f compose/compose.yaml up
```

## compose/compose.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/image-search-replace/compose/compose.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p myapp-compose/compose
    cat > myapp-compose/compose/compose.yaml <<'EOF'
    --8<-- "_examples/image-search-replace/compose/compose.yaml:1:-2"
    EOF
    ```

`localhost/myapp:dev` is a literal, runnable image reference — not a placeholder. This is the contract:
source files under `compose/` must work locally without any margot involvement.

## margo/app.yaml.jinja

=== "Raw file"

    ```yaml+jinja
    --8<-- "_examples/image-search-replace/margo/app.yaml.jinja:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p myapp-compose/margo
    cat > myapp-compose/margo/app.yaml.jinja <<'EOF'
    --8<-- "_examples/image-search-replace/margo/app.yaml.jinja:1:-2"
    EOF
    ```

## margo.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/image-search-replace/margo.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p myapp-compose
    cat > myapp-compose/margo.yaml <<'EOF'
    --8<-- "_examples/image-search-replace/margo.yaml:1:-2"
    EOF
    ```

<!-- markdownlint-enable MD046 -->

- `search` — the literal string as it appears in `compose/compose.yaml`.
- `replace` — a Jinja2 template rendered from the same [template context](../templating.md#template-context-reference)
    used for `app.yaml.jinja`. `{{ manifest.appVersion }}` resolves to `2.3.1`.

Because `replace` is a template rather than a static string, bumping `appVersion` in `margo.yaml`
is the *only* edit needed to point every artifact at the new image tag — the `image` block itself
never needs to change.

## Build

```bash
cd myapp-compose
margot build
```

margot copies `compose/` to a temp dir, substitutes manifest placeholders, renders and applies the
`image` search-and-replace, and writes the tarball to `.dist/`:

```text
.dist/
├── 1.0.0/
│   └── margo/
│       └── app.yaml
└── 1.0.0_compose/
    └── myapp-1.0.0_compose.tgz
```

## After: what's inside `.dist`

The archived `compose.yaml` inside `myapp-1.0.0_compose.tgz` — note `localhost/myapp:dev` is gone:

```yaml
services:
  myapp:
    image: public.ecr.aws/g2n4p2m7/myapp:2.3.1
    ports:
      - "8080:8080"
```

The source file on disk (`compose/compose.yaml`) is untouched — the substitution happens only in
the temp copy that gets packaged. Your local dev loop (`podman build` + `docker compose up`
against `localhost/myapp:dev`) keeps working after `margot build` runs.

## Push

`margot push` reads the same `.dist/` layout `margot build` produced — no separate step needed:

```bash
cd myapp-compose
margot push
```

This pushes two OCI artifacts at `public.ecr.aws/g2n4p2m7/margo`:

| Tag             | Artifact type                                      |
| --------------- | -------------------------------------------------- |
| `1.0.0`         | `application/vnd.margo.app.v1+json`                |
| `1.0.0_compose` | `application/vnd.org.margo.component.compose+json` |

## Bumping the version — no `image` edits needed

Release `2.0.0` of the deployed application requires touching only `appVersion`:

```yaml
appVersion: "2.4.0"
```

Re-running `margot build` renders `replace` again with the new context — the packaged
`compose.yaml` now points at `public.ecr.aws/g2n4p2m7/myapp:2.4.0`. The `image.search` /
`image.replace` block in `margo.yaml` is unchanged.

## Per-variant override

If the component declares `variants`, a variant's `image` block **fully replaces** the
component-level one — it does not merge:

```yaml
compose:
  version: 1.0.0+compose
  image:
    search: "localhost/myapp:dev"
    replace: "public.ecr.aws/g2n4p2m7/myapp:{{ manifest.appVersion }}"
  variants:
    - name: default             # inherits the block above
    - name: addon-mosquitto
      image:                     # replaces it entirely for this variant
        search: "localhost/mosquitto:dev"
        replace: "public.ecr.aws/g2n4p2m7/mosquitto:{{ manifest.appVersion }}"
```

Building `--variant addon-mosquitto` searches `compose/addon-mosquitto/` for `localhost/mosquitto:dev`
only — the `localhost/myapp:dev` search from the component level does not apply to that variant.

!!! note
    An unmatched `search` string (declared but not found in any source file) produces a warning,
    not a build failure — the same posture as other unresolved placeholders. An undefined Jinja
    variable in `replace`, however, is a hard error at build time.

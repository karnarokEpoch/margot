# Basic — Quadlet deployment

An nginx application with a `margo` component (application descriptor) and a single `quadlet` deployment component.
No variants — flat layout.

## Project tree

```tree
nginx-quadlet/
├── margo.yaml
├── margo/
│   └── app.yaml.jinja
└── quadlet/
    └── nginx.container
```

The `bash` tabs below create `nginx-quadlet/` under your current directory. Run each tab from the same parent directory.
The canonical project files live in `docs/_examples/basic-quadlet/` in the repository.

<!-- markdownlint-disable MD046 -->

## margo.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/basic-quadlet/margo.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p nginx-quadlet
    cat > nginx-quadlet/margo.yaml <<'EOF'
    --8<-- "_examples/basic-quadlet/margo.yaml:1:-2"
    EOF
    ```

No `variants` — the `quadlet/` directory is built as a single artifact. The `+quadlet` build metadata suffix
prevents tag collision with the margo artifact (which uses the root `version` as its tag).

!!! warning
    The `+` character is not valid in OCI tags. margot automatically converts `+` to `_` when pushing, so
    `1.0.0+quadlet` becomes OCI tag `1.0.0_quadlet`. Write versions with `+` in `margo.yaml` — the conversion is
    handled transparently.

## app.yaml.jinja

=== "Raw file"

    ```yaml+jinja
    --8<-- "_examples/basic-quadlet/margo/app.yaml.jinja:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p nginx-quadlet/margo
    cat > nginx-quadlet/margo/app.yaml.jinja <<'EOF'
    --8<-- "_examples/basic-quadlet/margo/app.yaml.jinja:1:-2"
    EOF
    ```

At build time:

- `{{ manifest.id }}` → `com-example-nginx`
- `{{ manifest.version }}` → `1.0.0` (manifest version)
- `{{ manifest.quadlet.component }}` → `com-example-nginx-quadlet` (derived: `<id>-<type>`)
- `{{ manifest.quadlet.tag }}` → `1.0.0_quadlet` (OCI-safe form of `1.0.0+quadlet`)
- `{{ manifest.quadlet.repository }}` → `public.ecr.aws/g2n4p2m7/margo` (bare registry/repository —
    the `oci://` scheme required by `deploymentProfiles[].components[].properties.repository` is
    prepended in the template, not part of the context value)

## Quadlet files

### nginx.container

=== "Raw file"

    ```ini
    --8<-- "_examples/basic-quadlet/quadlet/nginx.container:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p nginx-quadlet/quadlet
    cat > nginx-quadlet/quadlet/nginx.container <<'EOF'
    --8<-- "_examples/basic-quadlet/quadlet/nginx.container:1:-2"
    EOF
    ```

<!-- markdownlint-enable MD046 -->

## Build and push

Run these commands from the parent directory containing `nginx-quadlet/`:

```bash
cd nginx-quadlet
margot build
margot push
```

This produces two OCI artifacts at `public.ecr.aws/g2n4p2m7/margo`:

| Tag             | Artifact type                                      |
| --------------- | -------------------------------------------------- |
| `1.0.0`         | `application/vnd.margo.app.v1+json`                |
| `1.0.0_quadlet` | `application/vnd.org.margo.component.quadlet+json` |

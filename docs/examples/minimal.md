# Minimal — Helm deployment profile

The simplest margot project: a single `margo` component that describes an nginx application deployed via an
**existing** Helm chart. margot packages and pushes the application descriptor — it does not build the Helm chart
itself.

## Project tree

```tree
nginx-helm/
├── margo.yaml
└── margo/
    └── app.yaml.jinja
```

The `bash` tabs below create `nginx-helm/` under your current directory. Run each tab from the same parent directory.
The canonical project files live in `docs/_examples/minimal/` in the repository.

<!-- markdownlint-disable MD046 -->

## margo.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/minimal/margo.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p nginx-helm
    cat > nginx-helm/margo.yaml <<'EOF'
    --8<-- "_examples/minimal/margo.yaml:1:-2"
    EOF
    ```

- `version` — the manifest/package version (this Margo application description release)
- `appVersion` — the version of the deployed application (nginx `1.27.0`)

## app.yaml.jinja

=== "Raw file"

    ```yaml+jinja
    --8<-- "_examples/minimal/margo/app.yaml.jinja:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p nginx-helm/margo
    cat > nginx-helm/margo/app.yaml.jinja <<'EOF'
    --8<-- "_examples/minimal/margo/app.yaml.jinja:1:-2"
    EOF
    ```

<!-- markdownlint-enable MD046 -->

- `{{ manifest.version }}` → `1.0.0` (manifest version)
- `{{ manifest.appVersion }}` → `1.27.0` (application version, used as the default for `image.tag`)

## Build and push

Run these commands from the parent directory containing `nginx-helm/`:

```bash
cd nginx-helm
margot build
margot push
```

This pushes a single OCI artifact to `public.ecr.aws/g2n4p2m7/margo:1.0.0` with artifact type
`application/vnd.margo.app.v1+json`.

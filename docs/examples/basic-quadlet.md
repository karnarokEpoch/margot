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

<!-- markdownlint-disable MD046 -->

## margo.yaml

=== "Raw file"

    ```yaml
    apiVersion: v1
    id: com-example-nginx
    name: nginx
    version: "1.0.0"
    appVersion: "1.27.0"
    description: "NGINX web server deployed via Quadlet"
    repository: public.ecr.aws/g2n4p2m7/margo

    quadlet:
      version: 1.0.0+quadlet
    ```

=== "bash"

    ```bash
    mkdir -p nginx-quadlet
    cat > nginx-quadlet/margo.yaml <<'EOF'
    apiVersion: v1
    id: com-example-nginx
    name: nginx
    version: "1.0.0"
    appVersion: "1.27.0"
    description: "NGINX web server deployed via Quadlet"
    repository: public.ecr.aws/g2n4p2m7/margo

    quadlet:
      version: 1.0.0+quadlet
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
    apiVersion: v1
    kind: ApplicationDescription
    id: {{ manifest.id }}
    metadata:
      name: NGINX
      description: {{ manifest.description }}
      version: {{ manifest.version }}
      catalog:
        organization:
          - name: "Margot"
            site: "https://karnarokepoch.github.io/margot/"
    deploymentProfiles:
      - type: quadlet
        id: {{ manifest.id }}-quadlet
        components:
          - name: {{ manifest.quadlet.component }}
            properties:
              repository: oci://{{ manifest.quadlet.repository }}
              revision: {{ manifest.quadlet.tag }}
    ```

=== "bash"

    ```bash
    mkdir -p nginx-quadlet/margo
    cat > nginx-quadlet/margo/app.yaml.jinja <<'EOF'
    apiVersion: v1
    kind: ApplicationDescription
    id: {{ manifest.id }}
    metadata:
      name: NGINX
      description: {{ manifest.description }}
      version: {{ manifest.version }}
      catalog:
        organization:
          - name: "Margot"
            site: "https://karnarokepoch.github.io/margot/"
    deploymentProfiles:
      - type: quadlet
        id: {{ manifest.id }}-quadlet
        components:
          - name: {{ manifest.quadlet.component }}
            properties:
              repository: oci://{{ manifest.quadlet.repository }}
              revision: {{ manifest.quadlet.tag }}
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
    [Container]
    Image=docker.io/library/nginx:1.27.0
    PublishPort=8080:80

    [Install]
    WantedBy=default.target
    ```

=== "bash"

    ```bash
    mkdir -p nginx-quadlet/quadlet
    cat > nginx-quadlet/quadlet/nginx.container <<'EOF'
    [Container]
    Image=docker.io/library/nginx:1.27.0
    PublishPort=8080:80

    [Install]
    WantedBy=default.target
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

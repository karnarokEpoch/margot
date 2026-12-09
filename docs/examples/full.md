# Full — Multi-component with variants

A project packaging **nginx + apache** with both `quadlet` and `compose` deployment components, multiple variants,
and symlinks to avoid file duplication. This is the most realistic production layout.

## Project tree

```tree
web-platform/
├── margo.yaml
├── margo/
│   ├── app.yaml.jinja
│   └── resources/
│       ├── icon.png
│       └── description.md
├── compose/
│   ├── default/
│   │   ├── compose.yaml
│   │   └── .env
│   └── minimal/
│       ├── compose.yaml
│       └── .env
└── quadlet/
    ├── default/
    │   ├── nginx.container
    │   ├── apache.container
    │   ├── web.network
    │   ├── nginx-index.html
    │   └── apache-index.html
    └── minimal/
        ├── nginx.container
        ├── web.network -> ../default/web.network
        └── nginx-index.html -> ../default/nginx-index.html
```

The `minimal` quadlet variant uses **symlinks** for shared files (`web.network`, `nginx-index.html`). margot's builder
resolves symlinks and copies their content — the pushed artifact contains regular files.

The `bash` tabs below create `web-platform/` under your current directory. Run each tab from the same parent directory.
The canonical project files live in `docs/_examples/full/` in the repository.

<!-- markdownlint-disable MD046 -->

## margo.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/full/margo.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform
    cat > web-platform/margo.yaml <<'EOF'
    --8<-- "_examples/full/margo.yaml:1:-2"
    EOF
    ```

Variant `version` is omitted — margot derives it as `<component-version>+<type>-<variant-name>`:

| Variant         | Derived version         | OCI tag                 |
| --------------- | ----------------------- | ----------------------- |
| compose/default | `2.1.0+compose-default` | `2.1.0_compose-default` |
| compose/minimal | `2.1.0+compose-minimal` | `2.1.0_compose-minimal` |
| quadlet/default | `2.1.0+quadlet-default` | `2.1.0_quadlet-default` |
| quadlet/minimal | `2.1.0+quadlet-minimal` | `2.1.0_quadlet-minimal` |

No tag collisions, no manual versioning per variant.

## app.yaml.jinja

=== "Raw file"

    ```yaml+jinja
    --8<-- "_examples/full/margo/app.yaml.jinja:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/margo
    cat > web-platform/margo/app.yaml.jinja <<'EOF'
    --8<-- "_examples/full/margo/app.yaml.jinja:1:-2"
    EOF
    ```

Adding a new variant to `margo.yaml` requires **zero edits** to `app.yaml.jinja` — the loops pick it up
automatically. At build time, the context resolves to:

- `{{ v.component }}` → `com-example-web-platform-compose-default`, etc. (derived: `<id>-<type>-<variant-name>`)
- `{{ v.tag }}` → `2.1.0_compose-default`, etc. (OCI-safe form of the derived version)
- `{{ v.repository }}` → `public.ecr.aws/g2n4p2m7/margo` (bare registry/repository — the `oci://`
    scheme required by `deploymentProfiles[].components[].properties.repository` is prepended in
    the template, not part of the context value)

## Resource files

These files are placeholders referenced by `app.yaml.jinja`. Replace them with real content before publishing.

### icon.png

=== "Raw file"

    ```text
    --8<-- "_examples/full/margo/resources/icon.png:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/margo/resources
    cat > web-platform/margo/resources/icon.png <<'EOF'
    --8<-- "_examples/full/margo/resources/icon.png:1:-2"
    EOF
    ```

### description.md

=== "Raw file"

    ```text
    --8<-- "_examples/full/margo/resources/description.md:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/margo/resources
    cat > web-platform/margo/resources/description.md <<'EOF'
    --8<-- "_examples/full/margo/resources/description.md:1:-2"
    EOF
    ```

## Inspect with describe

`margot describe` renders the application descriptor as structured panels and trees — read-only inspection of the
descriptor, no schema validation, no network, no prior build required. This is the natural thing to run before
`build` and `push` to sanity-check the descriptor.

```bash
cd web-platform
margot describe
```

This produces three output panels: identity metadata (name, version, OCI URI, catalog), deployment profiles (tree of
types, components, and their properties), and configuration (settings, parameters, and schemas).

```text
╭──────────────────────────── margo.org/v1-alpha1 ─────────────────────────────╮
│ id    com-example-web-platform  version  1.0.0                               │
│ name  Web Platform                                                           │
│                                                                              │
│ OCI: public.ecr.aws/g2n4p2m7/margo:1.0.0                                     │
│ Description: NGINX + Apache web platform                                     │
│ Catalog:                                                                     │
│     tagline             —                                                    │
│     site                —                                                    │
│     icon                ./resources/icon.png                                 │
│     descriptionFile     ./resources/description.md                           │
│     licenseFile         —                                                    │
│     releaseNotes        —                                                    │
│     tags                web · reverse-proxy                                  │
│     author              —                                                    │
│     organization        Example Corp — https://example.com                   │
╰────────────────────── margo/app.yaml.jinja (rendered) ───────────────────────╯
╭────────────── Deployment profiles (5 profiles · 6 components) ───────────────╮
│ helm  com-example-web-platform-helm                                          │
│ └── components                                                               │
│     ├── nginx                                                                │
│     │   ├── repository  oci://registry-1.docker.io/bitnamicharts/nginx       │
│     │   └── revision    25.0.15                                              │
│     └── apache                                                               │
│         ├── repository  oci://registry-1.docker.io/bitnamicharts/apache      │
│         └── revision    11.4.29                                              │
│                                                                              │
│ compose  com-example-web-platform-compose-default                            │
│ └── components                                                               │
│     └── com-example-web-platform-compose-default                             │
│         ├── repository  oci://public.ecr.aws/g2n4p2m7/margo                  │
│         └── revision    2.1.0_compose-default                                │
│                                                                              │
│ compose  com-example-web-platform-compose-minimal                            │
│ └── components                                                               │
│     └── com-example-web-platform-compose-minimal                             │
│         ├── repository  oci://public.ecr.aws/g2n4p2m7/margo                  │
│         └── revision    2.1.0_compose-minimal                                │
│                                                                              │
│ quadlet  com-example-web-platform-quadlet-default                            │
│ └── components                                                               │
│     └── com-example-web-platform-quadlet-default                             │
│         ├── repository  oci://public.ecr.aws/g2n4p2m7/margo                  │
│         └── revision    2.1.0_quadlet-default                                │
│                                                                              │
│ quadlet  com-example-web-platform-quadlet-minimal                            │
│ └── components                                                               │
│     └── com-example-web-platform-quadlet-minimal                             │
│         ├── repository  oci://public.ecr.aws/g2n4p2m7/margo                  │
│         └── revision    2.1.0_quadlet-minimal                                │
╰──────────────────────────────────────────────────────────────────────────────╯
╭────────────────── Configuration (1 sections · 1 settings) ───────────────────╮
│ Networking  [Section]                                                        │
│ └── NGINX Port  [Setting]                                                    │
│     ├── Schema: portSchema  integer  1..65535 · allowEmpty false             │
│     └── Parameter: nginxPort  8080                                           │
│         └── Pointer: "NGINX_PORT"  (4/6 components)                          │
│             ├── com-example-web-platform-compose-default                     │
│             ├── com-example-web-platform-compose-minimal                     │
│             ├── com-example-web-platform-quadlet-default                     │
│             └── com-example-web-platform-quadlet-minimal                     │
╰──────────────────────────────────────────────────────────────────────────────╯
```

The configuration now includes the `nginxPort` setting properly wired to its schema and all component targets.

### Component-first view

Use `--section component-first` to see an alternative view listing each component with its incoming parameters.
This is useful when understanding what configuration a specific component needs.

```text
╭───────────────────────── Components (6 components) ──────────────────────────╮
│ nginx  [Component]                                                           │
│ └── no parameters                                                            │
│                                                                              │
│ apache  [Component]                                                           │
│ └── no parameters                                                            │
│                                                                              │
│ com-example-web-platform-compose-default  [Component]                        │
│ └── nginxPort  "NGINX_PORT"  [Parameter]                                     │
│     ├── Value: 8080                                                          │
│     ├── Setting: NGINX Port                                                  │
│     └── Schema: portSchema  integer  1..65535 · allowEmpty false             │
│                                                                              │
│ com-example-web-platform-compose-minimal  [Component]                        │
│ └── nginxPort  "NGINX_PORT"  [Parameter]                                     │
│     ├── Value: 8080                                                          │
│     ├── Setting: NGINX Port                                                  │
│     └── Schema: portSchema  integer  1..65535 · allowEmpty false             │
│                                                                              │
│ com-example-web-platform-quadlet-default  [Component]                        │
│ └── nginxPort  "NGINX_PORT"  [Parameter]                                     │
│     ├── Value: 8080                                                          │
│     ├── Setting: NGINX Port                                                  │
│     └── Schema: portSchema  integer  1..65535 · allowEmpty false             │
│                                                                              │
│ com-example-web-platform-quadlet-minimal  [Component]                        │
│ └── nginxPort  "NGINX_PORT"  [Parameter]                                     │
│     ├── Value: 8080                                                          │
│     ├── Setting: NGINX Port                                                  │
│     └── Schema: portSchema  integer  1..65535 · allowEmpty false             │
╰──────────────────────────────────────────────────────────────────────────────╯
```

The compose and quadlet components now show their incoming `nginxPort` parameter with its schema details.

## Compose files

### Compose default

#### compose/default/compose.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/full/compose/default/compose.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/compose/default
    cat > web-platform/compose/default/compose.yaml <<'EOF'
    --8<-- "_examples/full/compose/default/compose.yaml:1:-2"
    EOF
    ```

#### compose/default/.env

=== "Raw file"

    ```dotenv
    --8<-- "_examples/full/compose/default/.env:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/compose/default
    cat > web-platform/compose/default/.env <<'EOF'
    --8<-- "_examples/full/compose/default/.env:1:-2"
    EOF
    ```

### Compose minimal

#### compose/minimal/compose.yaml

=== "Raw file"

    ```yaml
    --8<-- "_examples/full/compose/minimal/compose.yaml:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/compose/minimal
    cat > web-platform/compose/minimal/compose.yaml <<'EOF'
    --8<-- "_examples/full/compose/minimal/compose.yaml:1:-2"
    EOF
    ```

The minimal variant ships only nginx, no apache.

#### compose/minimal/.env

=== "Raw file"

    ```dotenv
    --8<-- "_examples/full/compose/minimal/.env:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/compose/minimal
    cat > web-platform/compose/minimal/.env <<'EOF'
    --8<-- "_examples/full/compose/minimal/.env:1:-2"
    EOF
    ```

## Quadlet files

Note: `${NGINX_PORT}` in `PublishPort=` is resolved by systemd at start time, not by margot at build time.
When installed with [`margot install`](../commands/install.md), a `50-margot-parameters.conf` drop-in sets
`NGINX_PORT` from the descriptor default or `--set nginxPort=…`, overriding the `[Service]` line. The
`Environment=NGINX_PORT=8080` in `[Service]` acts as a fallback when the unit is run without margot's drop-in.

### Quadlet default

#### quadlet/default/nginx.container

=== "Raw file"

    ```ini
    --8<-- "_examples/full/quadlet/default/nginx.container:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/default
    cat > web-platform/quadlet/default/nginx.container <<'EOF'
    --8<-- "_examples/full/quadlet/default/nginx.container:1:-2"
    EOF
    ```

#### quadlet/default/apache.container

=== "Raw file"

    ```ini
    --8<-- "_examples/full/quadlet/default/apache.container:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/default
    cat > web-platform/quadlet/default/apache.container <<'EOF'
    --8<-- "_examples/full/quadlet/default/apache.container:1:-2"
    EOF
    ```

#### quadlet/default/web.network

=== "Raw file"

    ```ini
    --8<-- "_examples/full/quadlet/default/web.network:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/default
    cat > web-platform/quadlet/default/web.network <<'EOF'
    --8<-- "_examples/full/quadlet/default/web.network:1:-2"
    EOF
    ```

#### quadlet/default/nginx-index.html

=== "Raw file"

    ```html
    --8<-- "_examples/full/quadlet/default/nginx-index.html:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/default
    cat > web-platform/quadlet/default/nginx-index.html <<'EOF'
    --8<-- "_examples/full/quadlet/default/nginx-index.html:1:-2"
    EOF
    ```

#### quadlet/default/apache-index.html

=== "Raw file"

    ```html
    --8<-- "_examples/full/quadlet/default/apache-index.html:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/default
    cat > web-platform/quadlet/default/apache-index.html <<'EOF'
    --8<-- "_examples/full/quadlet/default/apache-index.html:1:-2"
    EOF
    ```

### Quadlet minimal

#### quadlet/minimal/nginx.container

=== "Raw file"

    ```ini
    --8<-- "_examples/full/quadlet/minimal/nginx.container:1:-2"
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/minimal
    cat > web-platform/quadlet/minimal/nginx.container <<'EOF'
    --8<-- "_examples/full/quadlet/minimal/nginx.container:1:-2"
    EOF
    ```

#### Shared files

=== "Raw links"

    ```text
    web.network -> ../default/web.network
    nginx-index.html -> ../default/nginx-index.html
    ```

=== "bash"

    ```bash
    mkdir -p web-platform/quadlet/minimal
    ln -s ../default/web.network web-platform/quadlet/minimal/web.network
    ln -s ../default/nginx-index.html web-platform/quadlet/minimal/nginx-index.html
    ```

The `web.network` and `nginx-index.html` in `quadlet/minimal/` are symlinks to their counterparts in
`quadlet/default/`. No file duplication needed — margot resolves symlinks at build time and copies the actual content.

<!-- markdownlint-enable MD046 -->

## Build and push

Run these commands from the parent directory containing `web-platform/`:

```bash
cd web-platform

# Build everything (all components, all variants)
margot build

# Or build selectively
margot build --type quadlet --variant minimal

# Push all
margot push
```

This produces five OCI artifacts at `public.ecr.aws/g2n4p2m7/margo`:

| Tag                     | Artifact type                                      |
| ----------------------- | -------------------------------------------------- |
| `1.0.0`                 | `application/vnd.margo.app.v1+json`                |
| `2.1.0_compose-default` | `application/vnd.org.margo.component.compose+json` |
| `2.1.0_compose-minimal` | `application/vnd.org.margo.component.compose+json` |
| `2.1.0_quadlet-default` | `application/vnd.org.margo.component.quadlet+json` |
| `2.1.0_quadlet-minimal` | `application/vnd.org.margo.component.quadlet+json` |

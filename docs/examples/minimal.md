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

<!-- markdownlint-disable MD046 -->

## margo.yaml

=== "Raw file"

    ```yaml
    apiVersion: v1
    id: com-example-nginx
    name: nginx
    version: "1.0.0"
    appVersion: "1.27.0"
    description: "NGINX web server deployed via Helm chart"
    repository: public.ecr.aws/g2n4p2m7/margo
    ```

=== "bash"

    ```bash
    mkdir -p nginx-helm
    cat > nginx-helm/margo.yaml <<'EOF'
    apiVersion: v1
    id: com-example-nginx
    name: nginx
    version: "1.0.0"
    appVersion: "1.27.0"
    description: "NGINX web server deployed via Helm chart"
    repository: public.ecr.aws/g2n4p2m7/margo
    EOF
    ```

- `version` — the manifest/package version (this Margo application description release)
- `appVersion` — the version of the deployed application (nginx `1.27.0`)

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
      - type: helm
        id: {{ manifest.id }}-helm
        components:
          - name: nginx
            properties:
              repository: oci://registry-1.docker.io/bitnamicharts/nginx
              revision: 25.0.15
              wait: true
              timeout: 5m0s
    parameters:
      imageTag:
        value: {{ manifest.appVersion }}
        targets:
          - pointer: image.tag
            components: ["nginx"]
    ```

=== "bash"

    ```bash
    mkdir -p nginx-helm/margo
    cat > nginx-helm/margo/app.yaml.jinja <<'EOF'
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
      - type: helm
        id: {{ manifest.id }}-helm
        components:
          - name: nginx
            properties:
              repository: oci://registry-1.docker.io/bitnamicharts/nginx
              revision: 25.0.15
              wait: true
              timeout: 5m0s
    parameters:
      imageTag:
        value: {{ manifest.appVersion }}
        targets:
          - pointer: image.tag
            components: ["nginx"]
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

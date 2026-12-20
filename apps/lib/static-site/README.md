# Static sites

Add the domain and its public OCI image to `values.yaml`.

```yaml
sites:
  purl.emycia.com: ghcr.io/herrnan/purl:latest
  docs.emycia.com: ghcr.io/my-org/docs:stable
```

Point each domain's DNS at Farin's public Traefik ingress. Argo CD provisions the site and cert-manager obtains its certificate. Farin checks each image reference every two minutes and rolls out a new digest when the reference changes. Use an image `@sha256:…` to pin a specific build. Each site has its own namespace. The Argo CD Application retains its original name, `purl`, to preserve ownership of the existing site during the migration.

## Kustomize component

Add this Kustomize component and give `site-content` a registry name and a pinned tag or digest. The image should use `FROM scratch` with the published files at `/`. Kubernetes mounts it read-only at `/public`. Put `.sws.toml` in that directory for site-specific settings. Point a Service at the Deployment's pod selector and use the named `http` port.

For a site under `apps/`, add the component to the site's `kustomization.yaml`.

```yaml
components:
  - ../lib/static-site
images:
  - name: site-content
    newName: ghcr.io/example/my-site
    newTag: v1.0.0
```

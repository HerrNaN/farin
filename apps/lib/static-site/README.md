# Static sites

Add new sites to [the home cluster's site list](../../../clusters/home/applications/static-sites.yaml). Each generated Application uses this chart to serve one site.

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

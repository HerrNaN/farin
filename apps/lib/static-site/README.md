# Static sites

Add a domain and public OCI image to [the home cluster's site list](../../../clusters/home/applications/static-sites.yaml).

```yaml
- domain: purl.emycia.com
  image: ghcr.io/herrnan/purl:latest
```

Point DNS at Farin's Traefik ingress. Put the web files at the root of the image, for example by copying them into a `FROM scratch` image. Static Web Server mounts the image read-only at `/public` and reads optional settings from `/public/.sws.toml`.

Kustomize merges the cluster's list into the [shared ApplicationSet](../../static-sites/applicationset.yaml). It generates one Argo CD Application per domain. Each Application uses this Kustomize base to create its own namespace, Deployment, Service, and HTTPS Ingress. Removing an entry deletes that site's Application and namespace, including the namespace's contents.

## Automatic updates

[Argo CD Image Updater](../../../clusters/home/applications/argocd-image-updater.yaml) checks each site's tag every five minutes. Omitting the tag selects `:latest`.

The ApplicationSet patches the initial content image into the Deployment. When a tag changes, Image Updater writes the new digest to the Application's Kustomize image overrides. [The image transformer](images.yaml) applies the override to the OCI volume, triggering a rollout. The server image stays pinned. Publishers only need to push to the same tag. No webhook or Git write access is required.

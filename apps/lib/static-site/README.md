# Static sites

Add a domain and public OCI image to [the home cluster's site list](../../../clusters/home/applications/static-sites.yaml).

```yaml
- domain: purl.emycia.com
  image: ghcr.io/herrnan/purl:latest
```

The Application and namespace for this example are both named `site-purl-emycia-com`. Use lowercase domains of at most 58 characters that remain unique after replacing dots with hyphens.

Point DNS at Farin's Traefik ingress. Put the web files at the root of the image, for example by copying them into a `FROM scratch` image. Static Web Server mounts the image read-only at `/public` and reads optional settings from `/public/.sws.toml`.

Kustomize merges the cluster's list into the [shared ApplicationSet](../../static-sites/applicationset.yaml). The ApplicationSet generates one Argo CD Application per domain and passes `domain` and `image` to this Helm chart. Each site gets its own namespace, Deployment, Service, and HTTPS Ingress. Removing an entry deletes that site's Application and namespace, including the namespace's contents.

## Automatic updates

[Argo CD Image Updater](../../../clusters/home/applications/argocd-image-updater.yaml) checks each site's tag every five minutes. Omitting the tag selects `:latest`.

When the digest changes, Image Updater sets the Application's Helm `image` parameter to the full image reference with its digest. This overrides the initial chart value and triggers a rollout of the [Deployment](templates/deployment.yaml). The server image stays pinned. Publishers only need to push to the same tag. No webhook or Git write access is required.

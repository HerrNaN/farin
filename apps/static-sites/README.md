# Farin static sites

Add one entry under `sites` in the [home cluster Application](../../clusters/home/applications/static-sites.yaml). The chart defaults to an empty site list.

```yaml
sites:
  purl.emycia.com: ghcr.io/herrnan/purl:latest
```

Use a public OCI image with the web files at its root. Point the domain's DNS at Farin's Traefik ingress. Each domain gets an ApplicationSet and an Argo CD Application with its own namespace, Static Web Server Deployment, Service, and HTTPS Ingress. The server mounts the OCI image read-only at `/public`.

## Updates

The home Application installs Argo CD Image Updater and its CRD. The controller runs with permissions scoped to the `argocd` namespace. Every five minutes it checks the digest behind each configured tag. An omitted tag means `:latest`. A changed digest updates the generated Application's Helm `image` parameter, which changes the Deployment's image volume and triggers a rollout. The ApplicationSet leaves that parameter under Image Updater's control.

Publish to the same tag to deploy a new build. Public images need no registry secret, webhook, or Git write access. The override lives in Argo CD and is resolved again if the Application is recreated. To keep a build fixed, specify the image with an `@sha256:…` digest. Pinned sites have no update policy.

## Removing a site

Remove its entry from `sites`. Argo CD prunes the ApplicationSet and update policy. Deleting the generated Application also deletes the site's namespace and its contents.

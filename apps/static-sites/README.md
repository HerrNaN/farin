# Farin static sites

Add the domain and a public OCI image to `values.yaml`.

```yaml
sites:
  purl.emycia.com: ghcr.io/herrnan/purl:latest
```

Point DNS for each domain at Farin's Traefik ingress. The catalog creates a separate ApplicationSet and Argo CD Application for each domain. Each Application owns the site's namespace, Deployment, Service, and HTTPS Ingress. The ApplicationSet checks the OCI reference every two minutes and passes its digest to the Application. A registry error leaves the current Application intact. Use an `@sha256:…` reference to pin a specific build.

## One-time setup

Create an Opaque Secret named `static-sites-oci-token` in `argocd`, with key `token` containing a randomly generated shared token without a trailing newline. Label it `app.kubernetes.io/part-of=argocd`. The ApplicationSet controller and its internal OCI generator use it to authenticate requests. Site publishers need no credentials or deployment changes.

```sh
openssl rand -hex 32 | tr -d '\n' |
  kubectl -n argocd create secret generic static-sites-oci-token \
    --from-file=token=/dev/stdin --dry-run=client -o yaml |
  kubectl label --local -f - app.kubernetes.io/part-of=argocd -o yaml |
  kubectl create -f -
```

The legacy Argo CD Application named `purl` now manages the catalog. Its pruning stays disabled during the handoff so it cannot delete existing Purl resources before the generated site Application adopts them. After the generated site Application has synced and owns the Purl namespace, Deployment, Service, and Ingress, enable automatic pruning in `clusters/home/applications/static-sites.yaml` so removing a catalog entry also removes its ApplicationSet.

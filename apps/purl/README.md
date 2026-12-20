# Purl deployments

Farin checks `ghcr.io/herrnan/purl:latest` every two minutes. When GHCR returns a new digest, the updater changes the `content` volume of `Deployment/site` to that immutable reference. Kubernetes rolls out the new pod template. If GHCR cannot provide a digest, the updater leaves the current deployment in place and tries again on the next run.

The digest in `kustomization.yaml` bootstraps a fresh Deployment. Argo CD preserves the live content reference during later syncs and continues to manage the rest of the app. Purl's existing GHCR publishing workflow is the only upstream dependency.

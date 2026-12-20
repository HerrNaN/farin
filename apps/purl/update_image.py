import json
import re
import ssl
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


REGISTRY = "https://ghcr.io"
REPOSITORY = "herrnan/purl"
MANIFEST_TYPES = ", ".join((
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
))
ACCOUNT_DIR = Path("/var/run/secrets/kubernetes.io/serviceaccount")
DEPLOYMENT = "https://kubernetes.default.svc/apis/apps/v1/namespaces/purl/deployments/site"


def published_image():
    query = urlencode({"service": "ghcr.io", "scope": f"repository:{REPOSITORY}:pull"})
    with urlopen(f"{REGISTRY}/token?{query}", timeout=10) as response:
        token = json.load(response)["token"]

    request = Request(
        f"{REGISTRY}/v2/{REPOSITORY}/manifests/latest",
        method="HEAD",
        headers={"Authorization": f"Bearer {token}", "Accept": MANIFEST_TYPES},
    )
    with urlopen(request, timeout=10) as response:
        digest = response.headers.get("Docker-Content-Digest", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("GHCR did not return a valid image digest")
    return f"ghcr.io/{REPOSITORY}@{digest}"


def update_deployment(image):
    tls = ssl.create_default_context(cafile=str(ACCOUNT_DIR / "ca.crt"))
    token = (ACCOUNT_DIR / "token").read_text().strip()
    headers = {"Authorization": f"Bearer {token}"}
    request = Request(DEPLOYMENT, headers=headers)
    with urlopen(request, context=tls, timeout=10) as response:
        deployment = json.load(response)

    volumes = deployment["spec"]["template"]["spec"]["volumes"]
    content = next(volume for volume in volumes if volume["name"] == "content")
    if content["image"]["reference"] == image:
        print(f"Already deploying {image}")
        return

    # A strategic merge uses the volume name and preserves its other fields.
    patch = {
        "metadata": {"resourceVersion": deployment["metadata"]["resourceVersion"]},
        "spec": {"template": {"spec": {"volumes": [
            {"name": "content", "image": {"reference": image}},
        ]}}},
    }
    request = Request(
        DEPLOYMENT,
        method="PATCH",
        headers={**headers, "Content-Type": "application/strategic-merge-patch+json"},
        data=json.dumps(patch).encode(),
    )
    with urlopen(request, context=tls, timeout=10):
        print(f"Started rollout of {image}")


if __name__ == "__main__":
    update_deployment(published_image())

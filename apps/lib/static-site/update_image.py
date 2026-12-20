import json
import os
import re
import ssl
from pathlib import Path
from urllib.request import Request, urlopen


ACCOUNT_DIR = Path("/var/run/secrets/kubernetes.io/serviceaccount")
SOURCE_ANNOTATION = "farin.emycia.com/content-image"


def update_deployment(namespace, source, image):
    if not re.fullmatch(r"[^@\s]+@sha256:[0-9a-f]{64}", image):
        raise ValueError("The resolved OCI reference must include an image digest")

    endpoint = f"https://kubernetes.default.svc/apis/apps/v1/namespaces/{namespace}/deployments/site"
    tls = ssl.create_default_context(cafile=str(ACCOUNT_DIR / "ca.crt"))
    token = (ACCOUNT_DIR / "token").read_text().strip()
    headers = {"Authorization": f"Bearer {token}"}
    request = Request(endpoint, headers=headers)
    with urlopen(request, context=tls, timeout=10) as response:
        deployment = json.load(response)

    if deployment["metadata"].get("annotations", {}).get(SOURCE_ANNOTATION) != source:
        print("The Deployment uses a different OCI source. Waiting for the next run.")
        return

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
        endpoint,
        method="PATCH",
        headers={**headers, "Content-Type": "application/strategic-merge-patch+json"},
        data=json.dumps(patch).encode(),
    )
    with urlopen(request, context=tls, timeout=10):
        print(f"Started rollout of {image}")


if __name__ == "__main__":
    update_deployment(
        os.environ["POD_NAMESPACE"],
        os.environ["CONTENT_IMAGE"],
        Path("/release/image").read_text().strip(),
    )

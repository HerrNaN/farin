import hmac
import json
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


TOKEN_FILE = Path("/plugin-token/token")
IMAGE_REFERENCE = re.compile(r"[a-z0-9][a-zA-Z0-9._:/@-]*")
DIGEST_REFERENCE = re.compile(r"[^@\s]+@sha256:[0-9a-f]{64}")


def resolve_image(image):
    result = subprocess.run(
        ["/tools/crane", "digest", "--full-ref", "--", image],
        capture_output=True,
        text=True,
        timeout=15,
        check=True,
    )
    reference = result.stdout.strip()
    if not DIGEST_REFERENCE.fullmatch(reference):
        raise ValueError("Registry did not return an image digest")
    return reference


class Generator(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/health":
            self.send_error(404)
            return
        self.send_response(200)
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/v1/getparams.execute":
            self.send_error(404)
            return
        token = TOKEN_FILE.read_bytes().strip()
        supplied = self.headers.get("Authorization", "").encode()
        if not token or not hmac.compare_digest(supplied, b"Bearer " + token):
            self.send_error(403)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 8192:
                raise ValueError("Invalid request length")
            image = json.loads(self.rfile.read(length))["input"]["parameters"]["image"]
            if not IMAGE_REFERENCE.fullmatch(image):
                raise ValueError("Invalid OCI reference")
        except (KeyError, TypeError, ValueError):
            self.send_error(400, "Expected an OCI image in input.parameters.image")
            return

        try:
            reference = resolve_image(image)
        except (subprocess.SubprocessError, ValueError) as error:
            self.log_error("Could not resolve %s: %s", image, error)
            self.send_error(502, "Could not resolve the OCI image")
            return

        output = json.dumps({"output": {"parameters": [{"image": reference}]}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(output)))
        self.end_headers()
        self.wfile.write(output)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Generator).serve_forever()

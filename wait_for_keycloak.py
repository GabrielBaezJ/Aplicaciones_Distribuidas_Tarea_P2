import json
import os
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen


realm = os.environ.get("KEYCLOAK_REALM", "curso")
base_url = os.environ.get("KEYCLOAK_INTERNAL_URL", "http://keycloak:8080").rstrip("/")
discovery_url = f"{base_url}/realms/{realm}/.well-known/openid-configuration"
deadline = time.monotonic() + 180

while time.monotonic() < deadline:
    try:
        with urlopen(discovery_url, timeout=3) as response:
            metadata = json.load(response)
        if metadata.get("issuer") and metadata.get("authorization_endpoint"):
            print(f"Keycloak listo para el realm '{realm}'.", flush=True)
            break
    except (OSError, URLError, TimeoutError, json.JSONDecodeError):
        time.sleep(2)
else:
    raise SystemExit(
        f"Keycloak no publicó los metadatos de '{realm}' en 180 segundos: "
        f"{discovery_url}"
    )

if len(sys.argv) > 1:
    os.execvp(sys.argv[1], sys.argv[1:])

"""ANNE JSON reads only. Never use these credentials for attachment downloads."""
import json
import os
import ssl
import urllib.request
from urllib.parse import urlsplit

import certifi

ANNE_BASE = "https://anne-api.oefol.at/v1"
TLS = ssl.create_default_context(cafile=certifi.where())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def api_request(path, *, protected=False):
    base = os.environ.get("ANNE_BASE_URL", ANNE_BASE).rstrip("/")
    parsed = urlsplit(base)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
            or parsed.query or parsed.fragment or not path.startswith("/")):
        raise RuntimeError("Invalid HTTPS configuration for ANNE")
    headers = {"Accept": "application/json",
               "User-Agent": "olresults-sync/1.0 (+https://github.com/jhilbert/olresults2)"}
    gateway_token = os.environ.get("ANNE_GATEWAY_TOKEN")
    if gateway_token:
        if parsed.hostname == "anne-api.oefol.at":
            raise RuntimeError("ANNE_GATEWAY_TOKEN requires a gateway ANNE_BASE_URL")
        headers["Authorization"] = f"Bearer {gateway_token}"
        if path.startswith("/eligibility/"):
            base = base.removesuffix("/v1")
    else:
        if base != ANNE_BASE:
            raise RuntimeError("Custom ANNE_BASE_URL requires ANNE_GATEWAY_TOKEN")
        client = os.environ.get("ANNE_CLIENT_KEY")
        if not client:
            raise RuntimeError("Direct ANNE requests require ANNE_CLIENT_KEY")
        headers["X-Client-Key"] = client
        if protected:
            user = os.environ.get("ANNE_API_KEY")
            if not user:
                raise RuntimeError("Protected ANNE requests also require ANNE_API_KEY")
            headers["X-API-Key"] = user
    return urllib.request.Request(base + path, headers=headers)


def get_json(path, *, protected=False, timeout=30):
    req = api_request(path, protected=protected)
    opener = urllib.request.build_opener(NoRedirect(), urllib.request.HTTPSHandler(context=TLS))
    with opener.open(req, timeout=timeout) as response:
        return json.load(response)

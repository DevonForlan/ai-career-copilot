"""LinkedIn (self-serve products only): Sign In with LinkedIn using OpenID Connect + Share on LinkedIn.

Endpoints & headers follow the official docs (see docs/research/LINKEDIN_API_FEASIBILITY.md for the
verification status of each). This module only BUILDS requests and parses responses; I/O goes
through a `Transport`, so the whole flow is testable with `MockTransport` and never touches
LinkedIn unless LINKEDIN_PUBLISH_MODE=live AND the post passed the approval gate.
"""
from __future__ import annotations

import json
import secrets
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol

AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
POSTS_URL = "https://api.linkedin.com/rest/posts"
IMAGES_INIT_URL = "https://api.linkedin.com/rest/images?action=initializeUpload"
SCOPES = ("openid", "profile", "w_member_social")


@dataclass
class HttpResponse:
    status: int
    headers: dict
    body: bytes = b""

    def json(self):
        return json.loads(self.body or b"{}")


class Transport(Protocol):
    def send(self, method: str, url: str, headers: dict, body: bytes | None) -> HttpResponse: ...


class TransportTimeout(Exception):
    """Raised when we cannot know whether the server processed the request."""


class UrllibTransport:
    def __init__(self, timeout: float = 20.0):
        self.timeout = timeout

    def send(self, method, url, headers, body):
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return HttpResponse(r.status, dict(r.headers), r.read())
        except urllib.error.HTTPError as e:
            return HttpResponse(e.code, dict(e.headers or {}), e.read())
        except (TimeoutError, urllib.error.URLError) as e:
            raise TransportTimeout(str(e)) from e


@dataclass
class MockTransport:
    """Scripted responses, consumed in order. Records every request for assertions."""
    script: list = field(default_factory=list)   # HttpResponse | Exception
    requests: list = field(default_factory=list)

    def send(self, method, url, headers, body):
        self.requests.append({"method": method, "url": url, "headers": headers,
                              "body": json.loads(body) if body and headers.get("Content-Type") == "application/json" else body})
        item = self.script.pop(0) if self.script else HttpResponse(201, {"x-restli-id": "urn:li:share:mock"})
        if isinstance(item, Exception):
            raise item
        return item


# ---------------- OAuth (3-legged, authorization code) ----------------

def authorization_url(client_id: str, redirect_uri: str, state: str | None = None) -> tuple[str, str]:
    state = state or secrets.token_urlsafe(24)   # CSRF protection: verify on callback
    q = urllib.parse.urlencode({"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri,
                                "state": state, "scope": " ".join(SCOPES)})
    return f"{AUTH_URL}?{q}", state


def exchange_code(transport: Transport, code: str, client_id: str, client_secret: str, redirect_uri: str) -> dict:
    body = urllib.parse.urlencode({"grant_type": "authorization_code", "code": code, "client_id": client_id,
                                   "client_secret": client_secret, "redirect_uri": redirect_uri}).encode()
    r = transport.send("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if r.status != 200:
        raise RuntimeError(f"token exchange failed: HTTP {r.status}")
    return r.json()   # access_token, expires_in, (id_token), scope — refresh_token generally absent for self-serve apps


def member_urn(transport: Transport, access_token: str) -> str:
    r = transport.send("GET", USERINFO_URL, {"Authorization": f"Bearer {access_token}"}, None)
    if r.status != 200:
        raise RuntimeError(f"userinfo failed: HTTP {r.status}")
    return f"urn:li:person:{r.json()['sub']}"


# ---------------- Posts API ----------------

# "little text format": these characters must be backslash-escaped in `commentary` or the
# post may be truncated/mis-parsed. '#' before a word is left alone so hashtags still work.
_RESERVED = set("\\|{}@[]()<>*_~")


def escape_commentary(text: str) -> str:
    return "".join("\\" + ch if ch in _RESERVED else ch for ch in text)


def rest_headers(access_token: str, version: str) -> dict:
    return {"Authorization": f"Bearer {access_token}", "LinkedIn-Version": version,
            "X-Restli-Protocol-Version": "2.0.0", "Content-Type": "application/json"}


def build_post(author_urn: str, text: str, image_urn: str | None = None, alt_text: str = "") -> dict:
    body = {
        "author": author_urn,
        "commentary": escape_commentary(text),
        "visibility": "PUBLIC",
        "distribution": {"feedDistribution": "MAIN_FEED", "targetEntities": [], "thirdPartyDistributionChannels": []},
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    if image_urn:
        body["content"] = {"media": {"id": image_urn, "altText": alt_text[:4086]}}
    return body


def create_post(transport: Transport, access_token: str, version: str, body: dict) -> HttpResponse:
    return transport.send("POST", POSTS_URL, rest_headers(access_token, version), json.dumps(body).encode())


def post_urn_from(resp: HttpResponse) -> str | None:
    h = {k.lower(): v for k, v in resp.headers.items()}
    return h.get("x-restli-id") or h.get("x-linkedin-id")


def upload_image(transport: Transport, access_token: str, version: str, owner_urn: str, data: bytes) -> str:
    """initializeUpload → PUT bytes → returns urn:li:image:..."""
    r = transport.send("POST", IMAGES_INIT_URL, rest_headers(access_token, version),
                       json.dumps({"initializeUploadRequest": {"owner": owner_urn}}).encode())
    if r.status != 200:
        raise RuntimeError(f"image init failed: HTTP {r.status}")
    v = r.json()["value"]
    up = transport.send("PUT", v["uploadUrl"], {"Authorization": f"Bearer {access_token}",
                                                "Content-Type": "application/octet-stream"}, data)
    if up.status not in (200, 201):
        raise RuntimeError(f"image upload failed: HTTP {up.status}")
    return v["image"]

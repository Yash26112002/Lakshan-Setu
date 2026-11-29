"""Browser protections and request-size limits, as plain ASGI middleware.

SecurityHeadersMiddleware adds the headers that tell a browser what a page may and may not do (no framing, no
guessing file types, only our own scripts and connections), so an injected script or a hostile site has less to work
with. BodyLimitMiddleware refuses a request body over a size cap before it is read into memory.
"""
from __future__ import annotations

import json

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .config import get_settings

JSON_LIMIT = 64 * 1024  # a request to the API is a few hundred bytes; the biggest is a prescription


def audio_limit() -> int:
    """/api/stt request size: the audio cap (MAX_AUDIO_MB, checked again by the route) plus 1 MB for the multipart wrapper."""
    return (get_settings().max_audio_mb + 1) * 1024 * 1024

# Everything the pages load comes from this server: the built scripts and styles, the fonts bundled with them, the
# photos, and audio made in the browser (blob:). The one outside host is the optional YouTube demo video.
CSP = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",  # React and the animation library set style attributes
        "img-src 'self' data: blob:",
        "media-src 'self' blob:",
        "font-src 'self' data:",
        "connect-src 'self'",
        "frame-src 'self' https://www.youtube-nocookie.com",  # 'self': the /demo page shows the kiosk and the doctor side by side
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'self'",  # only this site may frame itself; any other site is refused (clickjacking)
    ]
)

# (The /demo page puts /patient and /doctor in frames of the same site, so framing by this site itself is allowed.)
# The interactive API docs (development only) load their code from a CDN, so they get no CSP.
_NO_CSP_PATHS = ("/docs", "/redoc", "/openapi.json")


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers.setdefault("X-Content-Type-Options", "nosniff")
                headers.setdefault("X-Frame-Options", "SAMEORIGIN")
                headers.setdefault("Referrer-Policy", "same-origin")
                headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
                # The kiosk needs the microphone; nothing needs the camera, location or payments.
                headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=(), payment=()")
                if not path.startswith(_NO_CSP_PATHS):
                    headers.setdefault("Content-Security-Policy", CSP)
                if get_settings().is_production:
                    headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            await send(message)

        await self.app(scope, receive, send_with_headers)


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] in ("GET", "HEAD", "OPTIONS"):
            await self.app(scope, receive, send)
            return
        limit = audio_limit() if scope.get("path") == "/api/stt" else JSON_LIMIT
        declared = dict(scope.get("headers", [])).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > limit:
            await self._refuse(send)
            return

        received = 0
        refused = False

        async def counting_receive() -> Message:
            nonlocal received, refused
            if refused:
                return {"type": "http.disconnect"}
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > limit:  # a body that did not announce its size, or lied about it
                    refused = True
                    await self._refuse(send)  # answer now; the app is told the client went away and stops reading
                    return {"type": "http.disconnect"}
            return message

        async def guarded_send(message: Message) -> None:
            if not refused:  # once we have answered 413, whatever the app tries to say is dropped
                await send(message)

        await self.app(scope, counting_receive, guarded_send)

    @staticmethod
    async def _refuse(send: Send) -> None:
        body = json.dumps({"detail": "That request is too large."}).encode()
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
            }
        )
        await send({"type": "http.response.body", "body": body})

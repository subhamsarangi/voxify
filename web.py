"""Serves the page and hands out room tokens. Local use only."""

import json
import os
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from dotenv import load_dotenv
from livekit import api

load_dotenv()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/token":
            token = (
                api.AccessToken(
                    os.environ["LIVEKIT_API_KEY"], os.environ["LIVEKIT_API_SECRET"]
                )
                .with_identity("you")
                .with_grants(
                    api.VideoGrants(room_join=True, room=f"demo-{uuid.uuid4().hex[:8]}")
                )
                .to_jwt()
            )
            body, kind = (
                json.dumps({"token": token, "url": os.environ["LIVEKIT_URL"]}).encode(),
                "application/json",
            )
        elif self.path == "/":
            body = Path(__file__).with_name("index.html").read_bytes()
            kind = "text/html; charset=utf-8"
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)


print("Open http://localhost:3000")
ThreadingHTTPServer(("127.0.0.1", 3000), Handler).serve_forever()

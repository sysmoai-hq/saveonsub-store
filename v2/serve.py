#!/usr/bin/env python3
"""Serve v2/_site locally the way the production host serves the site (preview only): clean URLs, real 404, gzip.

  python v2/serve.py [port]     then open http://127.0.0.1:8765/
"""
import gzip
import mimetypes
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIST = Path(__file__).resolve().parent / "_site"
TEXT = (".html", ".css", ".js", ".json", ".svg", ".txt")


def resolve(path: str):
    path = path.split("?", 1)[0].split("#", 1)[0]
    rel = path.lstrip("/")
    for cand in (rel, rel + ".html", rel.rstrip("/") + "/index.html", "index.html" if not rel else ""):
        f = (DIST / cand).resolve() if cand else None
        if f and f.is_file() and DIST in f.parents:
            return 200, f
    return 404, DIST / ("bn/404.html" if path.startswith("/bn") else "404.html")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        status, f = resolve(self.path)
        body = f.read_bytes()
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        self.send_response(status)
        if f.suffix in TEXT:
            ctype += "; charset=utf-8"
            if "gzip" in self.headers.get("Accept-Encoding", ""):
                body = gzip.compress(body, 6)
                self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Robots-Tag", "noindex, nofollow")
        self.send_header("Cache-Control", "public, max-age=0, must-revalidate")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    do_HEAD = do_GET

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    if not DIST.is_dir():
        raise SystemExit("v2/_site is missing: run `python v2/build_v2.py` first")
    print(f"v2 preview on http://127.0.0.1:{port}/ (Ctrl+C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()

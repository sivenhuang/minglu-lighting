#!/usr/bin/env python3
"""Local preview server for Minglu Lighting.

Serves the repo root on 127.0.0.1 with Cache-Control: no-store so that edits to
HTML / JS / CSS are visible immediately instead of being masked by Chrome's
heuristic caching of python http.server responses.

Usage: python3 marketing/preview_server.py [port]   (default 8765)
"""
import functools
import http.server
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    handler = functools.partial(Handler, directory=ROOT)
    http.server.ThreadingHTTPServer.allow_reuse_address = True
    with http.server.ThreadingHTTPServer(('127.0.0.1', port), handler) as httpd:
        print('Serving %s on http://127.0.0.1:%d (no-store)' % (ROOT, port), flush=True)
        httpd.serve_forever()


if __name__ == '__main__':
    main()

"""Preview only the Pages directory, at the same project path as GitHub."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PREFIX = '/cookbook_for_lxs/'

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path in ('/', PREFIX.rstrip('/')):
            self.send_response(302)
            self.send_header('Location', PREFIX)
            self.end_headers()
        elif self.path.startswith(PREFIX):
            self.path = '/' + self.path[len(PREFIX):]
            super().do_GET()
        else:
            self.send_error(404)

if __name__ == '__main__':
    docs = Path(__file__).resolve().parents[1] / 'docs'
    ThreadingHTTPServer(('127.0.0.1', 8416), partial(Handler, directory=str(docs))).serve_forever()

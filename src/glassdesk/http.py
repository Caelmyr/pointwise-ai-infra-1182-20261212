from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

from .desk import Desk, WORK
from .values import Refusal, invalid, wire


class GlassListener(ThreadingHTTPServer):
    def __init__(self, path, host, port):
        self.desk = Desk(path)
        super().__init__((host, port), Handler)


class Handler(BaseHTTPRequestHandler):
    def respond(self, status, data):
        result = wire(data).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(result)))
        self.end_headers()
        self.wfile.write(result)

    def log_message(self, format, *args):
        pass

    def do_GET(self):
        if self.path == '/healthz':
            self.respond(200, {'ready': True})
        elif self.path == '/work':
            self.respond(200, {key: value[1] for key, value in WORK.items()})
        else:
            self.respond(404, {'error': 'route'})

    def do_POST(self):
        if not self.path.startswith('/work/'):
            self.respond(404, {'error': 'route'})
            return
        try:
            try:
                size = int(self.headers.get('Content-Length', '-1'))
                if not 0 < size <= 65536:
                    raise ValueError
                body = json.loads(self.rfile.read(size))
            except (UnicodeError, ValueError) as exc:
                raise invalid('expected a short JSON object') from exc
            result = self.server.desk.run(self.path[6:], body)
        except Refusal as exc:
            self.respond(exc.status, exc.view())
        else:
            self.respond(200, result)

"""Pick one print per Suikoden hero.

    python3 tools/suikoden/pick.py            # opens http://localhost:8765

Choices are saved as you click to tools/suikoden/choices.json (tracked in git).
"""
import json
import os
import sys
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '../../v2/design/samples/suikoden'))
CHOICES = os.path.join(HERE, 'choices.json')
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765


def load_choices():
    try:
        with open(CHOICES) as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ('/', '/picker'):
            with open(os.path.join(HERE, 'picker.html'), 'rb') as f:
                body = f.read()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write(body)
        elif self.path == '/api/data':
            with open(os.path.join(ROOT, 'manifest.json')) as f:
                manifest = json.load(f)
            with open(os.path.join(ROOT, 'heroes.json')) as f:
                heroes = json.load(f)
            self.send_json({'manifest': manifest, 'heroes': heroes, 'choices': load_choices()})
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != '/api/choice':
            return self.send_json({'error': 'not found'}, 404)
        data = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        choices = load_choices()
        hero = data['hero']
        if data.get('file'):
            entry = {'file': data['file']}
            if data.get('note'):
                entry['note'] = data['note']
            choices[hero] = entry
        else:
            choices.pop(hero, None)
        tmp = CHOICES + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(dict(sorted(choices.items())), f, ensure_ascii=False, indent=1)
        os.replace(tmp, CHOICES)
        self.send_json({'ok': True, 'count': len(choices)})


if __name__ == '__main__':
    url = f'http://localhost:{PORT}/'
    print(f'Picker running at {url}  (Ctrl+C to stop)\nSaving to {CHOICES}')
    webbrowser.open(url)
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()

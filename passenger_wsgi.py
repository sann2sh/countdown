import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from a2wsgi import ASGIMiddleware
from main import app

_pid = None
_wsgi_app = None


def application(environ, start_response):
    """Lazily initialize ASGIMiddleware per worker process after fork()."""
    global _pid, _wsgi_app
    pid = os.getpid()
    if _wsgi_app is None or _pid != pid:
        _wsgi_app = ASGIMiddleware(app)
        _pid = pid
    return _wsgi_app(environ, start_response)

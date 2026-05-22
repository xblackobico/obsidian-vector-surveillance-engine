import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if __name__ == '__main__':
    raise SystemExit(subprocess.call([sys.executable, '-m', 'uvicorn', 'api.main:app', '--reload', '--host', '127.0.0.1', '--port', '8000'], cwd=ROOT))

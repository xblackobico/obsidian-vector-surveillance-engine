import os
import sys
import time
import shutil
import webbrowser
import subprocess
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT / "frontend"
API_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://127.0.0.1:5173"

def is_windows() -> bool:
    return os.name == "nt"

def run_command_live(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, check=True)

def start_background(cmd, cwd=None):
    creationflags = subprocess.CREATE_NEW_CONSOLE if is_windows() else 0
    return subprocess.Popen(cmd, cwd=cwd, creationflags=creationflags)

def wait_for_url(url: str, timeout: int = 60) -> bool:
    import urllib.request
    start = time.time()
    while time.time() - start < timeout:
      try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            if 200 <= resp.status < 500:
                return True
      except Exception:
        time.sleep(1)
    return False

def check_file_exists(path: Path, label: str):
    if not path.exists():
        print(f"[ERROR] Missing {label}: {path}")
        sys.exit(1)

def is_port_open(port: int) -> bool:
    s = socket.socket()
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()

def install_python_requirements():
    req_file = ROOT / "requirements.txt"
    check_file_exists(req_file, "requirements.txt")
    print("[INFO] Installing Python requirements...")
    run_command_live([sys.executable, "-m", "pip", "install", "-r", str(req_file)])

def install_frontend_requirements():
    package_json = FRONTEND_DIR / "package.json"
    check_file_exists(package_json, "frontend/package.json")
    npm_cmd = shutil.which("npm")
    if not npm_cmd:
        print("[ERROR] npm is not installed or not on PATH.")
        sys.exit(1)
    print("[INFO] Installing frontend packages...")
    run_command_live([npm_cmd, "install"], cwd=str(FRONTEND_DIR))

def run_pipeline():
    pipeline_file = ROOT / "run_pipeline.py"
    check_file_exists(pipeline_file, "run_pipeline.py")
    print("[INFO] Running pipeline...")
    run_command_live([sys.executable, str(pipeline_file)])

def start_api():
    api_runner = ROOT / "run_api.py"
    print("[INFO] Starting API...")
    return start_background([sys.executable, str(api_runner)])

def start_frontend():
    npm_cmd = shutil.which("npm")
    if not npm_cmd:
        print("[ERROR] npm is not installed or not on PATH.")
        sys.exit(1)
    print("[INFO] Starting frontend...")
    return start_background([npm_cmd, "run", "dev", "--", "--host", "127.0.0.1", "--port", "5173", "--strictPort"], cwd=str(FRONTEND_DIR))


def start_scheduler():
    scheduler_runner = ROOT / "run_scheduler.py"
    check_file_exists(scheduler_runner, "run_scheduler.py")
    print("[INFO] Starting smart refresh scheduler...")
    return start_background([sys.executable, str(scheduler_runner)])

def main():
    print("=" * 60)
    print("OBSIDIAN VECTOR — FULL SYSTEM LAUNCHER")
    print("=" * 60)
    check_file_exists(ROOT / "requirements.txt", "requirements.txt")
    check_file_exists(FRONTEND_DIR, "frontend folder")
    first_time = input("Install/update requirements first? (y/n): ").strip().lower()
    if first_time == "y":
        install_python_requirements()
        install_frontend_requirements()
    refresh_data = input("Run fresh pipeline before launch? (y/n): ").strip().lower()
    if refresh_data == "y":
        run_pipeline()

    if is_port_open(8000):
        print('[WARNING] Port 8000 already in use. Close old API processes first if needed.')
    if is_port_open(5173):
        print('[WARNING] Port 5173 already in use. Close old frontend processes first if needed.')

    api_proc = start_api()
    print("[INFO] Waiting for API to come online...")
    if not wait_for_url(f"{API_URL}/health", timeout=45):
        print("[ERROR] API did not start successfully.")
        try: api_proc.terminate()
        except Exception: pass
        sys.exit(1)

    frontend_proc = start_frontend()
    print("[INFO] Waiting for frontend to come online...")
    if not wait_for_url(FRONTEND_URL, timeout=90):
        print("[ERROR] Frontend did not start on 5173. Check the frontend terminal.")
        sys.exit(1)

    scheduler_proc = None
    start_refresh_daemon = input("Start smart refresh daemon after launch? (y/n): ").strip().lower()
    if start_refresh_daemon == "y":
        scheduler_proc = start_scheduler()

    print("[INFO] Opening browser...")
    webbrowser.open(FRONTEND_URL)
    print(f"[SUCCESS] System started. Frontend: {FRONTEND_URL} | API: {API_URL}")
    try:
        while True:
            time.sleep(2)
            if api_proc.poll() is not None:
                print("[WARNING] API process has stopped.")
                break
            if frontend_proc.poll() is not None:
                print("[WARNING] Frontend process has stopped.")
                break
    except KeyboardInterrupt:
        print("\n[INFO] Stopping launcher...")
    finally:
        processes = [(api_proc, "API"), (frontend_proc, "Frontend")]
        if scheduler_proc is not None:
            processes.append((scheduler_proc, "Scheduler"))
        for proc, name in processes:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    print(f"[INFO] {name} stopped.")
            except Exception:
                pass

if __name__ == "__main__":
    main()

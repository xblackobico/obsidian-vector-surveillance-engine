import os
import sys
import subprocess
import socket

PORTS_TO_CHECK = [5173, 8000, 8501]
PROCESS_NAMES = [
    "node.exe",
    "uvicorn.exe",
    "python.exe",
    "pythonw.exe",
]


def is_windows():
    return os.name == "nt"


def kill_port_windows(port: int):
    try:
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True,
            text=True,
            check=False
        )
        lines = result.stdout.splitlines()
        pids = set()

        for line in lines:
            if f":{port}" in line and "LISTENING" in line:
                parts = line.split()
                if parts:
                    pids.add(parts[-1])

        for pid in pids:
            if pid and pid != "0":
                subprocess.run(["taskkill", "/PID", pid, "/F"], check=False)
                print(f"[INFO] Stopped process on port {port} (PID {pid})")
    except Exception as e:
        print(f"[WARNING] Could not stop port {port}: {e}")


def kill_by_name_windows(name: str):
    try:
        subprocess.run(["taskkill", "/IM", name, "/F"], check=False)
    except Exception as e:
        print(f"[WARNING] Could not stop process {name}: {e}")


def port_is_open(port: int) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(0.5)
    try:
        return sock.connect_ex(("127.0.0.1", port)) == 0
    finally:
        sock.close()


def main():
    print("=" * 50)
    print("OBSIDIAN VECTOR — STOP ALL")
    print("=" * 50)

    if not is_windows():
        print("[ERROR] This script is currently prepared for Windows local use.")
        sys.exit(1)

    print("[INFO] Attempting to stop known app ports...")
    for port in PORTS_TO_CHECK:
        if port_is_open(port):
            kill_port_windows(port)
        else:
            print(f"[INFO] Port {port} is not currently in use.")

    print("[INFO] Attempting to stop common related processes...")
    for name in PROCESS_NAMES:
        kill_by_name_windows(name)

    print("[SUCCESS] Stop routine completed.")
    print("If any terminal windows are still open, you can close them manually.")


if __name__ == "__main__":
    main()

import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

LAUNCHER_DIR = Path(__file__).resolve().parent
ROOT = LAUNCHER_DIR.parent
VENV_DIR = ROOT / ".venv"
REQ_FILE = ROOT / "requirements.txt"
ENV_FILE = ROOT / ".env"
ENV_EXAMPLE = ROOT / ".env.example"
RUN_SCRIPT = ROOT / "run.py"

HOST = os.environ.get("PSGBOA_HOST", "127.0.0.1")
PORT = int(os.environ.get("PSGBOA_PORT", "8000"))
URL = f"http://{HOST}:{PORT}"


def venv_python() -> Path:
    if platform.system().lower() == "windows":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def ensure_env() -> None:
    if not ENV_FILE.exists() and ENV_EXAMPLE.exists():
        shutil.copyfile(ENV_EXAMPLE, ENV_FILE)


def ensure_venv() -> Path:
    py = venv_python()
    if not py.exists():
        subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)
        py = venv_python()
        if REQ_FILE.exists():
            subprocess.run([str(py), "-m", "pip", "install", "--upgrade", "pip"], check=True)
            subprocess.run([str(py), "-m", "pip", "install", "-r", str(REQ_FILE)], check=True)
    return py


def wait_for_server(timeout: float = 20.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(URL, timeout=1.0) as resp:
                if resp.status < 500:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            time.sleep(0.25)
    return False


def main() -> int:
    if not RUN_SCRIPT.exists():
        print(f"Missing {RUN_SCRIPT}", file=sys.stderr)
        return 1

    ensure_env()
    py = ensure_venv()

    env = os.environ.copy()
    env.setdefault("HOST", HOST)
    env.setdefault("PORT", str(PORT))

    proc = subprocess.Popen([str(py), str(RUN_SCRIPT)], cwd=str(ROOT), env=env)
    try:
        if wait_for_server():
            webbrowser.open(URL)
        return proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())

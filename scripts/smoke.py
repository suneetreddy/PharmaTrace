"""Start local services against an isolated temporary database."""
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen


def main():
    with tempfile.TemporaryDirectory() as temp:
        env = os.environ.copy()
        env["PHARMATRACE_DB"] = f"sqlite:///{Path(temp) / 'smoke.db'}"
        env["PYTHONPATH"] = str(Path.cwd())
        commands = [
            (["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "18765"], "http://127.0.0.1:18765/health"),
            (["-m", "streamlit", "run", "app/frontend/main.py", "--server.address", "127.0.0.1",
              "--server.port", "18766", "--server.headless", "true"], "http://127.0.0.1:18766/_stcore/health"),
        ]
        for args, url in commands:
            process = subprocess.Popen([sys.executable, *args], env=env)
            try:
                for _ in range(60):
                    if process.poll() is not None:
                        raise RuntimeError(f"Service exited: {args[1]}")
                    try:
                        with urlopen(url, timeout=1) as response:
                            if response.status == 200:
                                print(f"Ready: {url}")
                                break
                    except OSError:
                        time.sleep(0.5)
                else:
                    raise RuntimeError(f"Startup timed out: {url}")
            finally:
                process.terminate()
                process.wait(timeout=15)


if __name__ == "__main__":
    main()

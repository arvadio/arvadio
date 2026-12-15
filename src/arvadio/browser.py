"""Open a URL without attaching desktop browser processes to the user's terminal."""

import subprocess
import sys
import webbrowser


def open_url(url: str) -> bool:
    try:
        result = subprocess.run(
            [sys.executable, "-m", "arvadio.browser", url],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
            check=False,
        )
        opened = result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        opened = False
    if not opened:
        print(
            f"Your browser didn't confirm it opened. Paste this address into your browser: {url}",
            file=sys.stderr,
        )
    return opened


if __name__ == "__main__":
    sys.exit(0 if webbrowser.open(sys.argv[1]) else 1)

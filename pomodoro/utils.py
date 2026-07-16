import subprocess
import shlex

DEFAULT_CONFIG = {
    "work": 25,
    "short_break": 5,
    "long_break": 15,
    "cycles": 4,
}


def send_notification(title, message):
    """Send macOS desktop notification via osascript."""
    script = f'display notification {shlex.quote(message)} with title {shlex.quote(title)}'
    subprocess.run(["osascript", "-e", script], capture_output=True)


def play_bell():
    """Play terminal bell sound."""
    print("\a", end="", flush=True)

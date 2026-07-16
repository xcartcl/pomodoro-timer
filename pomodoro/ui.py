import sys
import threading

from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table
from rich.text import Text
from rich.align import Align
from rich.style import Style
from rich.console import Console, Group

from pomodoro.timer import Phase

# Dark theme colors matching the reference image
DARK_BG = "#1e1d28"
ACCENT = "#d3906e"
ACCENT_LIGHT = "#f0b090"
ACCENT_DIM = "#6b5a5a"
WHITE_SOFT = "#d0d0d0"
GRAY_MUTED = "#666666"

PHASE_STYLES = {
    Phase.WORK: {"label": "FOCUS TIME", "accent": ACCENT, "accent_light": ACCENT_LIGHT},
    Phase.SHORT_BREAK: {"label": "SHORT BREAK", "accent": "#6ebd8e", "accent_light": "#8ed8a8"},
    Phase.LONG_BREAK: {"label": "LONG BREAK", "accent": "#6e9ebd", "accent_light": "#8eb8d8"},
}


def _make_rounded_bar(ratio, width=26):
    """Draw a pill-shaped progress bar: ●━━━━━━◉━━━━━━○"""
    filled = int(ratio * (width - 2))
    unfilled = width - 2 - filled
    return "●" + "━" * filled + "◉" + "━" * unfilled + "○"


class PomodoroUI:
    def __init__(self):
        self._phase = Phase.WORK
        self._remaining = 0
        self._total = 1
        self._completed = 0
        self._current_cycle = 0
        self._cycles = 4
        self._paused = False
        self._key = None
        self._lock = threading.Lock()

    def _getch(self):
        if not sys.stdin.isatty():
            return ""
        fd = sys.stdin.fileno()
        old = None
        try:
            import tty, termios
            old = termios.tcgetattr(fd)
            tty.setraw(fd)
            return sys.stdin.read(1)
        except termios.error:
            return ""
        finally:
            if old is not None:
                try:
                    termios.tcsetattr(fd, termios.TCSADRAIN, old)
                except termios.error:
                    pass

    def _key_listener(self):
        try:
            while True:
                ch = self._getch()
                with self._lock:
                    self._key = ch
                    if ch == "q":
                        break
        except Exception:
            pass

    def start_listener(self):
        t = threading.Thread(target=self._key_listener, daemon=True)
        t.start()

    def get_key(self):
        with self._lock:
            k = self._key
            self._key = None
            return k

    def update(self, remaining, total, phase, completed=0, current_cycle=0, cycles=4, paused=False):
        self._remaining = remaining
        self._total = total
        self._phase = phase
        self._completed = completed
        self._current_cycle = current_cycle
        self._cycles = cycles
        self._paused = paused

    def _build_layout(self):
        ps = PHASE_STYLES.get(self._phase, PHASE_STYLES[Phase.WORK])

        # Phase label
        phase_text = Text()
        phase_text.append(ps["label"], style=Style(color=ps["accent_light"], bold=True))
        if self._paused:
            phase_text.append("  (PAUSED)", style=Style(color="yellow"))

        # Time display - large format
        mins, secs = divmod(int(self._remaining), 60)
        time_str = f"{mins:02d}:{secs:02d}"

        # Progress ratio
        ratio = 1 - (self._remaining / self._total) if self._total > 0 else 0

        # Draw pill progress bar
        bar = _make_rounded_bar(ratio)
        bar_color = ps["accent"]
        bar_text = Text(bar, style=Style(color=bar_color))

        # Build the timer table
        timer_table = Table.grid(padding=(0, 0))
        timer_table.add_column(justify="center")

        timer_table.add_row("")  # spacer
        timer_table.add_row(Align.center(phase_text))
        timer_table.add_row("")  # spacer
        timer_table.add_row(
            Align.center(
                Text(time_str, style=Style(color=ps["accent_light"], bold=True), no_wrap=True),
            )
        )
        timer_table.add_row(Align.center(bar_text))
        timer_table.add_row("")  # spacer

        # Session info row
        cycle_count = self._current_cycle % self._cycles
        if cycle_count == 0 and self._current_cycle > 0:
            cycle_count = self._cycles
        elif self._current_cycle == 0:
            cycle_count = 0

        # Dot indicators for session progress
        dots = ""
        for i in range(self._cycles):
            if i < cycle_count:
                dots += "● "
            else:
                dots += "○ "
        dots = dots.strip()

        info_line = Text()
        info_line.append(f"{dots}", style=Style(color=ps["accent"]))
        info_line.append("  ")
        info_line.append(f"completed: {self._completed}", style=Style(color=GRAY_MUTED))
        timer_table.add_row(Align.center(info_line))
        timer_table.add_row("")  # spacer

        # Controls
        controls = Text()
        controls.append("[p] ", style=Style(color=ACCENT_DIM))
        controls.append("pause  ", style=Style(color=WHITE_SOFT))
        controls.append("[s] ", style=Style(color=ACCENT_DIM))
        controls.append("skip  ", style=Style(color=WHITE_SOFT))
        controls.append("[q] ", style=Style(color=ACCENT_DIM))
        controls.append("quit", style=Style(color=WHITE_SOFT))
        timer_table.add_row(Align.center(controls))

        # Wrap in a rounded panel with dark background
        panel = Panel(
            Align.center(timer_table, vertical="middle"),
            style=Style(color=ps["accent"], bgcolor=DARK_BG),
            border_style=Style(color=ACCENT_DIM),
            padding=(1, 4),
            width=50,
            height=18,
        )
        return panel

    def render(self):
        return self._build_layout()

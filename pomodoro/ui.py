import sys
import threading

from rich.layout import Layout
from rich.panel import Panel
from rich.progress import BarColumn, Progress
from rich.table import Table
from rich.text import Text
from rich.live import Live
from rich.align import Align

from pomodoro.timer import Phase

PHASE_COLORS = {
    Phase.WORK: "bold red",
    Phase.SHORT_BREAK: "bold green",
    Phase.LONG_BREAK: "bold blue",
}

PHASE_HEADERS = {
    Phase.WORK: "FOCUS TIME",
    Phase.SHORT_BREAK: "SHORT BREAK",
    Phase.LONG_BREAK: "LONG BREAK",
}


class PomodoroUI:
    def __init__(self):
        self._phase = Phase.WORK
        self._remaining = 0
        self._total = 0
        self._completed = 0
        self._current_cycle = 0
        self._cycles = 4
        self._paused = False
        self._key = None
        self._lock = threading.Lock()

    def _getch(self):
        """Read a single keypress without echo."""
        fd = sys.stdin.fileno()
        old = None
        try:
            import tty, termios
            old = termios.tcgetattr(fd)
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            if old is not None:
                termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def _key_listener(self):
        """Thread target: listen for keypresses."""
        while True:
            ch = self._getch()
            with self._lock:
                self._key = ch
                if ch == "q":
                    break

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
        layout = Layout(size=12)

        phase_color = PHASE_COLORS.get(self._phase, "white")
        phase_header = PHASE_HEADERS.get(self._phase, "UNKNOWN")

        # Phase header
        status = Text()
        status.append(phase_header, style=phase_color)
        status.append(" (PAUSED)" if self._paused else "", style="bold yellow")
        header = Panel(Align.center(status), style=phase_color)

        # Timer display
        mins, secs = divmod(self._remaining, 60)
        time_str = f"{mins:02d}:{secs:02d}"

        progress = Progress(
            BarColumn(bar_width=None),
            expand=True,
        )
        if self._total > 0:
            completed_frac = 1 - (self._remaining / self._total)
            progress.add_task("", total=1, completed=completed_frac)

        timer_table = Table.grid(padding=1)
        timer_table.add_column(justify="center")
        timer_table.add_row(
            Align.center(Text(time_str, style=f"{phase_color} bold", no_wrap=True))
        )
        timer_table.add_row(Align.center(progress))

        timer_panel = Panel(timer_table, style=phase_color)

        # Footer stats
        cycle_info = f"Completed: {self._completed}  |  Cycle: {self._current_cycle % self._cycles}/{self._cycles}"
        controls = "[p] pause  [r] resume  [s] skip  [q] quit"
        footer = Panel(Align.center(f"{cycle_info}    |    {controls}"))

        layout.split_column(header, timer_panel, footer)
        return layout

    def render(self):
        return self._build_layout()

import asyncio
import sys
import termios
import tty
import traceback

import click
from rich.live import Live
from rich.table import Table
from rich import print as rprint

from pomodoro.timer import PomodoroTimer, TimerConfig, Phase
from pomodoro.ui import PomodoroUI
from pomodoro.storage import record_session, get_stats
from pomodoro.utils import send_notification, play_bell


@click.group(invoke_without_command=True)
@click.option("--work", default=25, help="Work duration in minutes")
@click.option("--short-break", default=5, help="Short break duration in minutes")
@click.option("--long-break", default=15, help="Long break duration in minutes")
@click.option("--cycles", default=4, help="Work sessions before a long break")
@click.pass_context
def main(ctx, work, short_break, long_break, cycles):
    """A terminal-based Pomodoro Timer."""
    if ctx.invoked_subcommand is None:
        config = TimerConfig(
            work_minutes=work,
            short_break_minutes=short_break,
            long_break_minutes=long_break,
            cycles=cycles,
        )
        try:
            asyncio.run(_run_timer(config))
        except KeyboardInterrupt:
            pass


async def _run_timer(config):
    """Run the pomodoro timer with live UI."""
    timer = PomodoroTimer(config)
    ui = PomodoroUI()
    completed_count = 0
    stdin_fd = sys.stdin.fileno()

    # Save original terminal settings
    old_term = None
    if sys.stdin.isatty():
        old_term = termios.tcgetattr(stdin_fd)
        tty.setcbreak(stdin_fd)

    def on_complete():
        nonlocal completed_count
        completed_count += 1
        record_session()
        send_notification("Pomodoro", "Good job! Session complete.")
        play_bell()

    timer.on_complete = on_complete

    # Patch _next_phase for break/work notifications
    original_next = timer._next_phase

    def patched_next():
        phase = original_next()
        if phase != Phase.WORK:
            name = "long" if phase == Phase.LONG_BREAK else "short"
            send_notification("Pomodoro", f"Time for a {name} break!")
        else:
            send_notification("Pomodoro", "Break is over. Time to focus!")
        play_bell()
        return phase

    timer._next_phase = patched_next

    def on_tick(remaining, total, phase):
        ui.update(remaining, total, phase,
                  completed=completed_count,
                  current_cycle=timer.current_cycle,
                  cycles=config.cycles,
                  paused=timer.paused)

    timer.on_tick = on_tick

    try:
        with Live(ui.render(), refresh_per_second=10, screen=True) as live:
            loop = asyncio.get_event_loop()

            # Set up async stdin reader for keyboard input
            loop.add_reader(stdin_fd, _on_stdin, timer)

            async def ui_updater():
                while timer.running:
                    live.update(ui.render())
                    await asyncio.sleep(0.1)

            await asyncio.gather(
                timer.run(),
                ui_updater(),
            )

            loop.remove_reader(stdin_fd)
    finally:
        # Restore terminal settings
        if old_term is not None:
            try:
                termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_term)
            except termios.error:
                pass


def _on_stdin(timer):
    """Called by asyncio when data is available on stdin."""
    try:
        ch = sys.stdin.read(1)
        if ch == "p":
            timer.pause()
        elif ch == "r":
            timer.resume()
        elif ch == "s":
            timer.skip()
        elif ch == "q":
            timer.stop()
    except (OSError, termios.error):
        pass


@main.command()
def stat():
    """Show pomodoro statistics."""
    stats = get_stats(days=7)
    if not stats:
        rprint("[yellow]No pomodoro sessions recorded yet.[/yellow]")
        return

    table = Table(title="Pomodoro Statistics (Last 7 days)")
    table.add_column("Date", style="cyan")
    table.add_column("Sessions", style="green", justify="right")

    total = 0
    for date_str, count in stats.items():
        table.add_row(date_str, str(count))
        total += count

    table.add_row("", "")
    table.add_row("[bold]Total[/bold]", str(total), style="bold")
    rprint(table)


if __name__ == "__main__":
    main()

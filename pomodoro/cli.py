import asyncio
import sys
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
        except Exception as e:
            rprint(f"\n[red]Error:[/red] {e}")
            traceback.print_exc()
            sys.exit(1)


async def _run_timer(config):
    """Run the pomodoro timer with live UI."""
    timer = PomodoroTimer(config)
    ui = PomodoroUI()
    completed_count = 0

    # Start keyboard listener thread
    ui.start_listener()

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

    with Live(ui.render(), refresh_per_second=10, screen=True) as live:
        async def ui_updater():
            while timer.running:
                ui.update(
                    remaining=timer.remaining,
                    total=timer.total,
                    phase=timer.phase,
                    completed=completed_count,
                    current_cycle=timer.current_cycle,
                    cycles=config.cycles,
                    paused=timer.paused,
                )
                live.update(ui.render())
                await asyncio.sleep(0.1)

        async def input_handler():
            while timer.running:
                key = ui.get_key()
                if key == "p":
                    timer.pause()
                elif key == "r":
                    timer.resume()
                elif key == "s":
                    timer.skip()
                elif key == "q":
                    timer.stop()
                    break
                await asyncio.sleep(0.05)

        await asyncio.gather(
            timer.run(),
            ui_updater(),
            input_handler(),
        )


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

import asyncio
from enum import Enum
from dataclasses import dataclass


class Phase(Enum):
    WORK = "WORK"
    SHORT_BREAK = "SHORT BREAK"
    LONG_BREAK = "LONG BREAK"


@dataclass
class TimerConfig:
    work_minutes: int = 25
    short_break_minutes: int = 5
    long_break_minutes: int = 15
    cycles: int = 4  # long break after this many work sessions


class PomodoroTimer:
    def __init__(self, config: TimerConfig = None):
        self.config = config or TimerConfig()
        self.phase = Phase.WORK
        self.remaining = 0
        self.total = 0
        self.current_cycle = 0  # completed work sessions in current set
        self.running = False
        self.paused = False
        self._stop_event = asyncio.Event()
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # not paused initially

        # callbacks
        self.on_tick = None       # fn(remaining, total, phase)
        self.on_phase_change = None  # fn(phase, duration)
        self.on_complete = None   # fn()
        self.on_cycle_update = None  # fn(current_cycle)

    def _phase_duration(self):
        if self.phase == Phase.WORK:
            return self.config.work_minutes * 60
        elif self.phase == Phase.SHORT_BREAK:
            return self.config.short_break_minutes * 60
        else:
            return self.config.long_break_minutes * 60

    def _next_phase(self):
        if self.phase == Phase.WORK:
            self.current_cycle += 1
            if self.on_cycle_update:
                self.on_cycle_update(self.current_cycle)
            if self.current_cycle % self.config.cycles == 0:
                return Phase.LONG_BREAK
            return Phase.SHORT_BREAK
        else:
            return Phase.WORK

    async def run(self):
        """Main timer loop. Runs phases until stopped."""
        self.running = True
        self._stop_event.clear()

        while self.running:
            duration = self._phase_duration()
            self.total = duration
            self.remaining = duration
            self.paused = False
            self._pause_event.set()

            if self.on_phase_change:
                self.on_phase_change(self.phase, duration)

            await self._countdown()

            if not self.running:
                break

            # Phase complete
            if self.phase == Phase.WORK:
                if self.on_complete:
                    self.on_complete()

            self.phase = self._next_phase()

        self.running = False

    async def _countdown(self):
        """Count down second by second."""
        while self.remaining > 0 and self.running:
            await self._pause_event.wait()
            if self.on_tick:
                self.on_tick(self.remaining, self.total, self.phase)
            await asyncio.sleep(1)
            if self.running and not self._stop_event.is_set():
                self.remaining -= 1

    def pause(self):
        if self.running and not self.paused:
            self.paused = True
            self._pause_event.clear()

    def resume(self):
        if self.running and self.paused:
            self.paused = False
            self._pause_event.set()

    def skip(self):
        """Skip current phase immediately."""
        self.remaining = 0

    def stop(self):
        self.running = False
        self._stop_event.set()
        self._pause_event.set()

"""The MCP Portal's log files (Z 2.20.25.64, Luis 2026-12-19): ONE file per run, the last TWO runs kept, with stable names (no version, no date in the name; the date and time are inside every line).

A new run moves the file of the run before to the previous name (replacing the one that was there: the oldest run is gone) and starts a fresh current one, so a debugging session after a stop and a start can read
both. Plain Python: nothing here is a timer, a thread or a watcher."""
import datetime
from pathlib import Path

CURRENT = 'mcp_portal_{port}_current.log'                        # one pair per port: several portals may run at once
PREVIOUS = 'mcp_portal_{port}_previous.log'
ENDED = 'MCP Portal run ended'
UNCLEAN = 'The run before did NOT end by its own close (it was killed or crashed): its last lines are in the previous log.'


class RunLog:
    def __init__(self, folder, port):
        self.folder = Path(folder)
        self.current = self.folder / CURRENT.format(port=port)
        self.previous = self.folder / PREVIOUS.format(port=port)
        self.handle = None

    def begin(self):
        """Start this run's file. The file of the last run becomes the previous one."""
        self.folder.mkdir(parents=True, exist_ok=True)
        self.last_run_ended = True
        if self.current.is_file():
            lines = self.current.read_text(encoding='utf-8', errors='replace').splitlines()
            self.last_run_ended = bool(lines) and lines[-1].endswith(ENDED)
            self.current.replace(self.previous)
        self.handle = open(self.current, 'w', encoding='utf-8')
        self.write('MCP Portal run started')
        if not self.last_run_ended:
            self.write(UNCLEAN)

    def write(self, text):
        """One line, with its date and time inside. Written and flushed at once, so a crash loses nothing."""
        if self.handle is None:
            raise RuntimeError('The portal log was not begun.')
        self.handle.write(f'{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  {text}\n')
        self.handle.flush()

    def end(self):
        if self.handle is not None:
            self.write(ENDED)
            self.handle.close()
            self.handle = None

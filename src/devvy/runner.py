"""Run a command below a progress line.

The frames, their speed and the smooth bar are from cli-kit
(https://github.com/benjilx/cli-kit, MIT, (c) 2026 Ben Gordon).
"""

import os
import re
import subprocess
import time
from typing import Iterator, List, Optional

from rich.console import Console
from rich.progress import Progress, ProgressColumn, Task
from rich.text import Text

from .lang import L

BAR_WIDTH = 26
BAR_MIN = 8
PARTS = ["", "▏", "▎", "▍", "▌", "▋", "▊", "▉"]

# kind of work -> (seconds per frame, frames)
SPINNERS = {
    "installing": (
        0.1,
        ["▁▁▁▁", "▔▁▁▁", "▀▁▁▁", "▄▁▁▁", "▄▔▁▁", "▄▀▁▁", "▄▄▁▁", "▄▄▔▁"]
        + ["▄▄▀▁", "▄▄▄▁", "▄▄▄▔", "▄▄▄▀", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄"],
    ),
    "compiling": (
        0.1,
        ["▌  ▐", "▌  ▐", "▌  ▐", "▐  ▌", " ▌▐ ", " ▐▌ ", " ▐▌ ", " ▐▌ "],
    ),
}

# Cargo's own progress: "Building [====>    ] 12/45: syn, serde"
CARGO_PROGRESS = re.compile(r"^\s*Building \[[=> ]*\] (\d+)/(\d+)(?:: (.*))?$")
CARGO_ENV = {
    "CARGO_TERM_PROGRESS_WHEN": "always",
    "CARGO_TERM_PROGRESS_WIDTH": "100",
    "CARGO_TERM_COLOR": "always",
}


class Line(ProgressColumn):
    """Spinner, label, bar, time and detail on one line that never wraps.

    The bar grows by eighths of a character and is left out while the total is
    unknown. On a narrow terminal the detail goes first, then the bar gets shorter.
    """

    def __init__(self, console: Console, kind: str):
        super().__init__()
        self.console = console
        self.interval, self.frames = SPINNERS[kind]

    def render(self, task: Task) -> Text:
        room = self.console.width - 1
        elapsed = task.elapsed or 0
        line = Text(no_wrap=True)
        line.append(self.frames[int(elapsed / self.interval) % len(self.frames)], "cyan")
        line.append(f"  {task.description}")
        time_spent = f"  {int(elapsed) // 60}:{int(elapsed) % 60:02d}"
        if task.total:
            share = min(task.completed / task.total, 1)
            tail = f" {int(share * 100):3d}%  {int(task.completed)}/{int(task.total)}"
            size = room - line.cell_len - len(tail) - len(time_spent) - 2
            size = max(BAR_MIN, min(BAR_WIDTH, size))
            eighths = int(share * size * 8)
            filled = "█" * (eighths // 8) + PARTS[eighths % 8]
            line.append("  ")
            line.append(filled, "cyan")
            line.append("·" * (size - len(filled)), "dim")
            line.append(tail)
        line.append(time_spent, "dim")
        detail = Text("  " + task.fields["detail"], "dim")
        if task.fields["detail"] and room - line.cell_len >= 8:
            detail.truncate(room - line.cell_len, overflow="ellipsis")
            line.append_text(detail)
        line.truncate(room, overflow="ellipsis")
        return line


def _lines(stream) -> Iterator[str]:
    """Lines ended by a newline or, for progress output, by a carriage return."""
    rest = b""
    while True:
        chunk = os.read(stream.fileno(), 4096)
        if not chunk:
            break
        *lines, rest = re.split(rb"\r\n|\n|\r", rest + chunk)
        for line in lines:
            yield line.decode("utf-8", "replace")
    if rest:
        yield rest.decode("utf-8", "replace")


def _is_live(console: Console) -> bool:
    return (
        console.is_terminal
        and not console.is_dumb_terminal
        and not os.environ.get("CI")
    )


def run(console: Console, commands: List[List[str]], kind: str, label: str) -> None:
    """Run the commands one after the other; a failure does not stop the next one.

    What they print goes above the progress line. Only for commands that never ask
    anything, because their output is read through a pipe.
    """
    if not _is_live(console):
        for command in commands:
            subprocess.run(command)
        return

    started = time.monotonic()
    failed: Optional[int] = None
    with Progress(
        Line(console, kind),
        console=console,
        transient=True,
        refresh_per_second=10,
    ) as progress:
        several = len(commands) if len(commands) > 1 else None
        task = progress.add_task(label, total=several, detail="")
        for command in commands:
            if several:
                progress.update(task, detail=command[-1])
            code = _run_one(command, progress, task, counts=not several)
            failed = code if code else failed
            if several:
                progress.advance(task)

    seconds = time.monotonic() - started
    if failed is None:
        console.print(
            f"[success]✔[/success]  {label}  [dim]{seconds:.1f}s[/dim]", highlight=False
        )
    else:
        console.print(
            f"[warning]✘[/warning]  {label}  [dim]"
            f"{L('exit code', '終了コード')} {failed}, {seconds:.1f}s[/dim]",
            highlight=False,
        )


def _run_one(command: List[str], progress: Progress, task, counts: bool) -> int:
    child = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env={**os.environ, **CARGO_ENV},
    )
    try:
        for line in _lines(child.stdout):
            text = Text.from_ansi(line)
            found = CARGO_PROGRESS.match(text.plain.rstrip())
            if not found:
                if text.plain or not line:
                    progress.console.print(text)
            elif counts:
                progress.update(
                    task,
                    completed=int(found[1]),
                    total=int(found[2]),
                    detail=found[3] or "",
                )
    finally:
        # Ctrl+C reached the command as well: let it finish its own clean-up.
        child.stdout.close()
        code = child.wait()
    return code

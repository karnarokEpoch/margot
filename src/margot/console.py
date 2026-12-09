"""Central output hub for margot CLI.

All terminal output goes through this module. Provides consistent formatting
and routing (stdout vs stderr) for success, warnings, info, debug, and fatal messages.

Verbosity is controlled by two module-level flags:
  - _verbose: Enables info() output (high-level step logs).
  - _debug: Enables debug() output (low-level infra calls). Implies _verbose.
"""

from datetime import UTC, datetime
from inspect import stack
from json import dumps
from os.path import relpath
import sys

from rich.console import Console, RenderableType
from rich.table import Table
from rich.text import Text
from typer import Exit, prompt

# Module-level console instances (for testing, may be replaced with mocks)
_stdout: Console | None = None
_stderr: Console | None = None
_verbose: bool = False
_debug: bool = False
_json: bool = False
_no_color: bool = False


def _now_ms() -> str:
    """Current time as HH:MM:SS.mmm string."""
    now = datetime.now(tz=UTC).astimezone()
    return now.strftime("%H:%M:%S.") + f"{now.microsecond // 1000:03d}"


def _caller_location() -> str:
    """Walk the call stack to find the first frame outside console.py itself.

    Return a short module path like 'services/push' or 'infra/oci'.
    Strip the 'src/margot/' prefix and '.py' suffix.
    Return 'margot' as fallback.
    """
    for frame_info in stack()[2:]:  # skip _caller_location + the console fn itself
        filename = frame_info.filename
        if "console.py" in filename:
            continue
        # Try to make relative to src/margot/
        try:
            rel = relpath(filename)
            # Strip leading src/margot/ and .py
            rel = rel.replace("\\", "/")
            for prefix in ("src/margot/", "margot/"):
                if prefix in rel:
                    rel = rel.split(prefix, 1)[1]
                    break
            return rel.removesuffix(".py")
        except ValueError:
            return "margot"
    return "margot"


def _get_stdout() -> Console:
    """Get or create stdout Console using the current stream and color mode."""
    # Always create fresh to use current sys.stdout (important for test runners)
    return Console(file=sys.stdout, no_color=True if _no_color else None)


def _get_stderr() -> Console:
    """Get or create stderr Console using the current stream and color mode."""
    # Always create fresh to use current sys.stderr (important for test runners)
    return Console(file=sys.stderr, no_color=True if _no_color else None)


def read_stdin() -> str:
    """Read all of stdin at call time (uses current sys.stdin for test compatibility).

    Returns the raw string as read from sys.stdin, unstripped. The caller is responsible
    for stripping whitespace if needed. This deferred evaluation allows test runners
    (e.g. Typer CliRunner) to swap sys.stdin at call time.
    """
    return sys.stdin.read()


def prompt_secret(label: str) -> str:
    """Read one line from the terminal with echo off, writing ``label`` to stderr.

    Returns the raw line; the caller strips it. An empty line returns ``""`` instead of
    re-prompting. Ctrl-C or EOF raises click's ``Abort``, which Typer reports as ``Aborted.``.
    """
    return prompt(label, default="", show_default=False, hide_input=True, err=True, prompt_suffix=" ")


def set_verbose(enabled: bool) -> None:
    """Enable or disable verbose output (step-level info)."""
    global _verbose  # noqa: PLW0603
    _verbose = enabled


def set_debug(enabled: bool) -> None:
    """Enable debug output (infra-level detail, implies verbose).

    When enabled=True: sets both _debug and _verbose to True.
    When enabled=False: sets _debug to False but does NOT reset _verbose.
    """
    global _debug, _verbose  # noqa: PLW0603
    _debug = enabled
    if enabled:
        _verbose = True


def set_json(enabled: bool) -> None:
    """Enable or disable JSON error output mode for the active command."""
    global _json  # noqa: PLW0603
    _json = enabled


def is_json() -> bool:
    """Return True when fatal errors use the JSON error envelope."""
    return _json


def set_no_color(enabled: bool) -> None:
    """Enable or disable color suppression for Rich consoles."""
    global _no_color  # noqa: PLW0603
    _no_color = enabled


def is_no_color() -> bool:
    """Return True when Rich output is configured without color."""
    return _no_color


def is_verbose() -> bool:
    """Return True if verbose mode is active."""
    return _verbose


def is_debug() -> bool:
    """Return True if debug mode is active."""
    return _debug


def confirm(question: str) -> bool:
    """Ask a yes/no question on stderr and read one line from stdin.

    Only ``y`` and ``yes`` (any case) confirm. Anything else, including an empty line and EOF,
    is a no.
    """
    _get_stderr().print(question, end=" ", markup=False, highlight=False)
    answer = sys.stdin.readline()
    return answer.strip().lower() in {"y", "yes"}


def is_interactive() -> bool:
    """True when stdin is a terminal."""
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def success(message: str) -> None:
    """Print a green success message to stdout. Always shown."""
    _get_stdout().print(f"[green]{message}[/green]", highlight=False)


def print_json(data: dict | list) -> None:
    """Pretty-print a JSON-serializable object to stdout. Always shown."""
    _get_stdout().print(
        dumps(data, indent=2),
        markup=False,
        highlight=False,
        no_wrap=True,
        overflow="ignore",
        crop=False,
    )


def print_table(table: Table) -> None:
    """Print a rich Table to stdout. Always shown."""
    _get_stdout().print(table)


def print_renderable(renderable: RenderableType) -> None:
    """Print a rich renderable (Panel, Tree, Group, etc.) to stdout. Always shown."""
    _get_stdout().print(renderable)


def print_line(text: str) -> None:
    """Print one plain line to stdout, never wrapped, cropped or read as markup. Always shown.

    For values that must stay whole on one line, such as a directory a user copies.
    """
    _get_stdout().print(Text(text), no_wrap=True, overflow="ignore", crop=False)


def warning(message: str) -> None:
    """Print a yellow warning to stderr. Always shown."""
    if _debug:
        _get_stderr().print(
            f"[dim]{_now_ms()}[/dim] [yellow]warning:[/yellow] [dim cyan][{_caller_location()}][/dim cyan] {message}",
            highlight=False,
        )
    else:
        _get_stderr().print(f"[yellow]warning:[/yellow] {message}", highlight=False)


def info(message: str) -> None:
    """Print a dim info message to stderr. Only shown if verbose=True."""
    if not _verbose:
        return
    if _debug:
        _get_stderr().print(f"[dim]{_now_ms()} info: [{_caller_location()}] {message}[/dim]", highlight=False)
    else:
        _get_stderr().print(f"[dim]info: {message}[/dim]", highlight=False)


def debug(message: str) -> None:
    """Print a debug message to stderr. Only shown if debug=True."""
    if not _debug:
        return
    _get_stderr().print(f"[dim]{_now_ms()} debug: [{_caller_location()}] {message}[/dim]", highlight=False)


def fatal(message: str, code: int = 1, *, verbatim: bool = False) -> None:
    """Print an error to stderr and immediately exit with ``code``.

    JSON mode emits the stable machine-readable envelope; normal invocations retain
    the historical Rich-formatted ``Error:`` message. ``verbatim=True`` keeps each line of the message
    whole (no folding), for messages that carry paths a user must copy.
    """
    if _json:
        envelope = {"error": True, "code": code, "message": message}
        _get_stderr().print(
            dumps(envelope), markup=False, highlight=False, no_wrap=True, overflow="ignore", crop=False
        )
    elif verbatim:
        _get_stderr().print(
            f"[red]Error:[/red] {message}", highlight=False, no_wrap=True, overflow="ignore", crop=False
        )
    else:
        _get_stderr().print(f"[red]Error:[/red] {message}", highlight=False)
    raise Exit(code)


def finding(text: str, severity: str) -> None:
    """Print a validation finding line to stderr with color matching severity.

    Severity must be one of: 'ERROR' (red), 'WARNING' (yellow), 'INFO' (dim).
    The text is assumed to be already formatted and escaped; this function applies
    only the severity-specific color, with no prefix prepended.
    """
    style_map = {
        "ERROR": "red",
        "WARNING": "yellow",
        "INFO": "dim",
    }
    style = style_map.get(severity, "dim")
    _get_stderr().print(f"[{style}]{text}[/{style}]", highlight=False)


def section(label: str) -> None:
    """Print a section separator line to stderr in blue.

    Used for visual separation between schema sections in validation output.
    """
    separator = f"── {label} ──"
    _get_stderr().print(f"[blue]{separator}[/blue]", highlight=False)


def verdict(label: str, outcome: str, detail: str) -> None:
    """Print a validation verdict line to stdout with outcome-aware coloring.

    Renders:
    - label (e.g. "Schema A (Margo spec)") in white (neutral, header-like)
    - outcome (PASS/FAIL/advisory) in outcome-specific color:
      - PASS → green
      - FAIL → red
      - advisory → orange3 (but not printed as a word, just colors the detail)
    - detail (e.g. summary counts or advisory note) in the outcome color

    For "advisory" outcome, the detail already contains the advisory note string,
    so we just color the whole line in orange3 to indicate advisory status.

    Output goes to stdout (pipeable, like success()).
    """
    # Map outcome to appropriate color
    outcome_color_map = {
        "PASS": "green",
        "FAIL": "red",
        "advisory": "orange3",
    }
    outcome_color = outcome_color_map.get(outcome, "dim")

    # For advisory, don't print the word "advisory" - just color the detail
    if outcome == "advisory":
        line = f"[white]{label}[/white][dim]: [/dim][{outcome_color}]{detail}[/{outcome_color}]"
    else:
        # For PASS/FAIL, print the outcome word in color, then the detail
        line = f"[white]{label}[/white][dim]: [/dim][{outcome_color}]{outcome}[/{outcome_color}] — {detail}"

    _get_stdout().print(line, highlight=False)

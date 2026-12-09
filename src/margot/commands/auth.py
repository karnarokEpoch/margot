"""Auth commands: manage OCI registry credentials."""

from datetime import UTC, datetime
from typing import Annotated

from oras.auth import AuthenticationException
from requests.exceptions import RequestException
from rich.table import Table
from typer import Argument, Option, Typer

from margot import console
from margot.infra.credentials import CredentialsExpiredError
from margot.infra.oci import OciRegistryError
from margot.services import auth as auth_service

app = Typer(name="auth", help="Manage OCI registry credentials.", no_args_is_help=True)


def _format_expiry(expires_at: datetime) -> str:
    """Format time remaining until expiry as a human-readable string."""
    remaining = expires_at - datetime.now(tz=UTC)
    total_seconds = int(remaining.total_seconds())
    if total_seconds <= 0:
        return f"already expired ({expires_at.strftime('%Y-%m-%dT%H:%M:%SZ')})"
    hours, remainder = divmod(total_seconds, 3600)
    minutes = remainder // 60
    return f"{hours}h {minutes:02d}m (expires {expires_at.strftime('%Y-%m-%dT%H:%M:%SZ')})"


_STATUS_COLORS = {"VALID": "green", "EXPIRING": "yellow", "EXPIRED": "red"}


def _format_remaining(remaining_seconds: int) -> str:
    """Format a remaining-time duration (in seconds) as a human-readable string."""
    if remaining_seconds <= 0:
        return "expired"
    hours, remainder = divmod(remaining_seconds, 3600)
    minutes = remainder // 60
    return f"{hours}h {minutes:02d}m"


def _read_password(password: str | None, password_stdin: bool) -> str:
    """Return the raw password from the first source that applies. Caller strips it.

    Order: ``--password`` value, then piped stdin for ``--password-stdin``, then the hidden terminal prompt.
    The value is returned to the caller only and is never printed or logged here.
    """
    if password is not None:
        return password
    if password_stdin and not console.is_interactive():
        return console.read_stdin()
    return console.prompt_secret("Password:")


@app.command()
def login(
    registry: Annotated[str, Argument(help="Registry hostname (e.g. public.ecr.aws).")],
    username: Annotated[str | None, Option("--username", "-u", help="Username for authentication.")] = None,
    password: Annotated[
        str | None,
        Option(
            "--password",
            help=(
                "Registry password or token. Insecure: the value is visible in shell history and process lists. "
                "Prefer --password-stdin or the prompt."
            ),
        ),
    ] = None,
    password_stdin: Annotated[
        bool,
        Option(
            "--password-stdin",
            help="Read the password from stdin (piped input). On a terminal, prompts without echo.",
        ),
    ] = False,
    expiry_hours: Annotated[
        int | None,
        Option(
            "--expiry-hours",
            help="Save credential expiry to credentials file. Provide the number of hours until expiry (e.g. 12 for ECR).",
        ),
    ] = None,
) -> None:
    """Login to an OCI registry."""
    if not username:
        console.fatal("Username required. Use --username.", code=2)

    if password is not None and password_stdin:
        console.fatal("--password and --password-stdin are mutually exclusive.", code=2)

    if password is None and not password_stdin and not console.is_interactive():
        console.fatal(
            "Password required. Use --password, --password-stdin, or run in a terminal to be prompted.",
            code=2,
        )

    secret = _read_password(password, password_stdin).strip()
    if not secret:
        console.fatal("Empty password received.", code=2)

    if password is not None:
        console.warning(
            "A password given with --password is visible in shell history and process lists. "
            "Use --password-stdin (piped input) or the interactive prompt instead."
        )

    try:
        expires_at = auth_service.login(
            registry=registry,
            username=username,
            password=secret,
            expiry_hours=expiry_hours,
        )
        console.success(f"Logged in to {registry}.")
        if expires_at is not None:
            console.success(f"Token expires in {_format_expiry(expires_at)}")
    except (AuthenticationException, CredentialsExpiredError, OciRegistryError, PermissionError, RequestException) as e:
        console.fatal(f"Login failed: {e}", code=4)
    except Exception as e:  # noqa: BLE001
        console.fatal(f"Login failed: {e}", code=1)


@app.command()
def logout(
    registry: Annotated[str, Argument(help="Registry hostname (e.g. public.ecr.aws).")],
) -> None:
    """Logout from an OCI registry."""
    try:
        auth_service.logout(registry=registry)
        console.success(f"Logged out from {registry}.")
    except (AuthenticationException, CredentialsExpiredError, OciRegistryError, PermissionError, RequestException) as e:
        console.fatal(f"Logout failed: {e}", code=4)
    except Exception as e:  # noqa: BLE001
        console.fatal(f"Logout failed: {e}", code=1)


@app.command()
def status() -> None:
    """Show credential status for all tracked OCI registries."""
    result = auth_service.auth_status()

    if not result.tracked and not result.oras_only:
        console.success("No credentials tracked.")
        return

    table = Table(title="Registry Credential Status")
    table.add_column("Registry")
    table.add_column("Expires At")
    table.add_column("Remaining")
    table.add_column("Status")

    for entry in result.tracked:
        color = _STATUS_COLORS.get(entry.status, "white")
        remaining = _format_remaining(int(entry.remaining.total_seconds()))
        table.add_row(
            entry.hostname,
            entry.expires_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
            remaining,
            f"[{color}]{entry.status}[/{color}]",
        )

    for hostname in result.oras_only:
        table.add_row(hostname, "-", "present but expiry unknown", "[cyan]UNKNOWN[/cyan]")

    console.print_table(table)

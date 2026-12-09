"""E2E tests for auth command via CLI."""

from datetime import UTC, datetime, timedelta
from typing import Any

from oras.auth import AuthenticationException
from pytest import mark
from typer.testing import CliRunner

from margot.domain.auth import AuthStatusResult, TrackedRegistryStatus
from margot.main import app

runner = CliRunner()

# Distinctive values so that a leak of any password source is visible in the assertions.
PIPE_MARKER = "Pipe-Marker-132"
FLAG_MARKER = "Flag-Marker-132"
PROMPT_MARKER = "Prompt-Marker-132"
POSITIONAL_MARKER = "Positional-Marker-132"


def _set_terminal(mocker: Any, is_terminal: bool) -> None:
    """Make console.is_interactive() report whether stdin is a terminal."""
    mocker.patch("margot.console.is_interactive", return_value=is_terminal)


def _login_args(*extra: str) -> list[str]:
    """Build the login argument list for the test registry and username."""
    return ["auth", "login", "public.ecr.aws", "--username", "AWS", *extra]


class TestAuthCLI:
    """E2E tests for margot auth commands."""

    def test_auth_help(self) -> None:
        """Should display auth subcommand help with login/logout."""
        result = runner.invoke(app, ["auth", "--help"])

        assert result.exit_code == 0
        assert "login" in result.stdout
        assert "logout" in result.stdout

    def test_auth_login_help(self) -> None:
        """Should display login command help."""
        result = runner.invoke(app, ["auth", "login", "--help"])

        assert result.exit_code == 0
        assert "Login to an OCI registry" in result.stdout
        assert "registry" in result.stdout.lower()
        assert "username" in result.stdout
        assert "password" in result.stdout
        assert "expiry" in result.stdout

    def test_auth_login_success(self, mocker: Any) -> None:
        """Should call service.login with correct args and exit 0."""
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--username", "AWS", "--password-stdin"],
            input="mytoken\n",
        )

        assert result.exit_code == 0
        mock_login.assert_called_once_with(
            registry="public.ecr.aws",
            username="AWS",
            password="mytoken",
            expiry_hours=None,
        )
        assert "Logged in to public.ecr.aws" in result.stdout

    def test_auth_login_without_password_stdin_exits_2(self, mocker: Any) -> None:
        """Should exit 2 naming --password, --password-stdin and the terminal prompt when no source is given off a terminal."""
        _set_terminal(mocker, False)
        mock_login = mocker.patch("margot.commands.auth.auth_service.login")

        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--username", "AWS"],
        )

        assert result.exit_code == 2
        assert "Password required. Use --password, --password-stdin, or run in a terminal to be prompted." in result.stderr
        mock_login.assert_not_called()

    def test_auth_login_without_username_exits_2(self) -> None:
        """Should exit 2 with error about username required."""
        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--password-stdin"],
            input="mytoken\n",
        )

        assert result.exit_code == 2
        output = result.stdout + (result.stderr or "")
        assert "Username required" in output

    def test_auth_logout_success(self, mocker: Any) -> None:
        """Should call service.logout with correct args and exit 0."""
        mock_logout = mocker.patch("margot.commands.auth.auth_service.logout")

        result = runner.invoke(
            app,
            ["auth", "logout", "public.ecr.aws"],
        )

        assert result.exit_code == 0
        mock_logout.assert_called_once_with(registry="public.ecr.aws")
        assert "Logged out from public.ecr.aws" in result.stdout

    def test_auth_login_with_expiry_hours(self, mocker: Any) -> None:
        """Should pass expiry_hours=12 to service when --expiry-hours 12 is set."""
        mock_login = mocker.patch("margot.commands.auth.auth_service.login")

        result = runner.invoke(
            app,
            [
                "auth",
                "login",
                "public.ecr.aws",
                "--username",
                "AWS",
                "--password-stdin",
                "--expiry-hours",
                "12",
            ],
            input="mytoken\n",
        )

        assert result.exit_code == 0
        mock_login.assert_called_once_with(
            registry="public.ecr.aws",
            username="AWS",
            password="mytoken",
            expiry_hours=12,
        )

    def test_auth_login_service_raises_exits_1(self, mocker: Any) -> None:
        """Should exit 1 with error message when service raises."""
        mocker.patch(
            "margot.commands.auth.auth_service.login",
            side_effect=Exception("401 Unauthorized"),
        )

        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--username", "AWS", "--password-stdin"],
            input="mytoken\n",
        )

        assert result.exit_code == 1
        output = result.stdout + (result.stderr or "")
        assert "Login failed" in output

    def test_auth_login_authentication_failure_exits_4(self, mocker: Any) -> None:
        """Should exit 4 for a concrete registry authentication failure."""
        mocker.patch(
            "margot.commands.auth.auth_service.login",
            side_effect=AuthenticationException("401 Unauthorized"),
        )

        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--username", "AWS", "--password-stdin"],
            input="mytoken\n",
        )

        assert result.exit_code == 4
        assert "Login failed" in result.stdout + (result.stderr or "")

    def test_auth_login_displays_expiry_when_detected(self, mocker: Any) -> None:
        """Should display time-until-expiry line when service returns an expiry datetime."""
        expires_at = datetime(2099, 1, 1, 12, 0, 0, tzinfo=UTC)
        mocker.patch("margot.commands.auth.auth_service.login", return_value=expires_at)

        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--username", "AWS", "--password-stdin"],
            input="mytoken\n",
        )

        assert result.exit_code == 0
        assert "Logged in to public.ecr.aws" in result.stdout
        assert "expires" in result.stdout.lower()

    def test_auth_login_displays_already_expired_when_past_datetime(self, mocker: Any) -> None:
        """Should display 'already expired' when service returns a past datetime."""
        past = datetime(2000, 1, 1, 0, 0, 0, tzinfo=UTC)
        mocker.patch("margot.commands.auth.auth_service.login", return_value=past)

        result = runner.invoke(
            app,
            ["auth", "login", "public.ecr.aws", "--username", "AWS", "--password-stdin"],
            input="mytoken\n",
        )

        assert result.exit_code == 0
        assert "Logged in to public.ecr.aws" in result.stdout
        assert "already expired" in result.stdout

    def test_auth_logout_service_raises_exits_1(self, mocker: Any) -> None:
        """Should exit 1 with error message when service raises."""
        mocker.patch(
            "margot.commands.auth.auth_service.logout",
            side_effect=Exception("connection refused"),
        )

        result = runner.invoke(
            app,
            ["auth", "logout", "public.ecr.aws"],
        )

        assert result.exit_code == 1
        output = result.stdout + (result.stderr or "")
        assert "Logout failed" in output


class TestAuthStatusCLI:
    """E2E tests for margot auth status."""

    def test_status_no_credentials_prints_message(self, mocker: Any) -> None:
        """Should print 'No credentials tracked.' and exit 0 when nothing is tracked."""
        mocker.patch(
            "margot.commands.auth.auth_service.auth_status",
            return_value=AuthStatusResult(tracked=[], oras_only=[]),
        )

        result = runner.invoke(app, ["auth", "status"])

        assert result.exit_code == 0
        assert "No credentials tracked." in result.stdout

    def test_status_tracked_valid_entry_shows_valid(self, mocker: Any) -> None:
        """Should show the hostname and VALID status for a valid tracked entry."""
        expires_at = datetime.now(tz=UTC) + timedelta(hours=6)
        mocker.patch(
            "margot.commands.auth.auth_service.auth_status",
            return_value=AuthStatusResult(
                tracked=[
                    TrackedRegistryStatus(
                        hostname="public.ecr.aws",
                        expires_at=expires_at,
                        remaining=expires_at - datetime.now(tz=UTC),
                        status="VALID",
                    )
                ],
                oras_only=[],
            ),
        )

        result = runner.invoke(app, ["auth", "status"])

        assert result.exit_code == 0
        assert "public.ecr.aws" in result.stdout
        assert "VALID" in result.stdout

    def test_status_tracked_expiring_entry_shows_expiring(self, mocker: Any) -> None:
        """Should show EXPIRING status for a near-expiry tracked entry."""
        expires_at = datetime.now(tz=UTC) + timedelta(minutes=30)
        mocker.patch(
            "margot.commands.auth.auth_service.auth_status",
            return_value=AuthStatusResult(
                tracked=[
                    TrackedRegistryStatus(
                        hostname="public.ecr.aws",
                        expires_at=expires_at,
                        remaining=expires_at - datetime.now(tz=UTC),
                        status="EXPIRING",
                    )
                ],
                oras_only=[],
            ),
        )

        result = runner.invoke(app, ["auth", "status"])

        assert result.exit_code == 0
        assert "EXPIRING" in result.stdout

    def test_status_tracked_expired_entry_shows_expired(self, mocker: Any) -> None:
        """Should show EXPIRED status for an expired tracked entry."""
        expires_at = datetime.now(tz=UTC) - timedelta(hours=1)
        mocker.patch(
            "margot.commands.auth.auth_service.auth_status",
            return_value=AuthStatusResult(
                tracked=[
                    TrackedRegistryStatus(
                        hostname="public.ecr.aws",
                        expires_at=expires_at,
                        remaining=expires_at - datetime.now(tz=UTC),
                        status="EXPIRED",
                    )
                ],
                oras_only=[],
            ),
        )

        result = runner.invoke(app, ["auth", "status"])

        assert result.exit_code == 0
        assert "EXPIRED" in result.stdout

    def test_status_oras_only_entry_shows_expiry_unknown(self, mocker: Any) -> None:
        """Should show 'present but expiry unknown' for an oras-only registry."""
        mocker.patch(
            "margot.commands.auth.auth_service.auth_status",
            return_value=AuthStatusResult(tracked=[], oras_only=["untracked.registry.io"]),
        )

        result = runner.invoke(app, ["auth", "status"])

        assert result.exit_code == 0
        assert "untracked.registry.io" in result.stdout
        assert "present but expiry unknown" in result.stdout

    def test_status_help(self) -> None:
        """Should display status command help."""
        result = runner.invoke(app, ["auth", "status", "--help"])

        assert result.exit_code == 0
        assert "credential status" in result.stdout.lower()


class TestAuthLoginPasswordSources:
    """E2E tests for how margot auth login resolves its password (see issue #132)."""

    @mark.parametrize("is_terminal", [True, False])
    def test_password_flag_logs_in_without_reading_stdin_or_prompting(self, mocker: Any, is_terminal: bool) -> None:
        """Should log in with --password VALUE and never read stdin or prompt, on a terminal or not."""
        _set_terminal(mocker, is_terminal)
        read_stdin = mocker.patch("margot.console.read_stdin")
        prompt = mocker.patch("margot.console.prompt_secret")
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args("--password", FLAG_MARKER))

        assert result.exit_code == 0
        mock_login.assert_called_once_with(
            registry="public.ecr.aws",
            username="AWS",
            password=FLAG_MARKER,
            expiry_hours=None,
        )
        read_stdin.assert_not_called()
        prompt.assert_not_called()
        assert "Logged in to public.ecr.aws" in result.stdout

    def test_password_flag_warns_on_stderr_not_stdout(self, mocker: Any) -> None:
        """Should warn on stderr that a command-line password is visible, naming the alternatives."""
        mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args("--password", FLAG_MARKER))

        assert result.exit_code == 0
        assert "warning:" in result.stderr
        assert "shell history" in result.stderr
        assert "process lists" in result.stderr
        assert "--password-stdin" in result.stderr
        assert "prompt" in result.stderr
        assert "warning" not in result.stdout
        assert "shell history" not in result.stdout

    def test_password_flag_with_password_stdin_exits_2(self, mocker: Any) -> None:
        """Should exit 2 as mutually exclusive, without calling the service or reading stdin."""
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)
        read_stdin = mocker.patch("margot.console.read_stdin")

        result = runner.invoke(
            app,
            _login_args("--password", FLAG_MARKER, "--password-stdin"),
            input=PIPE_MARKER + "\n",
        )

        assert result.exit_code == 2
        assert "--password and --password-stdin are mutually exclusive." in result.stderr
        mock_login.assert_not_called()
        read_stdin.assert_not_called()
        assert FLAG_MARKER not in result.stdout + result.stderr
        assert PIPE_MARKER not in result.stdout + result.stderr

    def test_piped_password_stdin_is_read_and_stripped_unchanged(self, mocker: Any) -> None:
        """Should read the piped password, strip surrounding whitespace, and not prompt when stdin is a pipe."""
        _set_terminal(mocker, False)
        prompt = mocker.patch("margot.console.prompt_secret")
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args("--password-stdin"), input=f"  {PIPE_MARKER}\n")

        assert result.exit_code == 0
        mock_login.assert_called_once_with(
            registry="public.ecr.aws",
            username="AWS",
            password=PIPE_MARKER,
            expiry_hours=None,
        )
        prompt.assert_not_called()
        assert "Logged in to public.ecr.aws" in result.stdout

    @mark.parametrize("extra", [[], ["--password-stdin"]], ids=["no-flag", "password-stdin"])
    def test_terminal_prompts_for_password_without_echo_exits_0(self, mocker: Any, extra: list[str]) -> None:
        """Should prompt 'Password:' on stderr and log in with the typed value on a terminal."""
        _set_terminal(mocker, True)
        read_stdin = mocker.patch("margot.console.read_stdin")
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args(*extra), input=PROMPT_MARKER + "\n")

        assert result.exit_code == 0
        mock_login.assert_called_once_with(
            registry="public.ecr.aws",
            username="AWS",
            password=PROMPT_MARKER,
            expiry_hours=None,
        )
        read_stdin.assert_not_called()
        assert "Password:" in result.stderr
        assert "Password:" not in result.stdout
        assert "Logged in to public.ecr.aws" in result.stdout

    @mark.parametrize("value", ["", "   "])
    def test_empty_password_flag_exits_2(self, mocker: Any, value: str) -> None:
        """Should exit 2 with 'Empty password received.' for an empty or blank --password value."""
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args("--password", value))

        assert result.exit_code == 2
        assert "Empty password received." in result.stderr
        mock_login.assert_not_called()

    @mark.parametrize("value", ["", "   "])
    def test_empty_password_stdin_exits_2(self, mocker: Any, value: str) -> None:
        """Should exit 2 with 'Empty password received.' for an empty or blank piped password."""
        _set_terminal(mocker, False)
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args("--password-stdin"), input=f"{value}\n")

        assert result.exit_code == 2
        assert "Empty password received." in result.stderr
        mock_login.assert_not_called()

    @mark.parametrize("value", ["", "   "])
    def test_empty_password_prompt_exits_2(self, mocker: Any, value: str) -> None:
        """Should exit 2 with 'Empty password received.' when the terminal prompt is left empty."""
        _set_terminal(mocker, True)
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args(), input=f"{value}\n")

        assert result.exit_code == 2
        assert "Empty password received." in result.stderr
        mock_login.assert_not_called()

    def test_positional_password_exits_2(self, mocker: Any) -> None:
        """Should exit 2 and not log in when the password is given as a positional argument."""
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(
            app,
            ["auth", "login", "--username", "AWS", POSITIONAL_MARKER, "public.ecr.aws"],
        )

        assert result.exit_code == 2
        assert "unexpected" in result.stderr
        mock_login.assert_not_called()
        assert POSITIONAL_MARKER not in result.stdout + result.stderr

    def test_prompt_eof_aborts_cleanly(self, mocker: Any) -> None:
        """Should abort with 'Aborted.' and no traceback when the terminal prompt gets EOF or Ctrl-C."""
        _set_terminal(mocker, True)
        mock_login = mocker.patch("margot.commands.auth.auth_service.login", return_value=None)

        result = runner.invoke(app, _login_args(), input="")

        assert result.exit_code == 1
        assert "Aborted." in result.stderr
        assert "Traceback" not in result.stdout + result.stderr
        mock_login.assert_not_called()

    @mark.parametrize("debug", [False, True], ids=["plain", "debug"])
    @mark.parametrize(
        ("source_args", "secret", "is_terminal"),
        [
            (["--password", FLAG_MARKER], FLAG_MARKER, False),
            (["--password-stdin"], PIPE_MARKER, False),
            (["--password-stdin"], PROMPT_MARKER, True),
            ([], PROMPT_MARKER, True),
        ],
        ids=["password-flag", "stdin-pipe", "stdin-terminal", "prompt"],
    )
    def test_password_never_appears_in_output(
        self,
        mocker: Any,
        source_args: list[str],
        secret: str,
        is_terminal: bool,
        debug: bool,
    ) -> None:
        """Should keep the password out of stdout and stderr for every source, including --debug."""
        _set_terminal(mocker, is_terminal)
        mocker.patch("margot.commands.auth.auth_service.login", return_value=None)
        prefix = ["--debug"] if debug else []

        result = runner.invoke(app, [*prefix, *_login_args(*source_args)], input=f"{secret}\n")

        assert result.exit_code == 0
        assert secret not in result.stdout
        assert secret not in result.stderr

    @mark.parametrize("debug", [False, True], ids=["plain", "debug"])
    def test_password_never_appears_when_login_fails(self, mocker: Any, debug: bool) -> None:
        """Should keep the password out of the failure message, including with --debug, exiting 4."""
        mocker.patch(
            "margot.commands.auth.auth_service.login",
            side_effect=AuthenticationException("401 Unauthorized"),
        )
        prefix = ["--debug"] if debug else []

        result = runner.invoke(app, [*prefix, *_login_args("--password", FLAG_MARKER)])

        assert result.exit_code == 4
        assert "Login failed" in result.stderr
        assert FLAG_MARKER not in result.stdout + result.stderr

    def test_auth_login_help_describes_password_options(self) -> None:
        """Should mark --password as insecure and describe the no-echo prompt on --password-stdin."""
        result = runner.invoke(app, ["auth", "login", "--help"], env={"COLUMNS": "200"})

        normalized = " ".join(result.stdout.split())
        assert result.exit_code == 0
        assert "--password" in normalized
        assert "insecure" in normalized.lower()
        assert "Read the password from stdin (piped input). On a terminal, prompts without echo." in normalized

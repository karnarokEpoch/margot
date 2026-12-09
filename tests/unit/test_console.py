"""Unit tests for margot.console module."""

from io import StringIO
from json import loads
import re

from pytest import fixture, raises
from rich.console import Console
from typer import Abort, Exit

import margot.console as _console

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def _strip_ansi(text: str) -> str:
    """Remove ANSI escape codes from text for plain-string assertions."""
    return _ANSI_RE.sub("", text)


@fixture
def capture_console():
    """Replace _stdout and _stderr module references with StringIO-backed consoles for assertion."""
    out = StringIO()
    err = StringIO()
    # Replace the getter functions to return StringIO-backed consoles
    original_get_stdout = _console._get_stdout
    original_get_stderr = _console._get_stderr

    def mock_get_stdout():
        return Console(file=out, width=200, no_color=True)

    def mock_get_stderr():
        return Console(file=err, width=200, no_color=True)

    _console._get_stdout = mock_get_stdout
    _console._get_stderr = mock_get_stderr

    yield out, err

    _console._get_stdout = original_get_stdout
    _console._get_stderr = original_get_stderr


@fixture(autouse=False)
def reset_console():
    """Reset all module-level output flags to default state."""
    _console.set_verbose(False)
    _console.set_debug(False)
    _console.set_json(False)
    _console.set_no_color(False)
    yield
    _console.set_verbose(False)
    _console.set_debug(False)
    _console.set_json(False)
    _console.set_no_color(False)


class TestVerboseControl:
    """Tests for set_verbose and is_verbose."""

    def test_set_verbose_true_enables_verbose(self, reset_console):
        """set_verbose(True) should make is_verbose() return True."""
        _console.set_verbose(True)
        assert _console.is_verbose() is True

    def test_set_verbose_false_disables_verbose(self, reset_console):
        """set_verbose(False) should make is_verbose() return False."""
        _console.set_verbose(True)
        _console.set_verbose(False)
        assert _console.is_verbose() is False

    def test_verbose_defaults_to_false(self):
        """is_verbose() should return False by default."""
        # Note: This test runs last or with fresh module state
        assert _console.is_verbose() is False


class TestDebugControl:
    """Tests for set_debug and is_debug."""

    def test_set_debug_true_enables_debug(self, reset_console):
        """set_debug(True) should make is_debug() return True."""
        _console.set_debug(True)
        assert _console.is_debug() is True

    def test_set_debug_true_also_enables_verbose(self, reset_console):
        """set_debug(True) should also set _verbose to True."""
        _console.set_debug(True)
        assert _console.is_verbose() is True
        assert _console.is_debug() is True

    def test_set_debug_false_disables_debug_only(self, reset_console):
        """set_debug(False) should set _debug to False but NOT reset _verbose."""
        _console.set_debug(True)
        assert _console.is_verbose() is True
        _console.set_debug(False)
        assert _console.is_debug() is False
        assert _console.is_verbose() is True  # Still verbose after disabling debug

    def test_set_debug_false_does_not_reset_independent_verbose(self, reset_console):
        """set_debug(False) should not reset _verbose if it was set independently."""
        _console.set_verbose(True)
        _console.set_debug(True)
        assert _console.is_verbose() is True
        assert _console.is_debug() is True
        _console.set_debug(False)
        assert _console.is_debug() is False
        assert _console.is_verbose() is True  # Independent verbose setting persists

    def test_debug_defaults_to_false(self):
        """is_debug() should return False by default."""
        assert _console.is_debug() is False


class TestSuccess:
    """Tests for success() output."""

    def test_success_writes_to_stdout(self, capture_console, reset_console):
        """success() should write to stdout, not stderr."""
        out, err = capture_console
        _console.success("Test success")
        out_text = out.getvalue()
        err_text = err.getvalue()

        assert "Test success" in out_text
        assert err_text == ""

    def test_success_always_shown(self, capture_console, reset_console):
        """success() should be shown regardless of verbose/debug flags."""
        out, _err = capture_console
        _console.success("Success with no flags")
        assert "Success with no flags" in out.getvalue()

        out.seek(0)
        out.truncate(0)
        _console.set_verbose(True)
        _console.success("Success with verbose")
        assert "Success with verbose" in out.getvalue()


class TestWarning:
    """Tests for warning() output."""

    def test_warning_writes_to_stderr(self, capture_console, reset_console):
        """warning() should write to stderr, not stdout."""
        out, err = capture_console
        _console.warning("Test warning")
        out_text = out.getvalue()
        err_text = err.getvalue()

        assert out_text == ""
        assert "Test warning" in err_text

    def test_warning_includes_prefix(self, capture_console, reset_console):
        """warning() output should include 'warning:' prefix."""
        _out, err = capture_console
        _console.warning("Test warning")
        err_text = err.getvalue()

        assert "warning:" in err_text
        assert "Test warning" in err_text

    def test_warning_always_shown(self, capture_console, reset_console):
        """warning() should be shown regardless of verbose/debug flags."""
        _out, err = capture_console
        _console.warning("Warning with no flags")
        assert "warning:" in err.getvalue()

    def test_warning_debug_mode_has_timestamp_and_location(self, capture_console, reset_console):
        """warning() in debug mode should include timestamp and [location] bracket."""
        _out, err = capture_console
        _console.set_debug(True)
        _console.warning("creds expire")
        err_text = _strip_ansi(err.getvalue())
        assert "warning:" in err_text
        assert "creds expire" in err_text
        assert re.search(r"\d{2}:\d{2}:\d{2}\.\d{3}", err_text)
        assert "[" in err_text
        assert "]" in err_text


class TestInfo:
    """Tests for info() output."""

    def test_info_not_shown_without_verbose(self, capture_console, reset_console):
        """info() should produce no output when verbose=False."""
        _out, err = capture_console
        _console.info("Test info")
        err_text = err.getvalue()

        assert err_text == ""

    def test_info_shown_with_verbose(self, capture_console, reset_console):
        """info() should write to stderr when verbose=True."""
        out, err = capture_console
        _console.set_verbose(True)
        _console.info("Test info")
        err_text = err.getvalue()
        out_text = out.getvalue()

        assert out_text == ""
        assert "Test info" in err_text
        assert "info:" in err_text

    def test_info_shown_with_debug(self, capture_console, reset_console):
        """info() should write to stderr when debug=True (debug implies verbose)."""
        out, err = capture_console
        _console.set_debug(True)
        _console.info("Test info")
        err_text = err.getvalue()
        out_text = out.getvalue()

        assert out_text == ""
        assert "Test info" in err_text
        assert "info:" in err_text

    def test_info_debug_mode_has_timestamp_and_location(self, capture_console, reset_console):
        """info() in debug mode should include timestamp and [location] bracket."""
        _out, err = capture_console
        _console.set_debug(True)
        _console.info("step completed")
        err_text = _strip_ansi(err.getvalue())
        assert "info:" in err_text
        assert "step completed" in err_text
        assert re.search(r"\d{2}:\d{2}:\d{2}\.\d{3}", err_text)
        assert "[" in err_text
        assert "]" in err_text


class TestDebug:
    """Tests for debug() output."""

    def test_debug_not_shown_without_debug(self, capture_console, reset_console):
        """debug() should produce no output when debug=False."""
        _out, err = capture_console
        _console.debug("Test debug")
        err_text = err.getvalue()

        assert err_text == ""

    def test_debug_not_shown_with_verbose_only(self, capture_console, reset_console):
        """debug() should produce no output when verbose=True but debug=False."""
        _out, err = capture_console
        _console.set_verbose(True)
        _console.debug("Test debug")
        err_text = err.getvalue()

        assert err_text == ""

    def test_debug_shown_with_debug(self, capture_console, reset_console):
        """debug() should write to stderr when debug=True."""
        out, err = capture_console
        _console.set_debug(True)
        _console.debug("Test debug")
        err_text = err.getvalue()
        out_text = out.getvalue()

        assert out_text == ""
        assert "Test debug" in err_text
        assert "debug:" in err_text

    def test_debug_shown_with_debug_prefix(self, capture_console, reset_console):
        """debug() output should include 'debug:' prefix."""
        _out, err = capture_console
        _console.set_debug(True)
        _console.debug("Test debug message")
        err_text = err.getvalue()

        assert "debug:" in err_text
        assert "Test debug message" in err_text

    def test_debug_has_timestamp_and_location(self, capture_console, reset_console):
        """debug() should include timestamp and [location] bracket."""
        _out, err = capture_console
        _console.set_debug(True)
        _console.debug("low level call")
        err_text = _strip_ansi(err.getvalue())
        assert "debug:" in err_text
        assert "low level call" in err_text
        assert re.search(r"\d{2}:\d{2}:\d{2}\.\d{3}", err_text)
        assert "[" in err_text
        assert "]" in err_text


class TestFatal:
    """Tests for fatal() output and exit."""

    def test_fatal_writes_to_stderr(self, capture_console, reset_console):
        """fatal() should write to stderr, not stdout."""
        out, err = capture_console
        with raises(Exit) as exc_info:
            _console.fatal("Test error")
        out_text = out.getvalue()
        err_text = err.getvalue()

        assert out_text == ""
        assert "Test error" in err_text
        assert exc_info.value.exit_code == 1

    def test_fatal_includes_error_prefix(self, capture_console, reset_console):
        """fatal() output should include 'Error:' prefix."""
        _out, err = capture_console
        with raises(Exit):
            _console.fatal("Test error")
        err_text = err.getvalue()

        assert "Error:" in err_text
        assert "Test error" in err_text

    def test_fatal_raises_exit_with_code_1(self, reset_console):
        """fatal() should raise Exit(1) by default."""
        with raises(Exit) as exc_info:
            _console.fatal("Fatal error")
        assert exc_info.value.exit_code == 1

    def test_fatal_raises_supplied_exit_code_and_keeps_prose_output(self, capture_console, reset_console):
        """fatal() should use the supplied code without changing prose routing."""
        out, err = capture_console
        with raises(Exit) as exc_info:
            _console.fatal("Validation failed", code=3)

        assert exc_info.value.exit_code == 3
        assert out.getvalue() == ""
        assert "Error:" in err.getvalue()
        assert "Validation failed" in err.getvalue()

    def test_fatal_is_ignored_outside_try(self, reset_console):
        """fatal() raises Exit, so execution stops."""
        raised = False
        try:
            _console.fatal("This stops execution")
        except Exit:
            raised = True
        assert raised is True


class TestInteraction:
    """Tests for interactions between console functions."""

    def test_verbose_then_debug_then_disable_debug(self, reset_console):
        """Sequence: verbose on, debug on, debug off."""
        _console.set_verbose(True)
        assert _console.is_verbose() is True
        assert _console.is_debug() is False

        _console.set_debug(True)
        assert _console.is_verbose() is True
        assert _console.is_debug() is True

        _console.set_debug(False)
        assert _console.is_verbose() is True
        assert _console.is_debug() is False

    def test_debug_then_disable_debug_then_disable_verbose(self, reset_console):
        """Sequence: debug on, debug off, verbose off."""
        _console.set_debug(True)
        assert _console.is_verbose() is True
        assert _console.is_debug() is True

        _console.set_debug(False)
        assert _console.is_verbose() is True
        assert _console.is_debug() is False

        _console.set_verbose(False)
        assert _console.is_verbose() is False
        assert _console.is_debug() is False

    def test_all_output_functions_independent(self, capture_console, reset_console):
        """All output functions (success, warning, info, debug) should work independently."""
        out, err = capture_console
        _console.set_verbose(True)
        _console.set_debug(True)

        _console.success("Success")
        _console.warning("Warning")
        _console.info("Info")
        _console.debug("Debug")

        out_text = out.getvalue()
        err_text = err.getvalue()

        assert "Success" in out_text
        assert "Warning" in err_text
        assert "Info" in err_text
        assert "Debug" in err_text


class TestNoUnwantedHighlighting:
    """Regression tests for Rich auto-highlighting bug fix (issue: version strings bolded).

    Rich's console.print() by default runs ReprHighlighter on output, which auto-bolds
    substrings that look like version numbers, paths, UUIDs, etc. This produces unwanted
    styling in plain log messages. We verify that highlight=False is in place to disable this.
    """

    def test_success_no_bold_in_version_string(self, capture_console, reset_console):
        """success() should not bold version numbers like '1.0.0' in message."""
        out, _err = capture_console
        _console.success("Pushed: public.ecr.aws/g2n4p2m7/margo:1.0.0")
        output = out.getvalue()

        # Ensure the message appears
        assert "Pushed:" in output
        assert "1.0.0" in output

        # Ensure no bold ANSI codes (\x1b[1 or \x1b[1;...) are present
        # Bold is applied via \x1b[1m or \x1b[1;...m sequences
        assert "\x1b[1m" not in output, "Output contains unwanted bold ANSI code"
        assert not re.search(r"\x1b\[1;", output), "Output contains unwanted bold+color ANSI code"

    def test_warning_no_bold_in_version_string(self, capture_console, reset_console):
        """warning() should not bold version numbers in message."""
        _out, err = capture_console
        _console.warning("Version mismatch: expected 2.0.0, got 1.5.5")
        output = err.getvalue()

        assert "2.0.0" in output
        assert "1.5.5" in output
        # Check for unwanted bold
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)

    def test_info_no_bold_in_version_string(self, capture_console, reset_console):
        """info() should not bold version numbers in message."""
        _out, err = capture_console
        _console.set_verbose(True)
        _console.info("Artifact version: 3.2.1")
        output = err.getvalue()

        assert "3.2.1" in output
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)

    def test_debug_no_bold_in_version_string(self, capture_console, reset_console):
        """debug() should not bold version numbers in message."""
        _out, err = capture_console
        _console.set_debug(True)
        _console.debug("Pulled layer v0.9.8 from registry")
        output = err.getvalue()

        assert "0.9.8" in output
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)

    def test_fatal_no_bold_in_version_string(self, capture_console, reset_console):
        """fatal() should not bold version numbers in message."""
        _out, err = capture_console
        with raises(Exit):
            _console.fatal("Registry rejected artifact version 1.2.3")
        output = err.getvalue()

        assert "1.2.3" in output
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)

    def test_finding_no_bold_in_version_string(self, capture_console, reset_console):
        """finding() should not bold version numbers in message."""
        _out, err = capture_console
        _console.finding("Invalid schema version 2.1.0 in descriptor", "ERROR")
        output = err.getvalue()

        assert "2.1.0" in output
        # finding() applies explicit colors, but should not add bold
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)

    def test_section_no_bold_in_version_string(self, capture_console, reset_console):
        """section() should not bold version numbers in label."""
        _out, err = capture_console
        _console.section("Validation v1.0.0")
        output = err.getvalue()

        assert "1.0.0" in output
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)

    def test_verdict_no_bold_in_version_string(self, capture_console, reset_console):
        """verdict() should not bold version numbers in label or detail."""
        out, _err = capture_console
        _console.verdict("Schema v2.5.3", "PASS", "compatible with 1.8.0")
        output = out.getvalue()

        assert "2.5.3" in output
        assert "1.8.0" in output
        # verdict() applies explicit colors, but should not add bold
        assert "\x1b[1m" not in output
        assert not re.search(r"\x1b\[1;", output)


class TestPrintJson:
    """Tests for print_json() output."""

    def test_print_json_writes_to_stdout(self, capture_console, reset_console):
        """print_json() should write to stdout, not stderr."""
        out, err = capture_console
        _console.print_json({"key": "value"})
        assert "key" in out.getvalue()
        assert "value" in out.getvalue()
        assert err.getvalue() == ""

    def test_print_json_always_shown(self, capture_console, reset_console):
        """print_json() should be shown regardless of verbose/debug flags."""
        out, _err = capture_console
        _console.print_json({"schemaVersion": 2})
        assert "schemaVersion" in out.getvalue()

    def test_print_json_formats_as_json(self, capture_console, reset_console):
        """print_json() should produce valid JSON-formatted output."""
        out, _err = capture_console
        _console.print_json({"a": 1, "b": [1, 2, 3]})
        output = out.getvalue()
        assert '"a"' in output
        assert '"b"' in output

    def test_print_json_preserves_values_and_pretty_format(self, capture_console, reset_console):
        """print_json() should preserve JSON scalar types and use indentation."""
        out, _err = capture_console
        payload = {
            "enabled": True,
            "missing": None,
            "nested": {"items": [1, False, "[Container]", "array[string]"]},
        }

        _console.print_json(payload)
        output = out.getvalue()

        assert loads(output) == payload
        assert '\n  "enabled": true' in output
        assert '\n    "items": [' in output
        assert '"[Container]"' in output
        assert '"array[string]"' in output

    def test_print_json_is_plain_with_forced_terminal(self, monkeypatch, reset_console):
        """print_json() should not syntax-highlight or wrap long JSON on a terminal."""
        out = StringIO()
        monkeypatch.setattr(
            _console,
            "_get_stdout",
            lambda: Console(file=out, force_terminal=True, no_color=False, color_system="256", width=20),
        )
        payload = {"nested": {"long_value": "x" * 100}, "enabled": True, "missing": None}

        _console.print_json(payload)
        output = out.getvalue()

        assert loads(output) == payload
        assert "\x1b[" not in output
        assert '"long_value": "' in output
        assert max(map(len, output.splitlines())) > 20

    def test_print_json_is_plain_with_no_color(self, monkeypatch, reset_console):
        """print_json() should remain plain when no-color mode is enabled."""
        out = StringIO()
        monkeypatch.setattr(
            _console,
            "_get_stdout",
            lambda: Console(file=out, force_terminal=True, no_color=True, width=20),
        )
        _console.set_no_color(True)
        payload = {"enabled": False, "missing": None, "nested": {"value": "[bold]literal[/bold]"}}

        _console.print_json(payload)
        output = out.getvalue()

        assert loads(output) == payload
        assert "\x1b[" not in output
        assert '"[bold]literal[/bold]"' in output


class TestJsonControl:
    """Tests for JSON fatal mode and its module-level isolation."""

    def test_json_mode_defaults_to_false(self, reset_console):
        """JSON mode should be disabled for normal output."""
        assert _console.is_json() is False

    def test_json_fatal_is_exact_stderr_envelope(self, capture_console, reset_console):
        """JSON fatal output should be parseable and stay on stderr."""
        out, err = capture_console
        _console.set_json(True)

        with raises(Exit) as exc_info:
            _console.fatal("bad [value]", code=3)

        assert exc_info.value.exit_code == 3
        assert out.getvalue() == ""
        assert loads(err.getvalue()) == {
            "error": True,
            "code": 3,
            "message": "bad [value]",
        }
        assert "Error:" not in err.getvalue()

    def test_json_mode_reset_restores_prose_fatal(self, capture_console, reset_console):
        """Resetting JSON mode should restore the normal Error envelope."""
        _out, err = capture_console
        _console.set_json(True)
        _console.set_json(False)

        with raises(Exit):
            _console.fatal("ordinary failure")

        assert "Error:" in err.getvalue()
        assert not err.getvalue().lstrip().startswith('{"error"')


class TestNoColor:
    """Tests for color suppression and dynamic stream factories."""

    def test_no_color_applies_to_both_console_factories(self, reset_console):
        """The no-color flag should configure stdout and stderr equally."""
        _console.set_no_color(True)

        assert _console.is_no_color() is True
        assert _console._get_stdout().no_color is True
        assert _console._get_stderr().no_color is True

    def test_console_factories_follow_current_streams(self, monkeypatch, reset_console):
        """Factories should resolve sys streams at call time, not import time."""
        stdout = StringIO()
        stderr = StringIO()
        monkeypatch.setattr("sys.stdout", stdout)
        monkeypatch.setattr("sys.stderr", stderr)

        _console.success("dynamic stdout")
        _console.warning("dynamic stderr")

        assert "dynamic stdout" in stdout.getvalue()
        assert "dynamic stderr" in stderr.getvalue()


class TestPrintLine:
    """print_line() prints one plain line to stdout that is neither wrapped nor cropped."""

    def test_print_line_writes_to_stdout_unchanged(self, capture_console, reset_console):
        """print_line() should write the text to stdout, not stderr, without markup interpretation."""
        out, err = capture_console
        _console.print_line("/home/user/[Container] %x")
        assert out.getvalue() == "/home/user/[Container] %x\n"
        assert err.getvalue() == ""

    def test_print_line_keeps_a_line_longer_than_the_terminal(self, capture_console, reset_console):
        """print_line() should keep a path longer than the console width on a single line."""
        out, _err = capture_console
        path = "/" + "segment/" * 40 + "end"
        _console.print_line(path)
        assert out.getvalue() == path + "\n"


@fixture
def terminal_input(monkeypatch):
    """Stand in for getpass: Typer's hidden reader returns the next line or raises, writing nothing to stdout.

    Call the fixture with the line to return, ``None`` for EOF, or an exception class to raise.
    """

    def install(outcome: str | None | type[BaseException]) -> None:
        def hidden_reader(_prompt: str) -> str:
            if isinstance(outcome, type):
                raise outcome
            if outcome is None:
                raise EOFError
            return outcome

        monkeypatch.setattr("typer._click.termui.hidden_prompt_func", hidden_reader)

    return install


class TestPromptSecret:
    """prompt_secret() reads one hidden line from the terminal and returns it unchanged."""

    def test_prompt_secret_returns_value_unchanged(self, terminal_input):
        """Should return the entered line as typed, without stripping whitespace."""
        terminal_input("  s3cret value  ")
        assert _console.prompt_secret("Password:") == "  s3cret value  "

    def test_prompt_secret_empty_line_returns_empty_string(self, terminal_input):
        """Should return an empty string when Enter is pressed on an empty line, without re-prompting."""
        terminal_input("")
        assert _console.prompt_secret("Password:") == ""

    def test_prompt_secret_writes_label_to_stderr(self, terminal_input, capsys):
        """Should write the label to stderr."""
        terminal_input("pw")
        _console.prompt_secret("Password:")
        assert "Password:" in capsys.readouterr().err

    def test_prompt_secret_writes_nothing_to_stdout(self, terminal_input, capsys):
        """Should keep stdout empty so the prompt never pollutes piped output."""
        terminal_input("pw")
        _console.prompt_secret("Password:")
        assert capsys.readouterr().out == ""

    def test_prompt_secret_never_echoes_the_secret(self, terminal_input, capsys):
        """Should not write the entered secret to stdout or stderr."""
        marker = "Unit-Marker-132"
        terminal_input(marker)
        _console.prompt_secret("Password:")
        captured = capsys.readouterr()
        assert marker not in captured.out
        assert marker not in captured.err

    def test_prompt_secret_eof_raises_abort(self, terminal_input):
        """Should raise Abort (no traceback) when stdin reaches EOF at the prompt."""
        terminal_input(None)
        with raises(Abort):
            _console.prompt_secret("Password:")

    def test_prompt_secret_ctrl_c_raises_abort(self, terminal_input):
        """Should raise Abort (no traceback) when the user interrupts the prompt with Ctrl-C."""
        terminal_input(KeyboardInterrupt)
        with raises(Abort):
            _console.prompt_secret("Password:")

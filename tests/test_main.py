import contextlib
import io
import subprocess
import sys

import pytest
from fissix.main import StdoutRefactoringTool
from utils import check_on_input

import modernize.main
from modernize.__main__ import main as modernize_main


def test_list_fixers():
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        returncode = modernize_main(["-l"])
    assert returncode == 0
    assert "xrange_six" in stdout.getvalue()


def test_nofix_fixers(tmp_path):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        returncode = modernize_main(["--nofix=ham", str(tmp_path)])

    assert returncode == 2
    assert stderr.getvalue() == "Error: fix 'ham' was not found\n"
    assert stdout.getvalue() == ""


NO_SIX_SAMPLE = """\
a = range(10)

class B(object):
    __metaclass__ = Meta
"""

EXPECTED_SIX_RESULT = """\
from __future__ import absolute_import
import six
from six.moves import range
a = list(range(10))

class B(six.with_metaclass(Meta, object)):
    pass
"""


def test_no_six():
    check_on_input(
        NO_SIX_SAMPLE, NO_SIX_SAMPLE, extra_flags=["--no-six"], expected_return_code=0
    )


def test_enforce():
    check_on_input(
        NO_SIX_SAMPLE,
        EXPECTED_SIX_RESULT,
        extra_flags=["--enforce"],
        expected_return_code=2,
    )


def run(args):
    stdout = io.StringIO()
    stderr = io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        returncode = modernize_main(args)
    return returncode, stdout.getvalue(), stderr.getvalue()


def test_help(capsys):
    with pytest.raises(SystemExit) as excinfo:
        modernize_main(["--help"])
    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    assert out.startswith("Python")
    assert "Usage: modernize [options] file|dir ..." in out


def test_main_module():
    proc = subprocess.run(
        [sys.executable, "-m", "modernize", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert proc.stdout.startswith("modernize ")


def test_no_args():
    returncode, stdout, stderr = run([])
    assert returncode == 2
    assert stderr == (
        "At least one file or directory argument required.\n"
        "Use --help to show usage.\n"
    )


def test_nobackups_requires_write(tmp_path):
    with pytest.raises(SystemExit) as excinfo:
        run(["-n", str(tmp_path)])
    assert excinfo.value.code == 2


def test_no_diffs_without_write_warns(tmp_path):
    returncode, stdout, stderr = run(["--no-diffs", str(tmp_path)])
    assert returncode == 0
    assert "Not writing files and not printing diffs" in stderr


def test_list_fixers_with_args(tmp_path):
    returncode, stdout, stderr = run(["-l", str(tmp_path)])
    assert returncode == 0
    assert "xrange_six" in stdout


def test_cannot_write_stdin():
    returncode, stdout, stderr = run(["-w", "-"])
    assert returncode == 2
    assert stderr == "Can't write to stdin.\n"


def test_refactor_stdin(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("print 'hello'\n"))
    returncode, stdout, stderr = run(["-"])
    assert returncode == 0
    assert "+print('hello')" in stdout


def test_print_function(tmp_path):
    path = tmp_path / "input.py"
    path.write_text("print('hello')\n")
    returncode, stdout, stderr = run(["-w", "-n", "--print-function", str(path)])
    assert returncode == 0
    assert path.read_text() == "print('hello')\n"


def test_fixers_here(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "path", sys.path[:])
    monkeypatch.chdir(tmp_path)
    returncode, stdout, stderr = run(["--fixers-here", str(tmp_path)])
    assert returncode == 0
    assert sys.path[-1] == str(tmp_path)


def test_nofix_known_fixer(tmp_path):
    returncode, stdout, stderr = run(["--nofix=xrange_six", str(tmp_path)])
    assert returncode == 0
    assert "modernize.fixes.fix_xrange_six" not in stderr


def test_fix_default_plus_explicit(tmp_path):
    returncode, stdout, stderr = run(
        ["-f", "default", "-f", "fissix.fixes.fix_buffer", str(tmp_path)]
    )
    assert returncode == 0
    explicit = stderr.split("Applying the following explicit transformations:")[1]
    assert "fissix.fixes.fix_buffer  (buffer)" in explicit
    assert "modernize.fixes.fix_xrange_six" in stderr


def test_no_fixers_selected(tmp_path):
    returncode, stdout, stderr = run(["--no-six", "-f", "xrange_six", str(tmp_path)])
    assert returncode == 0
    assert stderr.startswith(
        " Loading the following fixers:\n"
        "    (None)\n"
        " Applying the following explicit transformations:\n"
        "    (None)\n"
    )


def test_refactoring_tool_errors(monkeypatch, tmp_path):
    class ErroringTool(StdoutRefactoringTool):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.errors.append(("failed to initialise", (), {}))

    monkeypatch.setattr(modernize.main, "StdoutRefactoringTool", ErroringTool)
    returncode, stdout, stderr = run([str(tmp_path)])
    assert returncode == 1

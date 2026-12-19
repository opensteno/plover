import sys

import pytest

from plover.plugins_manager import pip_wrapper

PYTHON = f"python{sys.version_info[0]}.{sys.version_info[1]}"


@pytest.fixture
def app_bundle(monkeypatch, tmp_path):
    """Lay out an app bundle like the macOS build does, and run inside it."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    interpreter = bin_dir / PYTHON
    interpreter.write_text("")
    launcher = tmp_path / "Plover.app" / "Contents" / "MacOS" / "Plover"
    monkeypatch.setattr(sys, "executable", str(launcher))
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    monkeypatch.setattr(pip_wrapper, "PLATFORM", "mac")
    return interpreter


def test_pip_runs_the_bundled_interpreter(app_bundle):
    assert pip_wrapper.runnable_interpreter() == str(app_bundle)


def test_no_switch_when_already_the_interpreter(app_bundle, monkeypatch):
    monkeypatch.setattr(sys, "executable", str(app_bundle))
    assert pip_wrapper.runnable_interpreter() is None


def test_no_switch_without_a_bundled_interpreter(app_bundle):
    app_bundle.unlink()
    assert pip_wrapper.runnable_interpreter() is None


def test_no_switch_off_macos(app_bundle, monkeypatch):
    monkeypatch.setattr(pip_wrapper, "PLATFORM", "linux")
    assert pip_wrapper.runnable_interpreter() is None


def test_main_points_pip_at_the_bundled_interpreter(app_bundle, monkeypatch):
    seen = []

    class FakeEntryPoint:
        name = "pip"

        def load(self):
            def pip():
                seen.append(sys.executable)
                return 0

            return pip

    monkeypatch.setattr(sys, "argv", ["pip_wrapper", "check"])
    monkeypatch.setattr(pip_wrapper, "entry_points", lambda group: [FakeEntryPoint()])
    assert pip_wrapper.main() == 0
    assert seen == [str(app_bundle)]

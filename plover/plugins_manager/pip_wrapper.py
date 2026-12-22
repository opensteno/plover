import os
import re
import sys
from importlib.metadata import entry_points

from plover.oslayer.config import PLATFORM


def runnable_interpreter():
    """Return the interpreter pip's subprocesses should run, if it differs.

    Inside the macOS app bundle `sys.executable` is the Plover launcher: it
    embeds CPython, but its command line only understands Plover's own
    options. pip starts `sys.executable` as a plain interpreter to run the
    setup.py shim of a source distribution and to set up the isolated build
    environment, so plugins without a wheel fail to install. The bundle also
    ships the interpreter itself under `sys.prefix`; prefer that one whenever
    `sys.executable` is something else.
    """
    if PLATFORM != "mac":
        return None
    version = f"{sys.version_info[0]}.{sys.version_info[1]}"
    interpreter = os.path.join(sys.prefix, "bin", f"python{version}")
    if not os.path.isfile(interpreter):
        return None
    if os.path.realpath(interpreter) == os.path.realpath(sys.executable):
        return None
    return interpreter


def main():
    if sys.platform.startswith("win32"):
        # Allow interrupting with Ctrl+C.
        __import__("ctypes").windll.kernel32.SetConsoleCtrlHandler(0, 0)

    # Normalize the script name in `sys.argv[0]`
    sys.argv[0] = re.sub(r"(-script\.pyw?|\.exe)?$", "", sys.argv[0])

    # Hand pip an interpreter it can run as a script host.
    interpreter = runnable_interpreter()
    if interpreter is not None:
        sys.executable = interpreter

    # Find and load the `pip` entry point
    entry_point = next(
        ep for ep in entry_points(group="console_scripts") if ep.name == "pip"
    )
    return entry_point.load()()


if __name__ == "__main__":
    sys.exit(main())

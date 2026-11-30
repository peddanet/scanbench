"""Command line entry point; also the composition root of the application."""

import argparse
import io
import os
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

import scanbench
from scanbench.application.doctor import Doctor
from scanbench.application.first_publication import FirstPublication
from scanbench.application.update_service import UpdateOptions, UpdateService, UpdateTools
from scanbench.domain.version import Version
from scanbench.infrastructure.app_paths import AppPaths
from scanbench.domain.scan_error import ScanError
from scanbench.infrastructure.archive_finder import ArchiveFinder
from scanbench.infrastructure.cups_client import CupsClient
from scanbench.infrastructure.desktop_installer import DesktopInstaller
from scanbench.infrastructure.legacy_layout import LegacyLayout
from scanbench.infrastructure.release_script import ReleaseScript
from scanbench.infrastructure.scanimage_backend import ScanimageBackend
from scanbench.infrastructure.shell import Shell
from scanbench.infrastructure.tool_probe import ToolProbe
from scanbench.infrastructure.update_lock import UpdateLock
from scanbench.infrastructure.version_info import VersionInfo
from scanbench.wiring import release_context

GuiRunner = Callable[[str, AppPaths, bool], int]
"""Starts the GUI: (version text, paths, is installed release) -> exit status."""

PASSED_VARIABLES = ("SCANBENCH_BIN",)
"""Installation setting the launcher entry passes on to the program, so an
update started from the menu puts the ``scanbench`` link where ``install.sh``
put it. Data locations are not passed: they follow the XDG variables."""

DEFAULT_REPO = "peddanet/scanbench"
"""GitHub repository used by ``scanbench publish``."""


def _run_gui(version_text: str, paths: AppPaths, is_release: bool) -> int:
    """Start the Qt GUI; imported lazily so CLI commands work without a display.

    Args:
        version_text: Version shown in the window.
        paths: Resolver of the installation directories.
        is_release: False when running from a source checkout.

    Returns:
        Exit status of the event loop.
    """
    from scanbench.ui.gui_application import GuiApplication  # pylint: disable=C0415

    return GuiApplication(version_text, paths, is_release).run(["scanbench"])


class Cli:
    """Parse the command line and dispatch to the use cases."""

    def __init__(self, paths: AppPaths, version: VersionInfo, gui: GuiRunner,
                 out: Callable[[str], object] = print,
                 ask: Callable[[str], str] = input) -> None:
        """Store the collaborators.

        Args:
            paths: Resolver of the application directories.
            version: Source of the version text.
            gui: Function that starts the GUI.
            out: Function that prints one line.
            ask: Function that asks a question and returns the answer.
        """
        self.shell = Shell(Path.home())   # runs scanimage and the CUPS clients
        self._paths = paths
        self._version = version
        self._gui = gui
        self._out = out
        self._ask = ask

    def parser(self) -> argparse.ArgumentParser:
        """Build the argument parser.

        Returns:
            The parser with all subcommands.
        """
        # The raw formatter keeps the version text on one line; install.sh compares it.
        parser = argparse.ArgumentParser(
            prog="scanbench", description="Scan documents and photo albums.",
            formatter_class=argparse.RawDescriptionHelpFormatter)
        parser.add_argument("--version", action="version",
                            version=f"scanbench {self._version.text()}")
        sub = parser.add_subparsers(dest="command")
        sub.add_parser("gui", help="start the graphical interface (default)")
        sub.add_parser("doctor", help="check version, directories and external programs")
        devices = sub.add_parser("devices", help="list scanners and their options")
        devices.add_argument("--test", action="store_true", help="include SANE's test device")
        sub.add_parser("printers", help="list printers and their driver options")
        install = sub.add_parser("install-desktop", help="add the launcher entry and icon")
        install.add_argument("--exec", dest="exec_path", type=Path,
                             help="launcher written into the entry (default: this venv)")
        sub.add_parser("uninstall-desktop", help="remove the launcher entry and icon")
        update = sub.add_parser("update", help="install a newer release, then apply delivered patch archives")
        mode = update.add_mutually_exclusive_group()
        mode.add_argument("-y", "--yes", action="store_true", help="apply every archive, do not ask")
        mode.add_argument("--list", action="store_true", help="only show the state, change nothing")
        mode.add_argument("--resume", dest="release_state", action="store_const", const="--resume",
                          default="", help="continue an interrupted release (tools/release.sh --resume)")
        mode.add_argument("--abandon", dest="release_state", action="store_const", const="--abandon",
                          help="undo an interrupted release (tools/release.sh --abandon)")
        update.add_argument("--downloads", type=Path, help="folder with the archives")
        update.add_argument("--clone", type=Path, help="maintainer's git clone")
        publish = sub.add_parser("publish", help="first publication of the clone on GitHub")
        publish.add_argument("--repo", default=DEFAULT_REPO, help="OWNER/NAME on GitHub")
        publish.add_argument("--clone", type=Path, help="maintainer's git clone")
        return parser

    def _doctor(self, _args: argparse.Namespace) -> int:
        """Print the diagnosis.

        Args:
            _args: Parsed arguments (unused).

        Returns:
            Exit status of the diagnosis.
        """
        status, lines = Doctor(ToolProbe(), self._paths, self._version.text()).run()
        for line in lines:
            self._out(line)
        return status

    def _devices(self, args: argparse.Namespace) -> int:
        """Print every scanner with sources, modes and resolutions.

        Args:
            args: Parsed arguments.

        Returns:
            0 if at least one scanner was found, else 1.
        """
        scanner = ScanimageBackend(self.shell)
        try:
            found = scanner.devices(args.test)
            for device in found:
                options = scanner.options(device.name)
                self._out(device.label)
                self._out(f"  sources:     {', '.join(options.sources) or '-'}")
                self._out(f"  modes:       {', '.join(options.modes) or '-'}")
                self._out(f"  resolutions: {', '.join(map(str, options.resolutions)) or '-'}")
        except ScanError as exc:
            self._out(f"error: {exc}")
            return 1
        if not found:
            self._out("no scanner found (see 'scanimage -L' and the SANE documentation)")
        return 0 if found else 1

    def _printers(self, _args: argparse.Namespace) -> int:
        """Print every CUPS printer with its driver options.

        Args:
            _args: Parsed arguments (unused).

        Returns:
            0 if at least one printer exists, else 1.
        """
        cups = CupsClient(self.shell)
        try:
            printers = cups.printers()
            for printer in printers:
                self._out(printer.name + ("  (default)" if printer.is_default else ""))
                for option in cups.options(printer.name):
                    self._out(f"  {option.key:<18} {option.default:<14} "
                              f"[{' '.join(option.choices)}]")
        except ScanError as exc:
            self._out(f"error: {exc}")
            return 1
        if not printers:
            self._out("no printer set up in CUPS (see 'lpstat -e')")
        return 0 if printers else 1

    def _desktop(self, args: argparse.Namespace) -> int:
        """Install or remove the launcher entry.

        Args:
            args: Parsed arguments.

        Returns:
            Always 0.
        """
        launcher = getattr(args, "exec_path", None) or Path(sys.prefix) / "bin" / "scanbench"
        # sys.prefix is the venv root; sys.executable must not be resolved, because
        # in a venv it links to the system interpreter outside the venv.
        env = {name: os.environ[name] for name in PASSED_VARIABLES if os.environ.get(name)}
        installer = DesktopInstaller(self._paths, launcher, env)
        install = args.command == "install-desktop"
        files = installer.install() if install else installer.uninstall()
        for path in files:
            self._out(f"{'written' if install else 'removed'}: {path}")
        return 0

    def _confirm(self, question: str) -> bool:
        """Ask a yes/no question; only ``y`` or ``j`` means yes.

        Args:
            question: The question, ending in ``[y/N]``.

        Returns:
            True for yes.
        """
        try:
            answer = self._ask(question)
        except EOFError:
            answer = ""
        return answer.strip().lower() in ("y", "j")

    def _update(self, args: argparse.Namespace) -> int:
        """Run the update workflow.

        Args:
            args: Parsed arguments.

        Returns:
            Exit status of the workflow.
        """
        clone = args.clone or self._paths.clone_dir
        ctx = release_context(self._paths, clone, self._out)
        tools = UpdateTools(finder=ArchiveFinder(args.downloads or self._paths.downloads_dir),
                            script=ReleaseScript(Shell(clone)), confirm=self._confirm,
                            lock=UpdateLock(self._paths.release.lock_file),
                            own_version=Version.parse(scanbench.__version__),
                            repo_url=os.environ.get("SCANBENCH_REPO", ""))
        options = UpdateOptions(yes=args.yes, list_only=args.list, release_state=args.release_state)
        return UpdateService(ctx, tools, options).run()

    def _publish(self, args: argparse.Namespace) -> int:
        """Run the first publication.

        Args:
            args: Parsed arguments.

        Returns:
            Exit status of the workflow.
        """
        ctx = release_context(self._paths, args.clone or self._paths.clone_dir, self._out)
        return FirstPublication(ctx, args.repo).run()

    def run(self, argv: Sequence[str]) -> int:
        """Execute one command.

        Args:
            argv: Arguments without the program name.

        Returns:
            Exit status.
        """
        args = self.parser().parse_args(list(argv))
        handlers = {"doctor": self._doctor, "devices": self._devices,
                    "printers": self._printers, "install-desktop": self._desktop,
                    "uninstall-desktop": self._desktop, "update": self._update,
                    "publish": self._publish}
        handler = handlers.get(args.command or "gui")
        if handler is not None:
            return handler(args)
        is_release = self._version.checkout_root() is None
        return self._gui(self._version.text(), self._paths, is_release)


def line_buffered() -> None:
    """Pass every printed line on at once, also into a pipe.

    Python buffers ``stdout`` in blocks when it is not a terminal, e.g. in the
    update dialog of the GUI. The output of child processes (the quality
    gates) then overtook the program's own step lines, which only appeared at
    the end; the dialog looked idle while GitHub's checks were awaited.
    """
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(line_buffering=True)


def main(argv: Sequence[str] | None = None) -> int:
    """Wire the real collaborators and run the command line.

    Args:
        argv: Arguments without the program name; defaults to ``sys.argv[1:]``.

    Returns:
        Exit status.
    """
    line_buffered()
    paths = AppPaths(os.environ, Path.home())
    for line in LegacyLayout(paths, os.environ).run():
        print(f"scanbench: {line}", file=sys.stderr)
    version = VersionInfo(Path(scanbench.__file__).resolve().parent)
    cli = Cli(paths, version, _run_gui)
    return cli.run(sys.argv[1:] if argv is None else argv)

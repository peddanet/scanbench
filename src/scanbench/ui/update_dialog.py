"""Dialog that runs ``scanbench update`` and shows its staged output live."""

import time

from PySide6.QtCore import QProcess, QProcessEnvironment, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QLabel, QPlainTextEdit,
                               QProgressBar, QVBoxLayout, QWidget)

from scanbench.ui.update_progress import UpdateProgress


class UpdateDialog(QDialog):
    """Run the update in a child process and stream its output.

    The child process is the command line of the running installation, so
    the dialog shows exactly what a terminal would show. The window stays
    responsive while gates and CI runs take their time.
    """

    succeeded = Signal()
    """Emitted when the update finished with exit status 0."""

    def __init__(self, program: str, args: list[str], parent: QWidget | None = None) -> None:
        """Build the dialog; the update starts with :meth:`start`.

        Args:
            program: Launcher to run, e.g. ``<venv>/bin/scanbench``.
            args: Arguments, e.g. ``["update", "--yes"]``.
            parent: Parent widget.
        """
        super().__init__(parent)
        self.setWindowTitle("scanbench update")
        self.resize(900, 560)
        self.log = QPlainTextEdit(readOnly=True)
        self.log.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.status = QLabel("Running ...")
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.progress = UpdateProgress(started=time.monotonic())
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self.buttons.rejected.connect(self.reject)
        self.buttons.setEnabled(False)
        layout = QVBoxLayout(self)
        for widget in (self.log, self.meter, self.status, self.buttons):
            layout.addWidget(widget)
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        environment = QProcessEnvironment.systemEnvironment()
        environment.insert("PYTHONUNBUFFERED", "1")     # every line at once, in order
        self.process.setProcessEnvironment(environment)
        self.process.readyReadStandardOutput.connect(self._read)
        self.process.finished.connect(self._finished)
        self.process.setProgram(program)
        self.process.setArguments(args)
        self._partial = b""

    def start(self) -> None:
        """Start the update process."""
        self.log.appendPlainText(f"$ {self.process.program()} {' '.join(self.process.arguments())}")
        self.process.start()

    def _read(self, final: bool = False) -> None:
        """Append the new complete lines of the process and follow its steps.

        Output arrives in chunks that may end inside a line (an unbuffered
        ``print`` writes the text and the newline separately); the rest of
        the last line waits for the next chunk.

        Args:
            final: The process ended; show the rest even without a newline.
        """
        data = self._partial + bytes(self.process.readAllStandardOutput().data())
        complete, newline, self._partial = data.rpartition(b"\n")
        if final and self._partial:
            complete, newline, self._partial = data, b"\n", b""
        if not newline:
            return
        text = complete.decode("utf-8", errors="replace")
        self.log.appendPlainText(text)
        changed = sum(self.progress.feed(line) for line in text.splitlines())
        if changed:
            minutes, seconds = divmod(int(time.monotonic() - self.progress.started), 60)
            self.meter.setValue(self.progress.percent())
            self.status.setText(f"{self.progress.text()} ({minutes}:{seconds:02d})")

    def _finished(self, code: int, _status: QProcess.ExitStatus) -> None:
        """Show the result and allow closing.

        Args:
            code: Exit status of the update; a crash is reported as non-zero too.
        """
        self._read(final=True)
        self.buttons.setEnabled(True)
        if code == 0:
            self.meter.setValue(100)
            self.status.setText("DONE: update complete.")
            self.succeeded.emit()
        else:
            self.status.setText(f"FAILED (exit status {code}); see the output above.")

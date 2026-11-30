"""
easylaz/gui.py
--------------
Small PySide6 window for the easylaz operations.

Adding an operation:
  1. Create a QWidget subclass with a `title` and the option widgets.
  2. Give it job(input_path, output_dir, output_format) returning a callable that takes `log`.
  3. Add it to OPERATIONS below.
"""

import sys
import traceback
from pathlib import Path

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit, QMessageBox,
    QPlainTextEdit, QProgressBar, QPushButton, QRadioButton, QTabWidget,
    QVBoxLayout, QWidget,
)

from easylaz.commands import vertical_shift


LAS_FILTER = "LAS/LAZ files (*.las *.laz)"
GRID_FILTER = "Grid files (*.tif *.gtx)"


# ── shared widgets ────────────────────────────────────────────────────────────

class PathPicker(QWidget):
    """Line edit with "File…" and/or "Folder…" browse buttons."""

    def __init__(self, file_filter=None, folder=False, placeholder="", text=""):
        super().__init__()
        self.file_filter = file_filter

        self.edit = QLineEdit(text)
        self.edit.setPlaceholderText(placeholder)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit)

        if file_filter is not None:
            button = QPushButton("File…")
            button.clicked.connect(self._pick_file)
            layout.addWidget(button)

        if folder:
            button = QPushButton("Folder…")
            button.clicked.connect(self._pick_folder)
            layout.addWidget(button)

    def path(self) -> str | None:
        return self.edit.text().strip() or None

    def _start_dir(self) -> str:
        if self.path() is None:
            return ""
        path = Path(self.path())
        return str(path if path.is_dir() else path.parent)

    def _pick_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select file", self._start_dir(), self.file_filter)
        if path:
            self.edit.setText(path)

    def _pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Select folder", self._start_dir())
        if path:
            self.edit.setText(path)


# ── operations ────────────────────────────────────────────────────────────────

class VerticalShiftTab(QWidget):
    title = "Vertical shift"

    def __init__(self):
        super().__init__()
        self.grid = PathPicker(GRID_FILTER, text=str(vertical_shift.DEFAULT_GRID))
        self.subtract = QRadioButton("Subtract grid (ellipsoid → chart datum)")
        self.add = QRadioButton("Add grid (chart datum → ellipsoid)")
        self.subtract.setChecked(True)

        form = QFormLayout(self)
        form.addRow("Grid:", self.grid)
        form.addRow("Operation:", self.subtract)
        form.addRow("", self.add)

    def job(self, input_path: str, output_dir: str | None, output_format: str):
        grid = self.grid.path() or vertical_shift.DEFAULT_GRID
        add = self.add.isChecked()
        return lambda log: vertical_shift.vertical_shift(input_path, output_dir, grid, add,
                                                         output_format, log)


OPERATIONS = [VerticalShiftTab]


# ── main window ───────────────────────────────────────────────────────────────

class Worker(QThread):
    """Runs a job off the GUI thread so the window stays responsive."""

    message = Signal(str)
    failed = Signal(str)

    def __init__(self, job):
        super().__init__()
        self.job = job

    def run(self):
        try:
            self.job(self.message.emit)
        except Exception:
            self.failed.emit(traceback.format_exc())


class MainWindow(QWidget):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("easylaz")
        self.worker = None
        self.error = False

        self.input = PathPicker(LAS_FILTER, folder=True, placeholder="LAS/LAZ file or folder")
        self.output = PathPicker(folder=True, placeholder="Same as input")
        self.output_format = QComboBox()
        self.output_format.addItem("LAZ (compressed)", "laz")
        self.output_format.addItem("LAS (uncompressed)", "las")

        self.tabs = QTabWidget()
        for operation in OPERATIONS:
            self.tabs.addTab(operation(), operation.title)

        self.run_button = QPushButton("Run")
        self.run_button.clicked.connect(self._run)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)  # busy indicator, no file count yet
        self.progress.hide()

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))

        paths = QFormLayout()
        paths.addRow("Input:", self.input)
        paths.addRow("Output folder:", self.output)
        paths.addRow("Output format:", self.output_format)

        run_row = QHBoxLayout()
        run_row.addWidget(self.progress)
        run_row.addStretch()
        run_row.addWidget(self.run_button)

        layout = QVBoxLayout(self)
        layout.addLayout(paths)
        layout.addWidget(self.tabs)
        layout.addLayout(run_row)
        layout.addWidget(self.log, stretch=1)

    def _run(self):
        input_path = self.input.path()
        if input_path is None or not Path(input_path).exists():
            QMessageBox.warning(self, "easylaz", "Select an existing input file or folder.")
            return

        job = self.tabs.currentWidget().job(input_path, self.output.path(),
                                            self.output_format.currentData())

        self.log.clear()
        self.error = False
        self.worker = Worker(job)
        self.worker.message.connect(self.log.appendPlainText)
        self.worker.failed.connect(self._failed)
        self.worker.finished.connect(self._finished)
        self._set_running(True)
        self.worker.start()

    def _failed(self, details: str):
        self.error = True
        self.log.appendPlainText(f"\n{details}")

    def _finished(self):
        self._set_running(False)
        self.log.appendPlainText("\nFailed." if self.error else "\nDone.")

    def _set_running(self, running: bool):
        self.run_button.setEnabled(not running)
        self.progress.setVisible(running)

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.information(self, "easylaz", "Wait for the current run to finish.")
            event.ignore()
        else:
            event.accept()


def main() -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    window = MainWindow()
    window.resize(700, 500)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

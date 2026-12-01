"""
easylaz/gui.py
--------------
Small PySide6 window for the easylaz operations.

Adding an operation:
  1. Create a QWidget subclass with a `title` and the option widgets.
  2. Give it job(input_files, output_dir, output_format) returning a callable that takes `log`.
  3. Add it to OPERATIONS below.
"""

import sys
import traceback
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFontDatabase, QIcon, QKeySequence, QPainter, QPalette, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenuBar, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QRadioButton, QSplitter, QTabWidget, QTreeWidget, QTreeWidgetItem, QTreeWidgetItemIterator,
    QVBoxLayout, QWidget,
)

from easylaz import __version__
from easylaz.commands import vertical_shift
from easylaz.core import io
from easylaz.core.info import format_value, header_info
from easylaz.core.resources import ICON_PATH


LAS_FILTER = "LAS/LAZ files (*.las *.laz)"
OUTPUT_SUBFOLDER = "easylaz_output"  # default output, next to the first input file
GRID_FILTER = "Grid files (*.tif *.gtx)"


# ── shared widgets ────────────────────────────────────────────────────────────

class PathPicker(QWidget):
    """Line edit with "File…" and/or "Folder…" browse buttons."""

    def __init__(self, file_filter=None, folder=False, placeholder="", text=""):
        super().__init__()
        self.file_filter = file_filter
        self.start_dir = ""  # where browsing starts while the field is empty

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
            return self.start_dir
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


class DropList(QListWidget):
    """List that accepts dropped files/folders and shows a hint while empty."""

    dropped = Signal(list)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        # shorten long paths in the middle, so the file name stays visible
        self.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        event.acceptProposedAction()
        self.dropped.emit(paths)

    def paintEvent(self, event):
        super().paintEvent(event)
        if self.count() == 0:
            painter = QPainter(self.viewport())
            painter.setPen(self.palette().color(QPalette.ColorRole.PlaceholderText))
            painter.drawText(self.viewport().rect(), Qt.AlignmentFlag.AlignCenter,
                             "Drag LAS/LAZ files or folders here")


class InputFiles(QWidget):
    """The input files, one per line. Adding a folder adds the LAS/LAZ files in it."""

    changed = Signal()

    def __init__(self):
        super().__init__()
        self.last_dir = ""

        self.list = DropList()
        self.list.dropped.connect(self.add_paths)
        QShortcut(QKeySequence.StandardKey.Delete, self.list, self._remove_selected)

        self.status = QLabel()
        self.status.setWordWrap(True)

        buttons = QVBoxLayout()
        for label, slot in (("Add files…", self._pick_files), ("Add folder…", self._pick_folder),
                            ("Remove", self._remove_selected), ("Clear", self._clear)):
            button = QPushButton(label)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        buttons.addStretch()

        row = QHBoxLayout()
        row.addWidget(self.list, stretch=1)
        row.addLayout(buttons)

        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addWidget(self.status)
        self._update_status()

    def files(self) -> list[str]:
        return [self.list.item(i).text() for i in range(self.list.count())]

    def add_paths(self, paths: list[str]):
        existing = set(self.files())
        skipped = []

        for path in map(Path, paths):
            if path.is_dir():
                try:
                    found = io.find_las_files(path)
                except FileNotFoundError:
                    skipped.append(path.name)
                    continue
            elif io.is_las_file(path):
                found = [path.resolve()]
            else:
                skipped.append(path.name)
                continue

            for file in map(str, found):
                if file not in existing:
                    item = QListWidgetItem(file)
                    item.setToolTip(file)
                    self.list.addItem(item)
                    existing.add(file)

        self._update_status(skipped)

    def _update_status(self, skipped=()):
        text = f"{self.list.count()} file(s)"
        if skipped:
            text += f" · skipped, not LAS/LAZ: {', '.join(skipped)}"
        self.status.setText(text)
        self.changed.emit()

    def _pick_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add LAS/LAZ files", self.last_dir, LAS_FILTER)
        if paths:
            self.last_dir = str(Path(paths[0]).parent)
            self.add_paths(paths)

    def _pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Add folder", self.last_dir)
        if path:
            self.last_dir = path
            self.add_paths([path])

    def _remove_selected(self):
        for item in self.list.selectedItems():
            self.list.takeItem(self.list.row(item))
        self._update_status()

    def _clear(self):
        self.list.clear()
        self._update_status()


class HeaderView(QWidget):
    """Header of one LAS/LAZ file as a tree, with the full value of the selected field below."""

    def __init__(self):
        super().__init__()
        self.path = None
        self.expanded = None  # paths of expanded items, kept when switching files

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Field", "Value"])
        self.tree.setUniformRowHeights(True)
        self.tree.currentItemChanged.connect(self._show_value)

        self.value = QPlainTextEdit()
        self.value.setReadOnly(True)
        self.value.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self.value.setMaximumHeight(self.value.fontMetrics().lineSpacing() * 4)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tree, stretch=1)
        layout.addWidget(self.value)
        self.set_file(None)

    def set_file(self, path: str | None):
        if self.path is not None:
            self.expanded = self._expanded_paths()
        self.path = path
        self.tree.clear()
        self.value.clear()

        if path is None:
            item = QTreeWidgetItem(self.tree, ["Select a file in the list to see its header"])
            item.setFirstColumnSpanned(True)
            return

        try:
            info = header_info(path)
        except Exception as e:
            self._add_field(self.tree.invisibleRootItem(), "Error", str(e))
            return

        self._add(self.tree.invisibleRootItem(), info)
        for item in self._items():
            if self.expanded is None:
                item.setExpanded(item.parent() is None)
            else:
                item.setExpanded(self._item_path(item) in self.expanded)
        self.tree.resizeColumnToContents(0)
        self.tree.scrollToTop()

    def _add(self, parent: QTreeWidgetItem, info: dict):
        for key, value in info.items():
            if isinstance(value, dict):
                # a VLR shows its description next to it, empty sections a dash
                summary = value.get("Description", "") if value else "–"
                item = QTreeWidgetItem(parent, [key, summary])
                self._add(item, value)
            else:
                self._add_field(parent, key, format_value(value, key))

    def _add_field(self, parent: QTreeWidgetItem, key: str, text: str):
        first_line, *rest = text.splitlines() or [""]
        item = QTreeWidgetItem(parent, [key, first_line + (" …" if rest else "")])
        item.setData(1, Qt.ItemDataRole.UserRole, text)
        item.setToolTip(1, text if len(text) < 300 else "")

    def _show_value(self, item: QTreeWidgetItem | None):
        text = item.data(1, Qt.ItemDataRole.UserRole) if item is not None else None
        self.value.setPlainText(text or "")

    def _items(self):
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            yield it.value()
            it += 1

    @staticmethod
    def _item_path(item: QTreeWidgetItem) -> tuple:
        path = []
        while item is not None:
            path.append(item.text(0))
            item = item.parent()
        return tuple(reversed(path))

    def _expanded_paths(self) -> set:
        return {self._item_path(item) for item in self._items() if item.isExpanded()}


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

    def job(self, input_files: list[str], output_dir: str | None, output_format: str):
        grid = self.grid.path() or vertical_shift.DEFAULT_GRID
        add = self.add.isChecked()
        return lambda log: vertical_shift.vertical_shift(input_files, output_dir, grid, add,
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
        self.setWindowTitle("EasyLaz")
        self.worker = None
        self.error = False

        self.input = InputFiles()
        self.output = PathPicker(folder=True)
        self.input.changed.connect(self._update_default_output)
        self._update_default_output()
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

        self.header = HeaderView()
        self.input.list.currentItemChanged.connect(
            lambda item: self.header.set_file(item.text() if item is not None else None))

        input_box = QGroupBox("Input files")
        QVBoxLayout(input_box).addWidget(self.input)

        header_box = QGroupBox("File header")
        QVBoxLayout(header_box).addWidget(self.header)

        top = QSplitter()
        top.setChildrenCollapsible(False)
        top.addWidget(input_box)
        top.addWidget(header_box)
        top.setSizes([500, 600])

        paths = QFormLayout()
        paths.addRow("Output folder:", self.output)
        paths.addRow("Output format:", self.output_format)

        run_row = QHBoxLayout()
        run_row.addWidget(self.progress)
        run_row.addStretch()
        run_row.addWidget(self.run_button)

        menu_bar = QMenuBar()
        menu_bar.addMenu("&Help").addAction("&About EasyLaz", self._about)

        layout = QVBoxLayout(self)
        layout.setMenuBar(menu_bar)
        layout.addWidget(top, stretch=3)
        layout.addLayout(paths)
        layout.addWidget(self.tabs)
        layout.addLayout(run_row)
        layout.addWidget(self.log, stretch=1)

    def _about(self):
        box = QMessageBox(self)
        box.setWindowTitle("About EasyLaz")
        box.setIconPixmap(QIcon(str(ICON_PATH)).pixmap(128, 128))
        box.setText(f"<h3>EasyLaz</h3><p>Version {__version__}</p>")
        box.exec()

    def _default_output(self) -> Path | None:
        files = self.input.files()
        return Path(files[0]).parent / OUTPUT_SUBFOLDER if files else None

    def _update_default_output(self):
        default = self._default_output()
        if default is None:
            self.output.edit.setPlaceholderText(f"Subfolder {OUTPUT_SUBFOLDER} next to the first input file")
            self.output.start_dir = ""
        else:
            self.output.edit.setPlaceholderText(str(default))
            self.output.start_dir = str(default.parent)

    def _run(self):
        input_files = self.input.files()
        if not input_files:
            QMessageBox.warning(self, "EasyLaz", "Add input files first.")
            return

        output_dir = self.output.path() or str(self._default_output())
        job = self.tabs.currentWidget().job(input_files, output_dir, self.output_format.currentData())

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
        self.input.setEnabled(not running)
        self.progress.setVisible(running)

    def closeEvent(self, event):
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.information(self, "EasyLaz", "Wait for the current run to finish.")
            event.ignore()
        else:
            event.accept()


def main() -> int:
    if sys.platform == "win32":
        # Own taskbar entry and icon instead of python.exe's when run from source.
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("easylaz.gui")

    app = QApplication.instance() or QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    window = MainWindow()
    window.resize(1100, 760)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

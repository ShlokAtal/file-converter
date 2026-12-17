from __future__ import annotations

import threading
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QThread, QUrl, Signal
from PySide6.QtGui import (
    QCloseEvent,
    QColor,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QKeySequence,
    QShortcut,
)
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from fileconverter import __version__
from fileconverter.combine import MAX_FILES, combine_files, combine_targets
from fileconverter.jobs import convert_file
from fileconverter.process import set_cancel_event
from fileconverter.registry import Registry, normalize_ext
from fileconverter.store import LocalStore
from fileconverter.theme import stylesheet

DEFAULT_CHOICES = ["pdf", "docx", "mp4", "mp3", "png", "jpg", "csv", "json", "xlsx", "txt"]


class ConvertWorker(QThread):
    progress = Signal(int, int)
    done = Signal(list, list)

    def __init__(
        self,
        registry: Registry,
        store: LocalStore,
        files: list[Path],
        dst_ext: str,
        out_dir: Path,
        private: bool,
        combine: bool,
    ) -> None:
        super().__init__()
        self.registry = registry
        self.store = store
        self.files = list(files)
        self.dst_ext = dst_ext
        self.out_dir = Path(out_dir)
        self.private = private
        self.combine = combine
        self.cancel_event = threading.Event()

    def cancel(self) -> None:
        self.cancel_event.set()

    def run(self) -> None:
        set_cancel_event(self.cancel_event)
        outputs: list[str] = []
        errors: list[str] = []
        try:
            if self.combine:
                self.progress.emit(0, 1)
                result = combine_files(
                    self.store, self.files, self.dst_ext, self.out_dir, private=self.private
                )
                outputs.append(str(result))
                self.progress.emit(1, 1)
            else:
                total = len(self.files)
                for index, src in enumerate(self.files, start=1):
                    if self.cancel_event.is_set():
                        break
                    try:
                        result = convert_file(
                            self.registry,
                            self.store,
                            src,
                            self.dst_ext,
                            self.out_dir,
                            private=self.private,
                        )
                        outputs.append(str(result))
                    except Exception as exc:
                        errors.append(f"{src.name}: {exc}")
                    self.progress.emit(index, total)
        except Exception as exc:
            errors.append(str(exc))
        if self.cancel_event.is_set():
            errors.append("Stopped. Files finished before stopping were kept.")
        set_cancel_event(None)
        self.done.emit(outputs, errors)


def make_card(title: str) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("card")
    card.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
    shadow = QGraphicsDropShadowEffect()
    shadow.setBlurRadius(24)
    shadow.setOffset(0, 4)
    shadow.setColor(QColor(0, 0, 0, 60))
    card.setGraphicsEffect(shadow)
    layout = QVBoxLayout(card)
    layout.setContentsMargins(18, 14, 18, 16)
    layout.setSpacing(10)
    heading = QLabel(title)
    heading.setObjectName("sectionTitle")
    layout.addWidget(heading)
    return card, layout


def set_state(widget: QWidget, name: str, value: str) -> None:
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def safe_size(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def format_size(num_bytes: int) -> str:
    units = ["bytes", "KB", "MB", "GB"]
    size = float(num_bytes)
    unit = units[0]
    for unit in units:
        if size < 1024 or unit == units[-1]:
            break
        size /= 1024
    if unit == "bytes":
        return f"{size:,.0f} bytes"
    return f"{size:,.1f} {unit}"


def supported_formats_text(registry: Registry) -> str:
    lines = ["Single files"]
    for ext in registry.input_formats():
        outputs = registry.outputs_for(ext)
        if outputs:
            lines.append(f"  {ext.upper()}  →  {', '.join(out.upper() for out in outputs)}")
    lines.append("")
    lines.append(f"Combining (2 to {MAX_FILES} files)")
    for label, sample in (
        ("Images and PDFs", ["png", "pdf"]),
        ("PDFs and Word files", ["pdf", "docx"]),
        ("CSV, JSON, and XLSX", ["csv"]),
    ):
        targets = combine_targets(sample)
        if targets:
            lines.append(f"  {label}  →  {', '.join(t.upper() for t in targets)}")
    lines.append("")
    lines.append("PDF pages become images as follows: PNG and JPG show the first page; TIFF includes every page.")
    lines.append("Video and audio need ffmpeg. Word and PowerPoint to PDF need LibreOffice.")
    return "\n".join(lines)


class MainWindow(QMainWindow):
    def __init__(
        self,
        registry: Registry,
        store: LocalStore,
        out_dir: Path,
        settings: QSettings | None = None,
    ) -> None:
        super().__init__()
        self.registry = registry
        self.store = store
        if settings is None:
            settings = QSettings("FileConverter", "FileConverter")
        self.settings = settings
        self.out_dir = Path(self.settings.value("output_folder", str(out_dir)))
        self.dark = self.settings.value("dark", False, type=bool)
        self.last_output: Path | None = None
        self.worker: ConvertWorker | None = None

        self.setWindowTitle("File Converter")
        self.setMinimumSize(640, 600)
        self.setAcceptDrops(True)

        root = QWidget()
        root.setObjectName("root")
        root.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(24, 18, 24, 16)
        page.setSpacing(14)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title = QLabel("File Converter")
        title.setObjectName("title")
        subtitle = QLabel("Convert files on this computer. Nothing is uploaded.")
        subtitle.setObjectName("subtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        self.theme_button = QPushButton()
        header.addLayout(titles, stretch=1)
        header.addWidget(self.theme_button, alignment=Qt.AlignmentFlag.AlignTop)
        page.addLayout(header)

        files_card, files_body = make_card("1   Files")
        self.drop_label = QLabel("Drop files here, or use Add files")
        self.drop_label.setObjectName("dropZone")
        self.drop_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_label.setFixedHeight(56)
        files_body.addWidget(self.drop_label)
        self.file_list = QListWidget()
        self.file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.file_list.setMinimumHeight(130)
        files_body.addWidget(self.file_list)
        file_buttons = QHBoxLayout()
        file_buttons.setSpacing(8)
        self.add_button = QPushButton("Add files…")
        self.remove_button = QPushButton("Remove selected")
        self.clear_button = QPushButton("Clear all")
        self.summary_label = QLabel()
        self.summary_label.setObjectName("muted")
        file_buttons.addWidget(self.add_button)
        file_buttons.addWidget(self.remove_button)
        file_buttons.addWidget(self.clear_button)
        file_buttons.addStretch(1)
        file_buttons.addWidget(self.summary_label)
        files_body.addLayout(file_buttons)
        page.addWidget(files_card)

        options_card, options_body = make_card("2   Convert")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(12)

        self.format_box = QComboBox()
        self.format_box.setMinimumWidth(200)
        form.addRow("Convert to", self.format_box)

        self.combine_box = QCheckBox("Combine the selected files into one file")
        self.private_box = QCheckBox("Private mode")
        self.private_hint = QLabel(
            "Keeps no copy or index entry in the app. The converted file keeps its original name."
        )
        self.private_hint.setObjectName("muted")
        self.private_hint.setWordWrap(True)
        options_col = QVBoxLayout()
        options_col.setSpacing(6)
        options_col.addWidget(self.combine_box)
        options_col.addWidget(self.private_box)
        options_col.addWidget(self.private_hint)
        form.addRow("Options", options_col)

        self.out_label = QLabel()
        self.out_label.setObjectName("muted")
        self.out_label.setWordWrap(True)
        self.out_button = QPushButton("Change…")
        out_row = QHBoxLayout()
        out_row.setSpacing(8)
        out_row.addWidget(self.out_label, stretch=1)
        out_row.addWidget(self.out_button)
        form.addRow("Save to", out_row)
        options_body.addLayout(form)

        self.hint_label = QLabel()
        self.hint_label.setObjectName("hint")
        self.hint_label.setWordWrap(True)
        options_body.addWidget(self.hint_label)
        page.addWidget(options_card)

        page.addStretch(1)

        self.progress = QProgressBar()
        self.progress.setFormat("%v of %m")
        self.progress.setVisible(False)
        page.addWidget(self.progress)

        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.storage_label = QLabel()
        self.storage_label.setObjectName("muted")
        self.clear_storage_button = QPushButton("Clear stored copies")
        footer.addWidget(self.storage_label)
        footer.addWidget(self.clear_storage_button)
        footer.addStretch(1)
        self.open_button = QPushButton("Open folder")
        self.open_button.setVisible(False)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setVisible(False)
        self.convert_button = QPushButton("Convert")
        self.convert_button.setObjectName("primary")
        footer.addWidget(self.open_button)
        footer.addWidget(self.stop_button)
        footer.addWidget(self.convert_button)
        page.addLayout(footer)

        help_menu = self.menuBar().addMenu("Help")
        formats_action = help_menu.addAction("Supported formats…")
        formats_action.triggered.connect(self.show_supported_formats)
        about_action = help_menu.addAction("About File Converter")
        about_action.triggered.connect(self.show_about)

        self.setStyleSheet(stylesheet(self.dark))
        self.theme_button.setText("Light mode" if self.dark else "Dark mode")
        self.statusBar().showMessage("Ready")

        delete_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Delete), self.file_list)
        delete_shortcut.activated.connect(self.remove_selected)

        self.theme_button.clicked.connect(self.toggle_theme)
        self.add_button.clicked.connect(self.choose_files)
        self.remove_button.clicked.connect(self.remove_selected)
        self.clear_button.clicked.connect(self.clear_files)
        self.out_button.clicked.connect(self.choose_out_dir)
        self.clear_storage_button.clicked.connect(self.clear_storage)
        self.combine_box.toggled.connect(lambda *_: self.rebuild_format_options())
        self.format_box.currentIndexChanged.connect(lambda *_: self.update_state())
        self.convert_button.clicked.connect(self.run_conversion)
        self.stop_button.clicked.connect(self.stop_conversion)
        self.open_button.clicked.connect(self.open_output_folder)

        self.set_output_folder(self.out_dir, remember=False)
        self.refresh_storage_label()
        self.refresh_all()

    # ----- files -------------------------------------------------------

    def current_files(self) -> list[Path]:
        paths = []
        for index in range(self.file_list.count()):
            item = self.file_list.item(index)
            paths.append(Path(item.data(Qt.ItemDataRole.UserRole)))
        return paths

    def add_files(self, paths: list[Path]) -> None:
        if self.worker is not None:
            return
        existing = self.current_files()
        new = []
        for path in paths:
            path = Path(path)
            if path.is_file() and path not in existing and path not in new:
                new.append(path)
        if not new:
            return
        if len(existing) + len(new) > MAX_FILES:
            self.statusBar().showMessage(
                f"You can convert up to {MAX_FILES} files at a time. Remove some files first."
            )
            return
        for path in new:
            item = QListWidgetItem(f"{path.name}   ({format_size(safe_size(path))})")
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.file_list.addItem(item)
        self.last_output = None
        self.statusBar().showMessage(f"Added {len(new)} file(s).")
        self.refresh_all()

    def choose_files(self) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Choose files")
        if paths:
            self.add_files([Path(path) for path in paths])

    def remove_selected(self) -> None:
        if self.worker is not None:
            return
        for item in self.file_list.selectedItems():
            self.file_list.takeItem(self.file_list.row(item))
        self.last_output = None
        self.refresh_all()

    def clear_files(self) -> None:
        if self.worker is not None:
            return
        self.file_list.clear()
        self.last_output = None
        self.statusBar().showMessage("Ready")
        self.refresh_all()

    # ----- options -----------------------------------------------------

    def common_outputs(self, files: list[Path]) -> list[str]:
        if not files:
            return []
        sets = [set(self.registry.outputs_for(path.suffix)) for path in files]
        return sorted(set.intersection(*sets))

    def refresh_all(self) -> None:
        files = self.current_files()
        exts = [normalize_ext(path.suffix) for path in files]
        combinable = len(files) >= 2 and bool(combine_targets(exts))
        if not combinable and self.combine_box.isChecked():
            self.combine_box.blockSignals(True)
            self.combine_box.setChecked(False)
            self.combine_box.blockSignals(False)
        if files:
            total = sum(safe_size(path) for path in files)
            noun = "file" if len(files) == 1 else "files"
            self.summary_label.setText(f"{len(files)} {noun}  ·  {format_size(total)}")
            self.drop_label.setText("Drop more files here, or use Add files")
        else:
            self.summary_label.setText("No files")
            self.drop_label.setText("Drop files here, or use Add files")
        self.rebuild_format_options()

    def rebuild_format_options(self) -> None:
        files = self.current_files()
        combining = self.combine_box.isChecked() and len(files) >= 2
        exts = [normalize_ext(path.suffix) for path in files]
        targets = combine_targets(exts) if combining else self.common_outputs(files)
        keep = self.format_box.currentData()
        self.format_box.blockSignals(True)
        self.format_box.clear()
        for ext in targets:
            self.format_box.addItem(ext.upper(), ext)
        chosen = keep if keep in targets else None
        if chosen is None:
            chosen = next((ext for ext in DEFAULT_CHOICES if ext in targets), None)
        if chosen is None and targets:
            chosen = targets[0]
        if chosen is not None:
            self.format_box.setCurrentIndex(self.format_box.findData(chosen))
        self.format_box.blockSignals(False)
        self.update_state()

    def explain_no_options(self, files: list[Path], combining: bool) -> str:
        exts = [normalize_ext(path.suffix) for path in files]
        if combining:
            return "These files can't be combined into one file. Use files of the same kind."
        if len(exts) == 1:
            return (
                f"No conversions are available for .{exts[0]} files yet. "
                "Open Help, then Supported formats, to see what works."
            )
        return "No format is shared by all these files. Remove the files whose type can't be converted."

    def update_state(self) -> None:
        busy = self.worker is not None
        files = self.current_files()
        exts = [normalize_ext(path.suffix) for path in files]
        combining = self.combine_box.isChecked() and len(files) >= 2
        targets = [self.format_box.itemData(i) for i in range(self.format_box.count())]
        chosen = self.format_box.currentData()
        combinable = len(files) >= 2 and bool(combine_targets(exts))

        for widget in (self.add_button, self.remove_button, self.clear_button, self.out_button,
                       self.clear_storage_button, self.private_box):
            widget.setEnabled(not busy)
        self.combine_box.setEnabled(not busy and combinable)
        self.format_box.setEnabled(not busy and bool(targets))
        self.file_list.setEnabled(not busy)

        if busy:
            hint, warning = "", False
        elif not files:
            hint, warning = "Add one or more files to begin.", False
        elif not targets:
            hint, warning = self.explain_no_options(files, combining), True
        elif chosen is None:
            hint, warning = "Choose a format.", False
        else:
            hint, warning = "Ready. Click Convert.", False
        self.hint_label.setText(hint)
        set_state(self.hint_label, "warning", "true" if warning else "false")

        ready = not busy and bool(files) and chosen is not None
        self.convert_button.setEnabled(ready)
        self.convert_button.setToolTip("" if ready else hint)
        self.stop_button.setVisible(busy)
        self.stop_button.setEnabled(busy)
        self.progress.setVisible(busy)
        self.open_button.setVisible(not busy and self.last_output is not None)

    def selected_format(self) -> str | None:
        return self.format_box.currentData()

    # ----- settings ----------------------------------------------------

    def toggle_theme(self) -> None:
        self.dark = not self.dark
        self.settings.setValue("dark", self.dark)
        self.setStyleSheet(stylesheet(self.dark))
        self.theme_button.setText("Light mode" if self.dark else "Dark mode")

    def set_output_folder(self, folder: Path, remember: bool = True) -> None:
        self.out_dir = Path(folder)
        full = str(self.out_dir)
        metrics = self.out_label.fontMetrics()
        self.out_label.setText(metrics.elidedText(full, Qt.TextElideMode.ElideMiddle, 320))
        self.out_label.setToolTip(full)
        if remember:
            self.settings.setValue("output_folder", full)

    def choose_out_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose output folder", str(self.out_dir))
        if folder:
            self.set_output_folder(Path(folder))

    def refresh_storage_label(self) -> None:
        self.storage_label.setText(
            f"Stored copies in the app: {format_size(self.store.size_bytes())}"
        )

    def clear_storage(self) -> None:
        if self.worker is not None:
            return
        answer = QMessageBox.question(
            self,
            "Clear stored copies",
            "Delete the copies this app keeps of files you converted?\n\n"
            "Your converted files are not affected.",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.store.wipe()
            self.refresh_storage_label()

    def show_supported_formats(self) -> None:
        QMessageBox.information(
            self, "Supported formats", supported_formats_text(self.registry)
        )

    def show_about(self) -> None:
        QMessageBox.about(
            self,
            "About File Converter",
            f"File Converter {__version__}\n\n"
            "Converts files on this computer. Nothing is uploaded.\n\nLicense: MIT",
        )

    # ----- conversion --------------------------------------------------

    def run_conversion(self) -> None:
        ext = self.selected_format()
        files = self.current_files()
        if self.worker is not None or not files or ext is None:
            return
        combine = self.combine_box.isChecked() and len(files) >= 2
        self.last_output = None
        self.worker = ConvertWorker(
            self.registry,
            self.store,
            files,
            ext,
            self.out_dir,
            self.private_box.isChecked(),
            combine,
        )
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(self.on_done)
        self.worker.finished.connect(self.on_finished)
        total = 1 if combine else len(files)
        self.progress.setRange(0, total)
        self.progress.setValue(0)
        self.statusBar().showMessage("Converting...")
        self.update_state()
        self.worker.start()

    def stop_conversion(self) -> None:
        if self.worker is not None:
            self.worker.cancel()
            self.stop_button.setEnabled(False)
            self.statusBar().showMessage("Stopping...")

    def on_progress(self, done: int, total: int) -> None:
        self.progress.setRange(0, max(total, 1))
        self.progress.setValue(done)
        self.statusBar().showMessage(f"Converting {done} of {total}...")

    def on_done(self, outputs: list, errors: list) -> None:
        if outputs:
            self.last_output = Path(outputs[-1])
        message = f"Saved {len(outputs)} file(s)."
        if errors:
            message += f" {len(errors)} not converted."
        self.statusBar().showMessage(message)
        if errors:
            QMessageBox.warning(self, "Some files were not converted", "\n".join(errors[:20]))

    def on_finished(self) -> None:
        if self.worker is not None:
            self.worker.wait()
        self.worker = None
        self.refresh_storage_label()
        self.update_state()

    def open_output_folder(self) -> None:
        if self.last_output is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_output.parent)))

    # ----- drag and drop, closing --------------------------------------

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls() and self.worker is None:
            event.acceptProposedAction()
            set_state(self.drop_label, "active", "true")

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        set_state(self.drop_label, "active", "false")

    def dropEvent(self, event: QDropEvent) -> None:
        set_state(self.drop_label, "active", "false")
        paths = [Path(url.toLocalFile()) for url in event.mimeData().urls() if url.isLocalFile()]
        self.add_files(paths)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.worker is not None:
            answer = QMessageBox.question(
                self, "Conversion running", "Stop the conversion and close the app?"
            )
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self.worker.cancel()
            self.worker.wait()
        event.accept()

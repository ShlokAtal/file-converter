from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QThread, QUrl, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QCloseEvent,
    QDesktopServices,
    QDragEnterEvent,
    QDragLeaveEvent,
    QDropEvent,
    QPixmap,
)
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from fileconverter.jobs import convert_file
from fileconverter.registry import Registry, normalize_ext
from fileconverter.store import LocalStore
from fileconverter.theme import stylesheet


class ConvertWorker(QThread):
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(
        self,
        registry: Registry,
        store: LocalStore,
        src: Path,
        dst_ext: str,
        out_dir: Path,
        private: bool,
    ) -> None:
        super().__init__()
        self.registry = registry
        self.store = store
        self.src = src
        self.dst_ext = dst_ext
        self.out_dir = out_dir
        self.private = private

    def run(self) -> None:
        try:
            result = convert_file(
                self.registry,
                self.store,
                self.src,
                self.dst_ext,
                self.out_dir,
                private=self.private,
            )
        except Exception as exc:
            self.failed.emit(str(exc))
        else:
            self.succeeded.emit(str(result))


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
    layout.setContentsMargins(18, 14, 18, 14)
    layout.setSpacing(10)
    heading = QLabel(title)
    heading.setObjectName("sectionTitle")
    layout.addWidget(heading)
    return card, layout


def set_state(widget: QWidget, name: str, value: str) -> None:
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.deleteLater()


def make_preview(path: Path, size: int) -> QPixmap | None:
    pixmap = QPixmap(str(path))
    if pixmap.isNull():
        return None
    return pixmap.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )


class MainWindow(QMainWindow):
    def __init__(self, registry: Registry, store: LocalStore, out_dir: Path) -> None:
        super().__init__()
        self.registry = registry
        self.store = store
        self.out_dir = Path(out_dir)
        self.src_path: Path | None = None
        self.last_output: Path | None = None
        self.worker: ConvertWorker | None = None
        self.dark = False

        self.setWindowTitle("File Converter")
        self.setMinimumSize(640, 680)
        self.setAcceptDrops(True)

        root = QWidget()
        root.setObjectName("root")
        root.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCentralWidget(root)
        page = QVBoxLayout(root)
        page.setContentsMargins(28, 22, 28, 16)
        page.setSpacing(16)

        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title = QLabel("File Converter")
        title.setObjectName("title")
        subtitle = QLabel("Convert files on this computer. Nothing is uploaded.")
        subtitle.setObjectName("subtitle")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        self.theme_button = QPushButton("Dark mode")
        self.theme_button.setObjectName("toggle")
        header.addLayout(titles, stretch=1)
        header.addWidget(self.theme_button, alignment=Qt.AlignmentFlag.AlignTop)
        page.addLayout(header)

        file_card, file_layout = make_card("1   Choose a file")
        body = QHBoxLayout()
        body.setSpacing(14)
        self.preview = QLabel("No file")
        self.preview.setObjectName("preview")
        self.preview.setFixedSize(108, 108)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_zone = QLabel("Drop a file here\nor click Browse")
        self.drop_zone.setObjectName("dropZone")
        self.drop_zone.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_zone.setMinimumHeight(108)
        body.addWidget(self.preview)
        body.addWidget(self.drop_zone, stretch=1)
        file_layout.addLayout(body)
        info_row = QHBoxLayout()
        self.file_info = QLabel("No file selected")
        self.file_info.setObjectName("muted")
        self.browse_button = QPushButton("Browse...")
        info_row.addWidget(self.file_info, stretch=1)
        info_row.addWidget(self.browse_button)
        file_layout.addLayout(info_row)
        page.addWidget(file_card)

        format_card, format_layout = make_card("2   Convert to")
        self.chip_row = QHBoxLayout()
        self.chip_row.setSpacing(8)
        format_layout.addLayout(self.chip_row)
        self.chip_group = QButtonGroup(self)
        self.chip_group.setExclusive(True)
        self.chip_group.buttonToggled.connect(lambda *_: self.refresh_controls())
        self.private_box = QCheckBox("Private mode")
        privacy_hint = QLabel("Keeps no copy of the file and no record of its name in the app.")
        privacy_hint.setObjectName("muted")
        privacy_hint.setWordWrap(True)
        format_layout.addWidget(self.private_box)
        format_layout.addWidget(privacy_hint)
        page.addWidget(format_card)

        output_card, output_layout = make_card("3   Save to")
        output_row = QHBoxLayout()
        self.out_label = QLabel(str(self.out_dir))
        self.out_label.setObjectName("muted")
        self.out_label.setWordWrap(True)
        self.out_button = QPushButton("Change...")
        output_row.addWidget(self.out_label, stretch=1)
        output_row.addWidget(self.out_button)
        output_layout.addLayout(output_row)
        page.addWidget(output_card)

        page.addStretch(1)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        page.addWidget(self.progress)

        footer = QHBoxLayout()
        self.open_button = QPushButton("Open folder")
        self.open_button.setVisible(False)
        self.convert_button = QPushButton("Convert")
        self.convert_button.setObjectName("primary")
        footer.addWidget(self.open_button)
        footer.addStretch(1)
        footer.addWidget(self.convert_button)
        page.addLayout(footer)

        self.setStyleSheet(stylesheet(self.dark))
        self.statusBar().showMessage("Ready")

        self.theme_button.clicked.connect(self.toggle_theme)
        self.browse_button.clicked.connect(self.choose_file)
        self.out_button.clicked.connect(self.choose_out_dir)
        self.convert_button.clicked.connect(self.run_conversion)
        self.open_button.clicked.connect(self.open_output_folder)

        self.refresh_controls()

    def toggle_theme(self) -> None:
        self.dark = not self.dark
        self.setStyleSheet(stylesheet(self.dark))
        self.theme_button.setText("Light mode" if self.dark else "Dark mode")

    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choose a file")
        if path:
            self.load_file(Path(path))

    def load_file(self, path: Path) -> None:
        self.src_path = path
        self.last_output = None
        ext = normalize_ext(path.suffix)
        size_kb = path.stat().st_size / 1024
        self.file_info.setText(f"{path.name}   |   {size_kb:,.1f} KB   |   .{ext}")
        self.drop_zone.setText("Drop another file to replace it")
        self.preview.clear()
        pixmap = make_preview(path, 96)
        if pixmap is None:
            self.preview.setText(ext.upper() or "FILE")
        else:
            self.preview.setPixmap(pixmap)
        self.build_chips(self.registry.outputs_for(path.suffix))
        if self.chip_group.buttons():
            self.statusBar().showMessage("Pick a format, then click Convert.")
        else:
            self.statusBar().showMessage(f"No conversions for .{ext} files yet.")
        self.refresh_controls()

    def build_chips(self, outputs: list[str]) -> None:
        for button in list(self.chip_group.buttons()):
            self.chip_group.removeButton(button)
        clear_layout(self.chip_row)
        first: QPushButton | None = None
        for ext in outputs:
            chip = QPushButton(ext.upper())
            chip.setObjectName("chip")
            chip.setCheckable(True)
            chip.setProperty("ext", ext)
            self.chip_group.addButton(chip)
            self.chip_row.addWidget(chip)
            if first is None:
                first = chip
        self.chip_row.addStretch(1)
        if first is not None:
            first.setChecked(True)

    def selected_format(self) -> str | None:
        button = self.chip_group.checkedButton()
        if button is None:
            return None
        return button.property("ext")

    def choose_out_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose output folder", str(self.out_dir))
        if folder:
            self.out_dir = Path(folder)
            self.out_label.setText(str(self.out_dir))

    def run_conversion(self) -> None:
        ext = self.selected_format()
        if self.worker is not None or self.src_path is None or ext is None:
            return
        self.last_output = None
        self.worker = ConvertWorker(
            self.registry,
            self.store,
            self.src_path,
            ext,
            self.out_dir,
            self.private_box.isChecked(),
        )
        self.worker.succeeded.connect(self.on_success)
        self.worker.failed.connect(self.on_failure)
        self.worker.finished.connect(self.on_finished)
        self.statusBar().showMessage("Converting...")
        self.refresh_controls()
        self.worker.start()

    def on_success(self, result: str) -> None:
        self.last_output = Path(result)
        self.statusBar().showMessage(f"Saved: {result}")

    def on_failure(self, message: str) -> None:
        QMessageBox.critical(self, "Conversion failed", message)

    def on_finished(self) -> None:
        if self.worker is not None:
            self.worker.wait()
        self.worker = None
        self.refresh_controls()

    def open_output_folder(self) -> None:
        if self.last_output is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.last_output.parent)))

    def refresh_controls(self) -> None:
        busy = self.worker is not None
        ready = self.src_path is not None and self.selected_format() is not None
        self.progress.setVisible(busy)
        self.browse_button.setEnabled(not busy)
        self.out_button.setEnabled(not busy)
        self.private_box.setEnabled(not busy)
        for button in self.chip_group.buttons():
            button.setEnabled(not busy)
        self.convert_button.setEnabled(not busy and ready)
        self.open_button.setVisible(not busy and self.last_output is not None)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls() and self.worker is None:
            event.acceptProposedAction()
            set_state(self.drop_zone, "active", "true")

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        set_state(self.drop_zone, "active", "false")

    def dropEvent(self, event: QDropEvent) -> None:
        set_state(self.drop_zone, "active", "false")
        urls = event.mimeData().urls()
        if urls and self.worker is None:
            self.load_file(Path(urls[0].toLocalFile()))

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.worker is not None:
            self.worker.wait()
        event.accept()

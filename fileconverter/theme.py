from string import Template

LIGHT = {
    "accent": "#2563eb",
    "accent_hover": "#1d4ed8",
    "accent_disabled": "#a5b8ea",
    "text": "#111827",
    "muted": "#6b7280",
    "border": "#dbe1ea",
    "background": "#f4f6fb",
    "card": "#ffffff",
    "surface": "#eef2f8",
    "danger": "#b91c1c",
}

DARK = {
    "accent": "#3b82f6",
    "accent_hover": "#60a5fa",
    "accent_disabled": "#2c4a7c",
    "text": "#e5e7eb",
    "muted": "#9ca3af",
    "border": "#2d3748",
    "background": "#0f1420",
    "card": "#171e2e",
    "surface": "#1f2940",
    "danger": "#f87171",
}

TEMPLATE = Template("""
QWidget {
    color: $text;
    font-family: "Segoe UI";
    font-size: 10pt;
}
QWidget#root {
    background: $background;
}
QLabel#title {
    font-size: 20pt;
    font-weight: 600;
}
QLabel#subtitle, QLabel#muted {
    color: $muted;
}
QLabel#sectionTitle {
    font-size: 11pt;
    font-weight: 600;
}
QLabel#hint {
    color: $muted;
}
QLabel#hint[warning="true"] {
    color: $danger;
}
QLabel#dropZone {
    background: $surface;
    border: 2px dashed $border;
    border-radius: 10px;
    color: $muted;
    padding: 8px;
}
QLabel#dropZone[active="true"] {
    border-color: $accent;
    color: $accent;
}
QFrame#card {
    background: $card;
    border: 1px solid $border;
    border-radius: 12px;
}
QListWidget {
    background: $surface;
    border: 1px solid $border;
    border-radius: 8px;
    padding: 4px;
}
QListWidget::item {
    padding: 5px 6px;
    border-radius: 4px;
}
QListWidget::item:selected {
    background: $accent;
    color: #ffffff;
}
QComboBox {
    padding: 6px 10px;
    border: 1px solid $border;
    border-radius: 8px;
    background: $card;
    min-height: 20px;
}
QComboBox:disabled {
    color: $muted;
}
QComboBox QAbstractItemView {
    background: $card;
    color: $text;
    selection-background-color: $accent;
}
QPushButton {
    padding: 7px 14px;
    border: 1px solid $border;
    border-radius: 8px;
    background: $card;
}
QPushButton:hover {
    border-color: $accent;
}
QPushButton:disabled {
    color: $muted;
}
QPushButton#primary {
    padding: 9px 26px;
    border: none;
    border-radius: 8px;
    background: $accent;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#primary:hover {
    background: $accent_hover;
}
QPushButton#primary:disabled {
    background: $accent_disabled;
    color: #ffffff;
}
QCheckBox {
    spacing: 8px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid $border;
    border-radius: 4px;
    background: $card;
}
QCheckBox::indicator:checked {
    background: $accent;
    border-color: $accent;
}
QProgressBar {
    border: none;
    border-radius: 4px;
    background: $surface;
    color: $text;
    text-align: center;
    min-height: 18px;
}
QProgressBar::chunk {
    background: $accent;
    border-radius: 4px;
}
QMenuBar {
    background: $card;
    color: $text;
    border-bottom: 1px solid $border;
}
QMenuBar::item {
    background: transparent;
    color: $text;
    padding: 4px 10px;
}
QMenuBar::item:selected {
    background: $surface;
}
QMenu {
    background: $card;
    color: $text;
    border: 1px solid $border;
}
QMenu::item {
    color: $text;
    padding: 6px 18px;
}
QMenu::item:selected {
    background: $surface;
}
QStatusBar {
    color: $muted;
    background: $card;
    border-top: 1px solid $border;
}
""")


def stylesheet(dark: bool) -> str:
    palette = DARK if dark else LIGHT
    return TEMPLATE.substitute(palette)

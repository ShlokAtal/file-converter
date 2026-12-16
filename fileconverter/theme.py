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
QFrame#card {
    background: $card;
    border: 1px solid $border;
    border-radius: 12px;
}
QLabel#sectionTitle {
    font-size: 11pt;
    font-weight: 600;
}
QLabel#dropZone {
    background: $surface;
    border: 2px dashed $border;
    border-radius: 10px;
    padding: 12px;
    color: $muted;
}
QLabel#dropZone[active="true"] {
    border-color: $accent;
    color: $accent;
}
QLabel#preview {
    background: $surface;
    border: 1px solid $border;
    border-radius: 10px;
    color: $muted;
    font-weight: 600;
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
QPushButton#toggle {
    padding: 6px 12px;
    background: $surface;
}
QPushButton#chip {
    padding: 6px 16px;
    border-radius: 15px;
    background: $surface;
    font-weight: 600;
}
QPushButton#chip:checked {
    background: $accent;
    border-color: $accent;
    color: #ffffff;
}
QPushButton#primary {
    padding: 10px 26px;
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
    border-radius: 3px;
    background: $surface;
    max-height: 6px;
}
QProgressBar::chunk {
    background: $accent;
    border-radius: 3px;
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

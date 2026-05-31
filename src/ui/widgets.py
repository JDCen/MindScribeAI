"""Reusable UI widgets for provider selection and panels."""

from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

PROVIDERS = [
    "azure_foundry",
    "local",
    "monica_automation",
    "generic_api",
    "mcp",
    "custom_protocol",
]


class ProviderSelectorRow(QWidget):
    """Horizontal row with label and provider combo box."""

    def __init__(self, label: str, current_provider: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.combo = QComboBox()
        self.combo.addItems(PROVIDERS)
        if current_provider in PROVIDERS:
            self.combo.setCurrentText(current_provider)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(label))
        layout.addWidget(self.combo)

    def current_provider(self) -> str:
        return self.combo.currentText()

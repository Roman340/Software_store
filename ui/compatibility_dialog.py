from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from services.catalog import CompatibilityError, check_compatibility


class CompatibilityDialog(QDialog):
    def __init__(self, offer: dict, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.offer = offer
        self.setWindowTitle("Проверка совместимости")
        self.resize(500, 300)

        title = QLabel(offer["product_name"])
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)

        self.windows_combo = QComboBox()
        self.windows_combo.addItem("Выберите версию", None)
        self.windows_combo.addItem("Windows 7", 7)
        self.windows_combo.addItem("Windows 8 / 8.1", 8)
        self.windows_combo.addItem("Windows 10", 10)
        self.windows_combo.addItem("Windows 11", 11)

        self.ram_input = QSpinBox()
        self.ram_input.setRange(0, 2_147_483_647)
        self.ram_input.setSuffix(" МБ")

        self.disk_input = QSpinBox()
        self.disk_input.setRange(0, 2_147_483_647)
        self.disk_input.setSuffix(" МБ")

        form = QFormLayout()
        form.addRow("Версия Windows:", self.windows_combo)
        form.addRow("Оперативная память:", self.ram_input)
        form.addRow("Свободное место:", self.disk_input)

        check_button = QPushButton("Проверить")
        close_button = QPushButton("Закрыть")

        self.result = QLabel("Укажите характеристики компьютера в МБ.")
        self.result.setTextFormat(Qt.TextFormat.PlainText)
        self.result.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addWidget(check_button)
        layout.addWidget(self.result)
        layout.addStretch()
        layout.addWidget(close_button)

        check_button.clicked.connect(self.handle_check)
        close_button.clicked.connect(self.reject)

    def handle_check(self) -> None:
        try:
            failed, unknown = check_compatibility(
                self.offer,
                self.windows_combo.currentData(),
                self.ram_input.value(),
                self.disk_input.value(),
            )
        except CompatibilityError as error:
            self.result.setText(str(error))
            return

        lines = []
        if failed:
            lines.append("Минимальные требования не выполнены:")
            lines.extend(f"• {message}" for message in failed)
        elif unknown:
            lines.append("Известные требования выполнены; данных недостаточно для полной проверки.")
        else:
            lines.append("Все указанные минимальные требования выполнены.")

        if unknown:
            lines.append("Не указаны требования: " + ", ".join(unknown) + ".")

        self.result.setText("\n".join(lines))

from PyQt6.QtWidgets import QDialog, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout
from ui.shared.common import money, copy_text


def details_text(rows):
    lines = []
    for row in rows:
        lines.append(f"{row['product_name']} / {row['license_name']}")
        lines.append(f"{row['quantity']} × {money(row['unit_price'])}")
        lines.extend(row['codes'])
        lines.append('')
    return '\n'.join(lines)


class OrderDialog(QDialog):
    def __init__(self, order_id, rows, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f'Заказ №{order_id}')
        self.resize(550, 380)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f'Покупка успешна! Заказ №{order_id}'))
        text = QPlainTextEdit(details_text(rows))
        text.setReadOnly(True)
        layout.addWidget(text)
        copy = QPushButton('Копировать ключи')
        copy.clicked.connect(lambda: copy_text('\n'.join(code for row in rows for code in row['codes'])))
        layout.addWidget(copy)
        close = QPushButton('Закрыть')
        close.clicked.connect(self.accept)
        layout.addWidget(close)

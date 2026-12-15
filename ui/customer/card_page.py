from PyQt6.QtCore import QObject, QRunnable, QThreadPool, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class CardPage(QWidget):
    def __init__(self) -> None:
        super().__init__()

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Программа", "Лицензия", "Кол-во", "Сумма"]
        )

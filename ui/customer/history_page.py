from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QPushButton, QPlainTextEdit
from services.auth import AuthError
from services.history import HistoryError, get_orders, get_order
from ui.shared.common import table, fill_table, selected_id, money, copy_text
from ui.dialogs.order_dialog import details_text


class HistoryPage(QWidget):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.codes = []
        self.table = table(['Номер заказа', 'Дата', 'Итог'])
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.status = QLabel()
        self.status.setWordWrap(True)
        refresh = QPushButton('Обновить')
        self.copy = QPushButton('Копировать ключи')
        self.copy.setEnabled(False)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Мои покупки'))
        layout.addWidget(refresh)
        layout.addWidget(self.table)
        layout.addWidget(self.details)
        layout.addWidget(self.copy)
        layout.addWidget(self.status)
        refresh.clicked.connect(self.refresh)
        self.table.itemSelectionChanged.connect(self.show_order)
        self.copy.clicked.connect(lambda: copy_text('\n'.join(self.codes)))

    def refresh(self):
        self.clear_details()
        try:
            rows = get_orders(self.user)
        except (AuthError, HistoryError) as error:
            rows = []
            self.status.setText(str(error))
        else:
            self.status.setText('' if rows else 'Покупок пока нет.')
        fill_table(self.table, rows, lambda r: (r['id'], r['created_at'].strftime('%d.%m.%Y %H:%M %Z'), money(r['total'])), 'id')

    def clear_details(self):
        self.details.clear()
        self.codes = []
        self.copy.setEnabled(False)

    def show_order(self):
        self.clear_details()
        order_id = selected_id(self.table)
        if order_id is None:
            return
        try:
            rows = get_order(self.user, order_id)
        except (AuthError, HistoryError) as error:
            self.status.setText(str(error))
            return
        self.status.clear()
        self.details.setPlainText(details_text(rows))
        self.codes = [code for row in rows for code in row['codes']]
        self.copy.setEnabled(bool(self.codes))

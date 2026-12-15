from uuid import uuid4
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QSpinBox, QMessageBox)
from services.auth import AuthError
from services.cart import CartError, PriceChanged, get_cart, set_quantity, clear_cart, total, checkout
from ui.shared.common import confirm_action, table, fill_table, selected_id, money, show_error
from ui.dialogs.order_dialog import OrderDialog


class CartPage(QWidget):
    changed = pyqtSignal()

    def __init__(self, user, cart):
        super().__init__()
        self.user, self.cart = user, cart
        self.rows = []
        self.request_id = uuid4()
        self.quote_valid = False
        self.table = table(['Программа', 'Лицензия', 'Цена', 'Количество', 'Сумма', 'Наличие'])
        self.table.itemSelectionChanged.connect(self.selection_changed)
        self.quantity = QSpinBox()
        self.quantity.setRange(1, 999)
        self.change_button = QPushButton('Изменить количество')
        self.remove_button = QPushButton('Удалить')
        clear = QPushButton('Очистить')
        refresh = QPushButton('Обновить цены')
        self.confirm_button = QPushButton('Подтвердить заказ')
        self.summary = QLabel()
        self.status = QLabel()
        self.status.setWordWrap(True)
        buttons = QHBoxLayout()
        for widget in (self.quantity, self.change_button, self.remove_button, clear, refresh):
            buttons.addWidget(widget)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('Корзина'))
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        layout.addWidget(self.summary)
        layout.addWidget(self.status)
        layout.addWidget(self.confirm_button)
        self.change_button.clicked.connect(self.change_quantity)
        self.remove_button.clicked.connect(self.remove)
        clear.clicked.connect(self.clear)
        refresh.clicked.connect(self.refresh)
        self.confirm_button.clicked.connect(self.confirm)
        self.render()

    def refresh(self):
        try:
            self.rows = get_cart(self.cart, self.user)
        except (CartError, AuthError) as error:
            self.quote_valid = False
            self.status.setText(str(error))
        else:
            self.quote_valid = True
            self.status.clear()
        self.render()

    def render(self):
        fill_table(self.table, self.rows, lambda r: (r['product_name'], r['license_name'],
            money(r['price']), r['quantity'], money(None if r['price'] is None else r['price']*r['quantity']),
            str(r['available_keys']) if r['active'] else 'Снято с продажи'), 'offer_id')
        self.summary.setText('Итого: ' + (money(total(self.rows)) if self.quote_valid and all(r['price'] is not None for r in self.rows) else '—'))
        self.confirm_button.setEnabled(bool(self.cart) and self.quote_valid)
        self.selection_changed()

    def selection_changed(self):
        offer_id = selected_id(self.table)
        enabled = offer_id in self.cart
        self.change_button.setEnabled(enabled)
        self.remove_button.setEnabled(enabled)
        if enabled:
            self.quantity.setValue(self.cart[offer_id])

    def change_quantity(self):
        self.update_quantity(self.quantity.value())

    def remove(self):
        self.update_quantity(0)

    def update_quantity(self, quantity):
        offer_id = selected_id(self.table)
        if offer_id is None:
            return
        try:
            set_quantity(self.cart, self.user, offer_id, quantity)
        except (CartError, AuthError) as error:
            show_error(self, error)
            return
        self.cart_modified()

    def clear(self):
        try:
            clear_cart(self.cart, self.user)
        except AuthError as error:
            show_error(self, error)
            return
        self.cart_modified()

    def cart_modified(self):
        self.request_id = uuid4()
        self.changed.emit()
        if self.isVisible():
            self.refresh()
        else:
            self.quote_valid = False

    def confirm(self):
        if not self.quote_valid or not self.cart:
            return
        if not confirm_action(self, 'Имитация оплаты',
                f'Подтвердить покупку на сумму {money(total(self.rows))}?', 'Подтвердить'):
            return
        expected = {r['offer_id']: r['price'] for r in self.rows}
        try:
            order_id, details = checkout(self.cart, self.user, expected, self.request_id)
        except PriceChanged as error:
            self.rows = error.rows
            self.quote_valid = True
            self.render()
            self.status.setText(str(error))
            QMessageBox.information(self, 'Цена изменилась', f'{error}\nНовый итог: {money(total(self.rows))}')
        except (CartError, AuthError) as error:
            self.status.setText(str(error))
            show_error(self, error)
        else:
            self.cart.clear()
            self.cart_modified()
            OrderDialog(order_id, details, self).exec()

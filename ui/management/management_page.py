from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QTabWidget,
    QLabel,QPushButton,QComboBox,QLineEdit,
    QInputDialog,QDateEdit)
from services import management as service
from services.auth import AuthError
from ui.shared.common import confirm_action, table,fill_table,selected_id,money,show_error

from ui.dialogs.catalog import ProductDialog, OfferDialog, combo_fill, choose

ERRORS = (service.ManagementError,AuthError)


def button(text,callback,layout):
    widget = QPushButton(text)
    widget.clicked.connect(callback)
    layout.addWidget(widget)
    return widget


class ProductsTab(QWidget):
    def __init__(self,user):
        super().__init__()
        self.user = user
        self.products,self.offers = {},{}
        self.product_table = table(['Название','Версия','Категория','Разработчик','Активна'])
        self.offer_table = table(['Тип лицензии','Цена','Активно'])
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        button('Обновить',self.refresh,toolbar)
        button('Добавить программу',lambda:self.edit_product(False),toolbar)
        button('Редактировать программу',lambda:self.edit_product(True),toolbar)
        layout.addLayout(toolbar)
        layout.addWidget(self.product_table)
        layout.addWidget(QLabel('Предложения выбранной программы'))
        layout.addWidget(self.offer_table)
        toolbar = QHBoxLayout()
        button('Добавить предложение',lambda:self.edit_offer(False),toolbar)
        button('Редактировать предложение',lambda:self.edit_offer(True),toolbar)
        layout.addLayout(toolbar)
        self.product_table.itemSelectionChanged.connect(self.load_offers)

    def refresh(self):
        try:
            rows = service.get_products(self.user)
        except ERRORS as error:
            show_error(self,error)
            rows = []
        self.products = {r['id']:r for r in rows}
        fill_table(self.product_table,rows,lambda r:(r['name'],r['version'],r['category_name'],r['developer'],'Да' if r['is_active'] else 'Нет'),'id')
        self.load_offers()

    def load_offers(self):
        product_id = selected_id(self.product_table)
        rows = []
        if product_id is not None:
            try:
                rows = service.get_offers(self.user,product_id)
            except ERRORS as error:
                show_error(self,error)
        self.offers = {r['id']:r for r in rows}
        fill_table(self.offer_table,rows,lambda r:(r['license_name'],money(r['price']),'Да' if r['is_active'] else 'Нет'),'id')

    def edit_product(self,edit):
        row = self.products.get(selected_id(self.product_table)) if edit else None
        if edit and row is None:
            return show_error(self,'Выберите программу.')
        try:
            categories = service.get_categories(self.user)
        except ERRORS as error:
            return show_error(self,error)
        if not categories:
            return show_error(self,'Сначала создайте категорию.')
        if ProductDialog(self.user,categories,row,self).exec():
            self.refresh()

    def edit_offer(self,edit):
        product_id = selected_id(self.product_table)
        if product_id is None:
            return show_error(self,'Выберите программу.')
        row = self.offers.get(selected_id(self.offer_table)) if edit else None
        if edit and row is None:
            return show_error(self,'Выберите предложение.')
        try:
            types = service.get_license_types(self.user)
        except ERRORS as error:
            return show_error(self,error)
        if not types:
            return show_error(self,'Добавьте типы лицензий в DBeaver (см. README).')
        if OfferDialog(self.user,product_id,types,row,self).exec():
            self.load_offers()


class CategoriesTab(QWidget):
    def __init__(self,user):
        super().__init__()
        self.user = user
        self.rows = {}
        self.table = table(['ID','Название'])
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        button('Обновить',self.refresh,toolbar)
        button('Добавить',lambda:self.edit(False),toolbar)
        button('Переименовать',lambda:self.edit(True),toolbar)
        button('Удалить',self.remove,toolbar)
        layout.addLayout(toolbar)
        layout.addWidget(self.table)

    def refresh(self):
        try:
            rows = service.get_categories(self.user)
        except ERRORS as error:
            show_error(self,error)
            rows = []
        self.rows = {r['id']:r for r in rows}
        fill_table(self.table,rows,lambda r:(r['id'],r['name']),'id')

    def edit(self,edit):
        category_id = selected_id(self.table) if edit else None
        if edit and category_id is None:
            return show_error(self,'Выберите категорию.')
        dialog = QInputDialog(self)
        dialog.setWindowTitle('Категория')
        dialog.setLabelText('Название:')
        dialog.setTextValue(self.rows.get(category_id, {}).get('name', ''))
        dialog.setOkButtonText('Сохранить')
        dialog.setCancelButtonText('Отменить')
        if dialog.exec():
            name = dialog.textValue()
            try:
                service.save_category(self.user,category_id,name)
            except ERRORS as error:
                show_error(self,error)
            else:
                self.refresh()

    def remove(self):
        category_id = selected_id(self.table)
        if category_id is None:
            return show_error(self,'Выберите категорию.')
        if not confirm_action(self,'Удаление','Удалить категорию?', 'Удалить'):
            return
        try:
            service.delete_category(self.user,category_id)
        except ERRORS as error:
            show_error(self,error)
        else:
            self.refresh()


class KeysTab(QWidget):
    def __init__(self,user):
        super().__init__()
        self.user = user
        self.product,self.offer = QComboBox(),QComboBox()
        self.key = QLineEdit()
        self.key.setPlaceholderText('Новый лицензионный ключ')
        self.table = table(['Ключ','Статус','Заказ'])
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.addRow('Программа',self.product)
        form.addRow('Предложение',self.offer)
        layout.addLayout(form)
        toolbar = QHBoxLayout()
        toolbar.addWidget(self.key)
        button('Добавить ключ',self.add,toolbar)
        button('Обновить',self.refresh,toolbar)
        layout.addLayout(toolbar)
        layout.addWidget(self.table)
        self.product.currentIndexChanged.connect(self.load_offers)
        self.offer.currentIndexChanged.connect(self.load_keys)

    def refresh(self):
        old = self.product.currentData()
        try:
            rows = service.get_products(self.user)
        except ERRORS as error:
            show_error(self,error)
            rows = []
        combo_fill(self.product,rows)
        self.product.blockSignals(True)
        choose(self.product,old)
        self.product.blockSignals(False)
        self.load_offers()

    def load_offers(self):
        rows = []
        if self.product.currentData() is not None:
            try:
                rows = service.get_offers(self.user,self.product.currentData())
            except ERRORS as error:
                show_error(self,error)
        combo_fill(self.offer,rows,'license_name')
        self.load_keys()

    def load_keys(self):
        rows = []
        if self.offer.currentData() is not None:
            try:
                rows = service.get_keys(self.user,self.offer.currentData())
            except ERRORS as error:
                show_error(self,error)
        fill_table(self.table,rows,lambda r:(r['code'],'Свободен' if r['order_id'] is None else 'Выдан',r['order_id'] or '—'))

    def add(self):
        try:
            service.add_key(self.user,self.offer.currentData(),self.key.text())
        except ERRORS as error:
            show_error(self,error)
        else:
            self.key.clear()
            self.load_keys()


class SalesTab(QWidget):
    def __init__(self,user):
        super().__init__()
        self.user = user
        self.start,self.end = QDateEdit(),QDateEdit()
        for field in (self.start,self.end):
            field.setCalendarPopup(True)
            field.setDisplayFormat('dd.MM.yyyy')
        self.end.setDate(QDate.currentDate())
        self.start.setDate(QDate.currentDate().addDays(-30))
        self.table = table(['Программа','Продано лицензий','Выручка'])
        self.total = QLabel()
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        toolbar.addWidget(QLabel('С'))
        toolbar.addWidget(self.start)
        toolbar.addWidget(QLabel('По'))
        toolbar.addWidget(self.end)
        button('Сформировать отчёт',self.refresh,toolbar)
        layout.addLayout(toolbar)
        layout.addWidget(self.table)
        layout.addWidget(self.total)

    def refresh(self):
        try:
            rows = service.sales_report(self.user,self.start.date().toPyDate(),self.end.date().toPyDate())
        except ERRORS as error:
            show_error(self,error)
            return
        fill_table(self.table,rows,lambda r:(r['product_name'],r['quantity'],money(r['revenue'])))
        self.total.setText(f"Продано: {sum(r['quantity'] for r in rows)} | Выручка: {money(sum(r['revenue'] for r in rows))}")


class ManagementPage(QTabWidget):
    def __init__(self,user):
        super().__init__()
        self.addTab(ProductsTab(user),'Программы')
        self.addTab(CategoriesTab(user),'Категории')
        self.addTab(KeysTab(user),'Склад ключей')
        self.addTab(SalesTab(user),'Отчёт по продажам')
        self.currentChanged.connect(self.refresh_tab)

    def refresh_tab(self,*args):
        self.currentWidget().refresh()

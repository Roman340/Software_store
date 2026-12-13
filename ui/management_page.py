from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QTabWidget,
    QLabel,QPushButton,QComboBox,QLineEdit,QPlainTextEdit,QCheckBox,QSpinBox,QDialog,
    QDialogButtonBox,QInputDialog,QMessageBox,QDateEdit)
from services import management as service
from services.auth import AuthError
from ui.common import table,fill_table,selected_id,money,show_error

ERRORS = (service.ManagementError,AuthError)


def combo_fill(combo, rows, label='name'):
    combo.blockSignals(True)
    combo.clear()
    for row in rows:
        combo.addItem(row[label],row['id'])
    combo.blockSignals(False)


def choose(combo,value):
    index = combo.findData(value)
    if index >= 0:
        combo.setCurrentIndex(index)


def button(text,callback,layout):
    widget = QPushButton(text)
    widget.clicked.connect(callback)
    layout.addWidget(widget)
    return widget


class ProductDialog(QDialog):
    def __init__(self,user,categories,row=None,parent=None):
        super().__init__(parent)
        self.user,self.row = user,row or {}
        self.setWindowTitle('Карточка программы')
        form = QFormLayout(self)
        self.category = QComboBox()
        combo_fill(self.category,categories)
        choose(self.category,self.row.get('category_id'))
        self.name = QLineEdit(self.row.get('name',''))
        self.version = QLineEdit(self.row.get('version',''))
        self.developer = QLineEdit(self.row.get('developer',''))
        self.description = QPlainTextEdit(self.row.get('description',''))
        self.active = QCheckBox('Показывать в каталоге')
        self.active.setChecked(self.row.get('is_active',True))
        self.windows = QComboBox()
        for name,value in [('Не указана',None),('Windows 10',10),('Windows 11',11)]:
            self.windows.addItem(name,value)
        choose(self.windows,self.row.get('min_windows_version'))
        self.ram = QSpinBox()
        self.disk = QSpinBox()
        for widget,key in [(self.ram,'min_ram_mb'),(self.disk,'min_disk_mb')]:
            widget.setRange(0,2147483647)
            widget.setSpecialValueText('Не указано')
            widget.setValue(self.row.get(key) or 0)
        for label,widget in [('Категория',self.category),('Название',self.name),('Версия',self.version),
            ('Разработчик',self.developer),('Описание',self.description),('Активность',self.active),
            ('Минимальная Windows',self.windows),('ОЗУ, МБ',self.ram),('Диск, МБ',self.disk)]:
            form.addRow(label,widget)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def save(self):
        data = dict(category_id=self.category.currentData(),name=self.name.text(),version=self.version.text(),
            developer=self.developer.text(),description=self.description.toPlainText(),is_active=self.active.isChecked(),
            min_windows_version=self.windows.currentData(),min_ram_mb=self.ram.value() or None,min_disk_mb=self.disk.value() or None)
        try:
            service.save_product(self.user,self.row.get('id'),data)
        except ERRORS as error:
            show_error(self,error)
        else:
            self.accept()


class OfferDialog(QDialog):
    def __init__(self,user,product_id,types,row=None,parent=None):
        super().__init__(parent)
        self.user,self.product_id,self.row = user,product_id,row or {}
        self.setWindowTitle('Предложение')
        form = QFormLayout(self)
        self.license = QComboBox()
        combo_fill(self.license,types)
        choose(self.license,self.row.get('license_type_id'))
        self.license.setEnabled(not bool(row))
        self.price = QLineEdit(str(self.row.get('price','')))
        self.active = QCheckBox('Показывать в каталоге')
        self.active.setChecked(self.row.get('is_active',True))
        form.addRow('Тип лицензии',self.license)
        form.addRow('Цена, ₽',self.price)
        form.addRow(self.active)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def save(self):
        try:
            service.save_offer(self.user,self.product_id,self.row.get('id'),self.license.currentData(),self.price.text(),self.active.isChecked())
        except ERRORS as error:
            show_error(self,error)
        else:
            self.accept()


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
        name,ok = QInputDialog.getText(self,'Категория','Название:',text=self.rows.get(category_id,{}).get('name',''))
        if ok:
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
        if QMessageBox.question(self,'Удаление','Удалить категорию?') != QMessageBox.StandardButton.Yes:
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

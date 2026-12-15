from PyQt6.QtWidgets import (QFormLayout, QComboBox, QLineEdit, QPlainTextEdit,
    QCheckBox, QDialog, QDialogButtonBox)
from services import management as service
from services.auth import AuthError
from ui.shared.common import show_error

ERRORS = (service.ManagementError, AuthError)


def edit_buttons():
    standard = QDialogButtonBox.StandardButton
    buttons = QDialogButtonBox(standard.Save | standard.Cancel)
    buttons.button(standard.Save).setText('Сохранить')
    buttons.button(standard.Cancel).setText('Отменить')
    return buttons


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
        for label,widget in [('Категория',self.category),('Название',self.name),('Версия',self.version),
            ('Разработчик',self.developer),('Описание',self.description),('Активность',self.active)]:
            form.addRow(label,widget)
        buttons = edit_buttons()
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def save(self):
        data = dict(category_id=self.category.currentData(),name=self.name.text(),version=self.version.text(),
            developer=self.developer.text(),description=self.description.toPlainText(),is_active=self.active.isChecked())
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
        buttons = edit_buttons()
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



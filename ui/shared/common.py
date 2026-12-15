from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QAbstractItemView, QHeaderView, QTableWidget,
    QTableWidgetItem, QMessageBox, QApplication)
from services.auth import AuthError


def money(value):
    return '—' if value is None else f'{value:.2f}'.replace('.', ',') + ' ₽'


def table(headers):
    widget = QTableWidget(0, len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    widget.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    widget.horizontalHeader().setStretchLastSection(True)
    return widget


def fill_table(widget, rows, values, id_field=None):
    widget.blockSignals(True)
    widget.clearContents()
    widget.setRowCount(len(rows))
    widget.clearSelection()
    widget.setCurrentCell(-1, -1)
    for index, row in enumerate(rows):
        for column, value in enumerate(values(row)):
            item = QTableWidgetItem(str(value))
            if column == 0 and id_field:
                item.setData(Qt.ItemDataRole.UserRole, row[id_field])
            widget.setItem(index, column, item)
    widget.blockSignals(False)


def selected_id(widget):
    if not widget.selectedItems():
        return None
    item = widget.item(widget.currentRow(), 0)
    return item.data(Qt.ItemDataRole.UserRole) if item else None


def show_error(parent, error):
    QMessageBox.warning(parent, 'Магазин программного обеспечения', str(error))


def copy_text(text):
    QApplication.clipboard().setText(text)


def confirm_action(parent, title, message, action):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(message)
    box.setIcon(QMessageBox.Icon.Question)
    accept = box.addButton(action, QMessageBox.ButtonRole.AcceptRole)
    cancel = box.addButton('Отменить', QMessageBox.ButtonRole.RejectRole)
    box.setDefaultButton(cancel)
    box.exec()
    return box.clickedButton() is accept

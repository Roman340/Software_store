import logging

from PyQt6.QtCore import (
    QObject,
    QRunnable,
    QThreadPool,
    QTimer,
    Qt,
    pyqtSignal,
)
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.catalog import (
    CatalogFilterError,
    CatalogUnavailableError,
    get_categories,
    get_license_types,
    search_catalog,
)
from ui.compatibility_dialog import CompatibilityDialog


class CatalogSignals(QObject):
    finished = pyqtSignal(list, list, list, str)


class CatalogTask(QRunnable):
    def __init__(
        self,
        search_text: str,
        category_id: int | None,
        license_type_id: int | None,
        min_price_text: str,
        max_price_text: str,
        load_filters: bool,
    ) -> None:
        super().__init__()
        self.search_text = search_text
        self.category_id = category_id
        self.license_type_id = license_type_id
        self.min_price_text = min_price_text
        self.max_price_text = max_price_text
        self.load_filters = load_filters
        self.signals = CatalogSignals()

    def run(self) -> None:
        try:
            categories = []
            license_types = []
            if self.load_filters:
                categories = get_categories()
                license_types = get_license_types()

            offers = search_catalog(
                self.search_text,
                self.category_id,
                self.license_type_id,
                self.min_price_text,
                self.max_price_text,
            )
        except (CatalogUnavailableError, CatalogFilterError) as error:
            self.signals.finished.emit([], [], [], str(error))
        except Exception:
            logging.exception("Ошибка загрузки каталога")
            self.signals.finished.emit([], [], [], "Не удалось загрузить каталог.")
        else:
            self.signals.finished.emit(offers, categories, license_types, "")


class CatalogPage(QWidget):
    # object сохраняет Python int без ограничения 32-битного сигнала int.
    add_to_cart_requested = pyqtSignal(object)

    def __init__(self) -> None:
        super().__init__()
        self.filters_loaded = False
        self.is_loading = False
        self.offers_by_id: dict[int, dict] = {}

        title = QLabel("Каталог программ")
        title.setStyleSheet("font-size: 24px; font-weight: bold;")

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Название программы")
        self.search_button = QPushButton("Найти")

        self.category_combo = QComboBox()
        self.category_combo.addItem("Все категории", None)
        self.license_combo = QComboBox()
        self.license_combo.addItem("Все лицензии", None)

        self.min_price_input = QLineEdit()
        self.min_price_input.setPlaceholderText("Без ограничения")
        self.min_price_input.setMaximumWidth(150)
        self.max_price_input = QLineEdit()
        self.max_price_input.setPlaceholderText("Без ограничения")
        self.max_price_input.setMaximumWidth(150)
        self.reset_button = QPushButton("Сбросить")

        filters = QHBoxLayout()
        filters.addWidget(self.search_input)
        filters.addWidget(QLabel("Категория:"))
        filters.addWidget(self.category_combo)
        filters.addWidget(QLabel("Лицензия:"))
        filters.addWidget(self.license_combo)
        filters.addWidget(self.search_button)

        price_filters = QHBoxLayout()
        price_filters.addWidget(QLabel("Цена от, ₽:"))
        price_filters.addWidget(self.min_price_input)
        price_filters.addWidget(QLabel("Цена до, ₽:"))
        price_filters.addWidget(self.max_price_input)
        price_filters.addWidget(self.reset_button)
        price_filters.addStretch()

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([
            "Программа", "Версия", "Категория", "Лицензия", "Цена, ₽", "Свободно ключей",
        ])
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)

        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setPlaceholderText("Выберите предложение в таблице.")

        self.compatibility_button = QPushButton("Проверить совместимость")
        self.cart_button = QPushButton("В корзину")
        self.compatibility_button.setEnabled(False)
        self.cart_button.setEnabled(False)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(self.compatibility_button)
        actions.addWidget(self.cart_button)

        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addLayout(filters)
        layout.addLayout(price_filters)
        layout.addWidget(self.table, 2)
        layout.addWidget(QLabel("Информация о программе"))
        layout.addWidget(self.details, 1)
        layout.addLayout(actions)
        layout.addWidget(self.status)

        self.search_button.clicked.connect(self.load_catalog)
        self.search_input.returnPressed.connect(self.load_catalog)
        self.category_combo.currentIndexChanged.connect(self.load_catalog)
        self.license_combo.currentIndexChanged.connect(self.load_catalog)
        self.min_price_input.returnPressed.connect(self.load_catalog)
        self.max_price_input.returnPressed.connect(self.load_catalog)
        self.reset_button.clicked.connect(self.reset_filters)
        self.table.itemSelectionChanged.connect(self.show_selected_offer)
        self.compatibility_button.clicked.connect(self.open_compatibility)
        self.cart_button.clicked.connect(self.request_add_to_cart)

        QTimer.singleShot(0, self.load_catalog)

    def set_filters_enabled(self, enabled: bool) -> None:
        self.search_input.setEnabled(enabled)
        self.search_button.setEnabled(enabled)
        self.category_combo.setEnabled(enabled)
        self.license_combo.setEnabled(enabled)
        self.min_price_input.setEnabled(enabled)
        self.max_price_input.setEnabled(enabled)
        self.reset_button.setEnabled(enabled)

    def reset_filters(self) -> None:
        self.search_input.clear()
        self.min_price_input.clear()
        self.max_price_input.clear()
        self.category_combo.blockSignals(True)
        self.license_combo.blockSignals(True)
        self.category_combo.setCurrentIndex(0)
        self.license_combo.setCurrentIndex(0)
        self.category_combo.blockSignals(False)
        self.license_combo.blockSignals(False)
        self.load_catalog()

    def load_catalog(self) -> None:
        if self.is_loading:
            return
        self.is_loading = True
        self.set_filters_enabled(False)
        self.table.setEnabled(False)
        self.show_selected_offer()
        self.status.setText("Загружаем каталог…")

        task = CatalogTask(
            self.search_input.text(),
            self.category_combo.currentData(),
            self.license_combo.currentData(),
            self.min_price_input.text(),
            self.max_price_input.text(),
            not self.filters_loaded,
        )
        task.signals.finished.connect(self.show_results)
        QThreadPool.globalInstance().start(task)

    def fill_filters(self, categories: list, license_types: list) -> None:
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("Все категории", None)
        for category in categories:
            self.category_combo.addItem(category["name"], category["id"])
        self.category_combo.blockSignals(False)

        self.license_combo.blockSignals(True)
        self.license_combo.clear()
        self.license_combo.addItem("Все лицензии", None)
        for license_type in license_types:
            self.license_combo.addItem(license_type["name"], license_type["id"])
        self.license_combo.blockSignals(False)
        self.filters_loaded = True

    def show_results(
        self,
        offers: list,
        categories: list,
        license_types: list,
        error: str,
    ) -> None:
        if not error and not self.filters_loaded:
            self.fill_filters(categories, license_types)

        # Пока заполняется таблица, не реагируем на смену выделения.
        self.table.blockSignals(True)
        self.table.clearSelection()
        self.table.setRowCount(0)
        self.offers_by_id = {offer["offer_id"]: offer for offer in offers}
        self.table.setRowCount(len(offers))

        for row, offer in enumerate(offers):
            values = (
                offer["product_name"],
                offer["version"],
                offer["category_name"],
                offer["license_name"],
                f'{offer["price"]:.2f}'.replace(".", ","),
                str(offer["available_keys"]),
            )
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, offer["offer_id"])
                self.table.setItem(row, column, item)

        self.table.clearSelection()
        self.table.blockSignals(False)

        if error:
            self.status.setText(error)
        elif not offers:
            self.status.setText("Ничего не найдено.")
        else:
            self.status.setText(f"Найдено предложений: {len(offers)}")

        self.is_loading = False
        self.set_filters_enabled(True)
        self.table.setEnabled(True)
        self.show_selected_offer()

    def selected_offer(self) -> dict | None:
        if self.is_loading:
            return None
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        item = self.table.item(rows[0].row(), 0)
        if item is None:
            return None
        offer_id = item.data(Qt.ItemDataRole.UserRole)
        return self.offers_by_id.get(offer_id)

    def show_selected_offer(self) -> None:
        offer = self.selected_offer()
        self.compatibility_button.setEnabled(offer is not None)
        self.cart_button.setEnabled(offer is not None and offer["available_keys"] > 0)
        if offer is None:
            self.details.clear()
            return

        windows = offer["min_windows_version"]
        ram = offer["min_ram_mb"]
        disk = offer["min_disk_mb"]
        windows_text = f"Windows {windows} или новее" if windows is not None else "Не указано"
        ram_text = f"{ram} МБ" if ram is not None else "Не указано"
        disk_text = f"{disk} МБ" if disk is not None else "Не указано"
        description = offer["description"].strip() or "Описание отсутствует."

        self.details.setPlainText(
            f'{offer["product_name"]} — версия {offer["version"]}\n'
            f'Разработчик: {offer["developer"]}\n'
            f'Тип лицензии: {offer["license_name"]}\n'
            f'Свободных ключей: {offer["available_keys"]}\n\n'
            f'Описание: {description}\n\n'
            f'Минимальные требования:\n'
            f'ОС: {windows_text}\n'
            f'ОЗУ: {ram_text}\n'
            f'Свободное место: {disk_text}'
        )

    def open_compatibility(self) -> None:
        offer = self.selected_offer()
        if offer is not None:
            dialog = CompatibilityDialog(offer, self)
            dialog.exec()

    def request_add_to_cart(self) -> None:
        offer = self.selected_offer()
        if offer is None or offer["available_keys"] <= 0:
            return
        self.add_to_cart_requested.emit(offer["offer_id"])

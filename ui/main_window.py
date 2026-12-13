from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMainWindow, QPushButton, QStackedWidget, QVBoxLayout, QWidget
from services.auth import AuthError
from services.cart import CartError, add_offer
from ui.catalog_page import CatalogPage
from ui.cart_page import CartPage
from ui.history_page import HistoryPage
from ui.management_page import ManagementPage
from ui.login_page import LoginPage
from ui.register_page import RegisterPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Софтбокс')
        self.resize(1100, 750)
        self.current_user = None
        self.cart = {}
        self.session_pages = []
        self.catalog_page = self.cart_page = self.history_page = self.management_page = None
        self.login_page = LoginPage()
        self.register_page = RegisterPage()
        self.stack = QStackedWidget()
        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.register_page)
        self.user_label = QLabel()
        self.user_label.setTextFormat(Qt.TextFormat.PlainText)
        self.catalog_button = QPushButton('Каталог')
        self.cart_button = QPushButton('Корзина (0)')
        self.history_button = QPushButton('Мои покупки')
        self.management_button = QPushButton('Управление')
        self.logout_button = QPushButton('Выйти')
        self.navigation = QWidget()
        nav = QHBoxLayout(self.navigation)
        nav.addWidget(self.user_label)
        nav.addStretch()
        for widget in (self.catalog_button,self.cart_button,self.history_button,self.management_button,self.logout_button):
            nav.addWidget(widget)
        self.navigation.hide()
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.navigation)
        layout.addWidget(self.stack,1)
        self.setCentralWidget(central)
        self.login_page.authenticated.connect(self.open_session)
        self.login_page.registration_requested.connect(self.show_register)
        self.register_page.registered.connect(self.registration_finished)
        self.register_page.back_requested.connect(self.show_login)
        self.catalog_button.clicked.connect(self.show_catalog)
        self.cart_button.clicked.connect(self.show_cart)
        self.history_button.clicked.connect(self.show_history)
        self.management_button.clicked.connect(self.show_management)
        self.logout_button.clicked.connect(self.logout)
        self.show_login()

    def show_login(self):
        self.login_page.reset()
        self.stack.setCurrentWidget(self.login_page)

    def show_register(self):
        self.register_page.reset()
        self.stack.setCurrentWidget(self.register_page)

    def registration_finished(self,login):
        self.login_page.reset(login=login,message='Регистрация успешна. Войдите в аккаунт.')
        self.stack.setCurrentWidget(self.login_page)

    def open_session(self,user):
        names = {'customer':'Покупатель','manager':'Менеджер','admin':'Администратор'}
        role = user.get('role')
        if role not in names:
            self.login_page.reset(message='Неизвестная роль пользователя.')
            return
        self.current_user = user
        self.cart.clear()
        self.update_cart_count()
        self.user_label.setText(f"{user['login']} | {names[role]}")
        customer = role == 'customer'
        for widget in (self.catalog_button,self.cart_button,self.history_button):
            widget.setVisible(customer)
        self.management_button.setVisible(not customer)
        if customer:
            self.catalog_page = CatalogPage()
            self.cart_page = CartPage(user,self.cart)
            self.history_page = HistoryPage(user)
            self.catalog_page.add_to_cart_requested.connect(self.handle_add_to_cart)
            self.cart_page.changed.connect(self.update_cart_count)
            self.session_pages = [self.catalog_page,self.cart_page,self.history_page]
        else:
            self.management_page = ManagementPage(user)
            self.session_pages = [self.management_page]
        for page in self.session_pages:
            self.stack.addWidget(page)
        self.navigation.show()
        if customer:
            self.stack.setCurrentWidget(self.catalog_page)
        else:
            self.show_management()

    def show_catalog(self):
        if self.catalog_page is not None:
            self.stack.setCurrentWidget(self.catalog_page)
            self.catalog_page.load_catalog()

    def show_cart(self):
        if self.cart_page is not None:
            self.stack.setCurrentWidget(self.cart_page)
            self.cart_page.refresh()

    def show_history(self):
        if self.history_page is not None:
            self.stack.setCurrentWidget(self.history_page)
            self.history_page.refresh()

    def show_management(self):
        if self.management_page is not None:
            self.stack.setCurrentWidget(self.management_page)
            self.management_page.refresh_tab()

    def handle_add_to_cart(self,offer_id):
        try:
            add_offer(self.cart,self.current_user,offer_id)
        except (AuthError,CartError) as error:
            self.statusBar().showMessage(str(error),5000)
            return
        self.cart_page.cart_modified()
        self.statusBar().showMessage('Предложение добавлено в корзину.',3000)

    def update_cart_count(self):
        self.cart_button.setText(f'Корзина ({sum(self.cart.values())})')

    def logout(self):
        self.current_user = None
        self.cart.clear()
        self.update_cart_count()
        self.user_label.clear()
        self.statusBar().clearMessage()
        self.navigation.hide()
        self.show_login()
        for page in self.session_pages:
            self.stack.removeWidget(page)
            page.deleteLater()
        self.session_pages.clear()
        self.catalog_page = self.cart_page = self.history_page = self.management_page = None

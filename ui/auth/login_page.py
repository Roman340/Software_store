from PyQt6.QtCore import Qt, QThreadPool, pyqtSignal
from PyQt6.QtWidgets import QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from services.auth import authenticate
from ui.auth.auth_task import AuthTask


class LoginPage(QWidget):
    authenticated = pyqtSignal(dict)
    registration_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        title = QLabel('Вход')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet('font-size: 24px; font-weight: bold;')
        self.login_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.login_button = QPushButton('Войти')
        self.register_button = QPushButton('Регистрация')
        self.status = QLabel()
        self.status.setWordWrap(True)
        form = QFormLayout()
        form.addRow('Логин:', self.login_input)
        form.addRow('Пароль:', self.password_input)
        container = QWidget()
        container.setMaximumWidth(380)
        inner = QVBoxLayout(container)
        inner.addWidget(title)
        inner.addLayout(form)
        for widget in (self.login_button, self.register_button, self.status):
            inner.addWidget(widget)
        layout = QVBoxLayout(self)
        layout.addWidget(container, alignment=Qt.AlignmentFlag.AlignCenter)
        self.login_button.clicked.connect(self.handle_login)
        self.password_input.returnPressed.connect(self.handle_login)
        self.register_button.clicked.connect(self.open_registration)

    def handle_login(self):
        if not self.isEnabled():
            return
        self.setEnabled(False)
        self.status.setText('Выполняется вход…')
        task = AuthTask(authenticate, self.login_input.text(), self.password_input.text())
        task.signals.finished.connect(self.handle_result)
        QThreadPool.globalInstance().start(task)

    def handle_result(self, user, error):
        self.setEnabled(True)
        self.password_input.clear()
        self.status.setText(error)
        if not error:
            self.authenticated.emit(user)
        else:
            self.password_input.setFocus()

    def open_registration(self):
        self.password_input.clear()
        self.status.clear()
        self.registration_requested.emit()

    def reset(self, login='', message=''):
        self.login_input.setText(login)
        self.password_input.clear()
        self.status.setText(message)

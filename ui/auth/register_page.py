from PyQt6.QtCore import Qt, QThreadPool, pyqtSignal
from PyQt6.QtWidgets import QFormLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from services.auth import register
from ui.auth.auth_task import AuthTask


class RegisterPage(QWidget):
    registered = pyqtSignal(str)
    back_requested = pyqtSignal()

    def __init__(self):
        super().__init__()
        title = QLabel('Регистрация')
        title.setStyleSheet('font-size: 24px; font-weight: bold;')
        self.login_input = QLineEdit()
        self.password_input = QLineEdit()
        self.password_repeat_input = QLineEdit()
        for field in (self.password_input, self.password_repeat_input):
            field.setEchoMode(QLineEdit.EchoMode.Password)
        self.register_button = QPushButton('Зарегистрироваться')
        self.back_button = QPushButton('Назад')
        self.status = QLabel()
        self.status.setWordWrap(True)
        form = QFormLayout()
        form.addRow('Логин (3–50 символов):', self.login_input)
        form.addRow('Пароль (8–128 символов):', self.password_input)
        form.addRow('Повтор пароля:', self.password_repeat_input)
        container = QWidget()
        container.setMaximumWidth(440)
        inner = QVBoxLayout(container)
        inner.addWidget(title)
        inner.addLayout(form)
        for widget in (self.register_button, self.back_button, self.status):
            inner.addWidget(widget)
        layout = QVBoxLayout(self)
        layout.addWidget(container, alignment=Qt.AlignmentFlag.AlignCenter)
        self.register_button.clicked.connect(self.handle_register)
        self.password_repeat_input.returnPressed.connect(self.handle_register)
        self.back_button.clicked.connect(self.go_back)

    def handle_register(self):
        if not self.isEnabled():
            return
        self.setEnabled(False)
        self.status.setText('Выполняется регистрация…')
        task = AuthTask(register, self.login_input.text(), self.password_input.text(),
                        self.password_repeat_input.text())
        task.signals.finished.connect(self.handle_result)
        QThreadPool.globalInstance().start(task)

    def handle_result(self, user, error):
        self.setEnabled(True)
        if error:
            self.status.setText(error)
            return
        self.reset()
        self.registered.emit(user['login'])

    def go_back(self):
        self.reset()
        self.back_requested.emit()

    def reset(self):
        for field in (self.login_input, self.password_input, self.password_repeat_input):
            field.clear()
        self.status.clear()

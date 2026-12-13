import logging
from PyQt6.QtCore import QObject, QRunnable, pyqtSignal
from services.auth import AuthError


class AuthSignals(QObject):
    finished = pyqtSignal(dict, str)


class AuthTask(QRunnable):
    def __init__(self, operation, *args):
        super().__init__()
        self.operation = operation
        self.args = args
        self.signals = AuthSignals()

    def run(self):
        try:
            user = self.operation(*self.args)
        except AuthError as error:
            self.signals.finished.emit({}, str(error))
        except Exception:
            logging.error('Неожиданная ошибка авторизации.')
            self.signals.finished.emit({}, 'Произошла непредвиденная ошибка.')
        else:
            self.signals.finished.emit(user, '')

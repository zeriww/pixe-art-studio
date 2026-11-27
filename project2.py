
import sys
import sqlite3
from PyQt6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
                             QGridLayout, QLabel, QLineEdit, QPushButton,
                             QMessageBox, QMainWindow, QTabWidget,
                             QColorDialog, QFileDialog, QComboBox)
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtCore import Qt



def init_db():
    """Создаём файл users.db и таблицы, если их нет."""
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    # таблица пользователей
    cur.execute("""CREATE TABLE IF NOT EXISTS users
                   (login TEXT PRIMARY KEY, password TEXT)""")
    cur.execute("""CREATE TABLE IF NOT EXISTS settings
                   (login TEXT PRIMARY KEY, theme TEXT)""")
    conn.commit()
    conn.close()


def add_user(login, password):
    """Добавляем нового пользователя. Если логин занят — возвращаем False."""
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    # проверяем, есть ли уже такой логин
    cur.execute("SELECT login FROM users WHERE login=?", (login,))
    if cur.fetchone() is not None:
        conn.close()
        return False
    # добавляем нового
    cur.execute("INSERT INTO users (login, password) VALUES (?, ?)", (login, password))
    conn.commit()
    conn.close()
    return True


def check_user(login, password):
    """Проверяем, есть ли такой пользователь с таким паролем."""
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE login=? AND password=?", (login, password))
    user = cur.fetchone()
    conn.close()
    return user is not None


def save_theme(login, theme):
    """Сохраняем тему пользователя в базу."""
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("DELETE FROM settings WHERE login=?", (login,))
    cur.execute("INSERT INTO settings (login, theme) VALUES (?, ?)", (login, theme))
    conn.commit()
    conn.close()


def load_theme(login):
    """Загружаем тему пользователя. Если нет — светлая."""
    conn = sqlite3.connect("users.db")
    cur = conn.cursor()
    cur.execute("SELECT theme FROM settings WHERE login=?", (login,))
    row = cur.fetchone()
    conn.close()
    if row is None:
        return "Светлая"
    return row[0]



class App(QMainWindow):
    def __init__(self, login):
        super().__init__()
        self.login = login
        self.setWindowTitle("Pixel Art Studio — " + login)
        self.resize(500, 580)
        self.color = QColor("black")
        self.buttons = {}

        menu = self.menuBar()
        file_menu = menu.addMenu("Файл")
        file_menu.addAction("Выход", self.close)
        help_menu = menu.addMenu("Справка")
        help_menu.addAction("О программе", self.show_about)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.make_editor(), "Редактор")
        self.tabs.addTab(self.make_settings(), "Настройки")
        self.setCentralWidget(self.tabs)

        theme = load_theme(self.login)
        self.combo.setCurrentText(theme)
        self.change_theme(theme)

    def show_about(self):
        QMessageBox.about(self, "О программе", "Pixel Art Studio v1.0\nСделано на PyQt6")

    def make_editor(self):
        w = QWidget()
        lay = QVBoxLayout(w)
        grid = QGridLayout()
        grid.setSpacing(0)

        for r in range(16):
            for c in range(16):
                b = QPushButton()
                b.setFixedSize(25, 25)
                b.setStyleSheet("background: white; border: 1px solid #ddd;")
                b.clicked.connect(self.paint)
                grid.addWidget(b, r, c)
                self.buttons[(r, c)] = b

        # кнопки управления
        ctrl = QHBoxLayout()
        btn_color = QPushButton("Цвет")
        btn_color.clicked.connect(self.pick_color)
        btn_clear = QPushButton("Очистить")
        btn_clear.clicked.connect(self.clear)
        btn_save = QPushButton("Сохранить")
        btn_save.clicked.connect(self.save)
        ctrl.addWidget(btn_color)
        ctrl.addWidget(btn_clear)
        ctrl.addWidget(btn_save)

        lay.addLayout(grid)
        lay.addLayout(ctrl)
        return w

    def paint(self):
        """Красим кнопку, на которую нажали."""
        btn = self.sender()
        btn.setStyleSheet("background: " + self.color.name() + "; border: 1px solid #ddd;")

    def pick_color(self):
        """Открываем диалог выбора цвета."""
        c = QColorDialog.getColor(self.color, self, "Выбери цвет")
        if c.isValid():
            self.color = c

    def clear(self):
        """Стираем все пиксели (делаем белыми)."""
        for b in self.buttons.values():
            b.setStyleSheet("background: white; border: 1px solid #ddd;")

    def get_image(self):
        """Собираем рисунок 16x16 из цветов кнопок."""
        img = QImage(16, 16, QImage.Format.Format_RGB32)
        img.fill(QColor("white"))
        for (r, c), b in self.buttons.items():
            style = b.styleSheet()
            color_text = style.split(":")[1].split(";")[0].strip()
            img.setPixelColor(c, r, QColor(color_text))
        return img.scaled(320, 320)

    def save(self):
        """Сохраняем рисунок в PNG."""
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить рисунок", "art.png", "PNG (*.png)")
        if path:
            self.get_image().save(path)
            QMessageBox.information(self, "Готово", "Рисунок сохранён!")

    def make_settings(self):
        w = QWidget()
        lay = QVBoxLayout(w)

        lay.addWidget(QLabel("Тема оформления:"))
        self.combo = QComboBox()
        self.combo.addItems(["Светлая", "Тёмная"])
        lay.addWidget(self.combo)

        btn_apply = QPushButton("Применить настройки")
        btn_apply.clicked.connect(self.apply_settings)
        lay.addWidget(btn_apply)

        lay.addStretch()
        return w

    def apply_settings(self):
        """Применяем и сохраняем выбранную тему."""
        theme = self.combo.currentText()
        self.change_theme(theme)
        save_theme(self.login, theme)
        QMessageBox.information(self, "Готово", "Настройки применены!")

    def change_theme(self, theme):
        """Меняем цвета интерфейса через CSS."""
        if theme == "Тёмная":
            self.setStyleSheet("""
                QMainWindow, QWidget { background-color: #2b2b2b; color: white; }
                QPushButton { background-color: #444; color: white; border: 1px solid #555; }
                QComboBox, QLabel { color: white; }
            """)
        else:
            self.setStyleSheet("")



class Login(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Вход")
        self.resize(260, 200)

        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Авторизация"))

        self.login = QLineEdit()
        self.login.setPlaceholderText("Логин")
        lay.addWidget(self.login)

        self.passw = QLineEdit()
        self.passw.setPlaceholderText("Пароль")
        self.passw.setEchoMode(QLineEdit.EchoMode.Password)
        lay.addWidget(self.passw)

        btn_login = QPushButton("Войти")
        btn_login.clicked.connect(self.check)
        lay.addWidget(btn_login)

        btn_register = QPushButton("Регистрация")
        btn_register.clicked.connect(self.register)
        lay.addWidget(btn_register)

    def keyPressEvent(self, event):
        """Если нажали Enter — входим."""
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            self.check()
        else:
            super().keyPressEvent(event)

    def check(self):
        """Проверяем логин и пароль."""
        if check_user(self.login.text(), self.passw.text()):
            self.main = App(self.login.text())
            self.main.show()
            self.close()
        else:
            QMessageBox.warning(self, "Ошибка", "Неверный логин или пароль!")

    def register(self):
        """Создаём новый аккаунт."""
        if self.login.text() == "" or self.passw.text() == "":
            QMessageBox.warning(self, "Ошибка", "Заполни все поля!")
            return
        if add_user(self.login.text(), self.passw.text()):
            QMessageBox.information(self, "Успех", "Аккаунт создан! Теперь войди.")
        else:
            QMessageBox.warning(self, "Ошибка", "Такой логин уже существует!")



if __name__ == "__main__":
    init_db() # создаём базу
    app = QApplication(sys.argv)
    login = Login()
    login.show()
    sys.exit(app.exec())

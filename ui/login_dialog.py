"""Login/Register dialog for Pro Planner sync."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLabel, QLineEdit,
    QPushButton, QTabWidget, QVBoxLayout, QWidget,
)

from ..core import api_client


class LoginDialog(QDialog):
    """دو تب: ورود / ثبت‌نام. نتیجه با سیگنال accepted یا rejected اعلام می‌شود."""

    def __init__(self, parent=None, server_url: str = ""):
        super().__init__(parent)
        self.setWindowTitle("ورود به پلنر حرفه‌ای")
        self.setFixedSize(420, 420)
        self.setWindowFlags(Qt.WindowType.Dialog)
        self._result_token: str | None = None
        self._result_email: str = ""

        if server_url:
            api_client.API_BASE = server_url

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)

        title = QLabel("📊  پلنر حرفه‌ای")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        root.addWidget(title)

        sub = QLabel("ورود به حساب یا ثبت‌نام برای همگام‌سازی بین دستگاه‌ها")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub.setStyleSheet("color: #888; font-size: 13px;")
        root.addWidget(sub)

        # Tab widget
        tabs = QTabWidget()

        # --- Login tab ---
        login_form = QFormLayout()
        self.login_email = QLineEdit()
        self.login_email.setPlaceholderText("you@example.com")
        self.login_password = QLineEdit()
        self.login_password.setPlaceholderText("••••••")
        self.login_password.setEchoMode(QLineEdit.EchoMode.Password)
        login_form.addRow("ایمیل:", self.login_email)
        login_form.addRow("گذرواژه:", self.login_password)

        login_submit = QPushButton("ورود")
        login_submit.setFixedHeight(38)
        login_form.addRow(login_submit)

        login_widget = _wrap_form(login_form)
        tabs.addTab(login_widget, "ورود")

        # --- Register tab ---
        reg_form = QFormLayout()
        self.reg_email = QLineEdit()
        self.reg_email.setPlaceholderText("you@example.com")
        self.reg_password = QLineEdit()
        self.reg_password.setPlaceholderText("حداقل ۶ کاراکتر")
        self.reg_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.reg_password2 = QLineEdit()
        self.reg_password2.setPlaceholderText("تأیید گذرواژه")
        self.reg_password2.setEchoMode(QLineEdit.EchoMode.Password)
        reg_form.addRow("ایمیل:", self.reg_email)
        reg_form.addRow("گذرواژه:", self.reg_password)
        reg_form.addRow("تأیید گذرواژه:", self.reg_password2)

        reg_submit = QPushButton("ثبت‌نام")
        reg_submit.setFixedHeight(38)
        reg_form.addRow(reg_submit)

        reg_widget = _wrap_form(reg_form)
        tabs.addTab(reg_widget, "ثبت‌نام")

        root.addWidget(tabs)

        # Error label
        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #ef4444; font-size: 12px;")
        self.error_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.error_label)

        # Offline button
        offline_btn = QPushButton("ادامه بدون حساب (آفلاین)")
        offline_btn.setFixedHeight(38)
        offline_btn.setStyleSheet("font-size: 12px; color: #888;")
        offline_btn.clicked.connect(self._offline)
        root.addWidget(offline_btn)

        # Wire buttons
        login_submit.clicked.connect(lambda: self._submit("login"))
        reg_submit.clicked.connect(lambda: self._submit("register"))

    def _offline(self):
        self._result_token = None
        self._result_email = ""
        self.accept()

    def _submit(self, mode: str):
        self.error_label.setText("")
        if mode == "login":
            email = self.login_email.text().strip()
            password = self.login_password.text()
            if not email or not password:
                self.error_label.setText("ایمیل و گذرواژه را وارد کنید")
                return
            try:
                result = api_client.login(email, password)
                self._result_token = result["token"]
                self._result_email = email
                self.accept()
            except api_client.ApiError as e:
                self.error_label.setText(str(e))
        else:
            email = self.reg_email.text().strip()
            password = self.reg_password.text()
            password2 = self.reg_password2.text()
            if not email or not password:
                self.error_label.setText("ایمیل و گذرواژه را وارد کنید")
                return
            if len(password) < 6:
                self.error_label.setText("گذرواژه باید حداقل ۶ کاراکتر باشد")
                return
            if password != password2:
                self.error_label.setText("گذرواژه‌ها یکسان نیستند")
                return
            try:
                result = api_client.register(email, password)
                self._result_token = result["token"]
                self._result_email = email
                self.accept()
            except api_client.ApiError as e:
                self.error_label.setText(str(e))

    @property
    def result_token(self) -> str | None:
        return self._result_token

    @property
    def result_email(self) -> str:
        return self._result_email


def _wrap_form(form) -> QWidget:
    w = QWidget()
    layout = QVBoxLayout(w)
    layout.setContentsMargins(10, 10, 10, 10)
    layout.addLayout(form)
    return w

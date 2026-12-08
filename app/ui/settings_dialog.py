import keyring
import json
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem,
    QLabel, QMessageBox, QGroupBox, QWidget
)
from PyQt6.QtCore import Qt
from app.utils.config import ConfigManager


class NASSettingsDialog(QDialog):
    def __init__(self, config_manager: ConfigManager, parent=None):
        super().__init__(parent)
        self.config = config_manager
        self.setWindowTitle("NAS 설정")
        self.setMinimumSize(520, 480)
        self._build_ui()
        self._load_nas_list()

    # ── UI 구성 ──────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)

        # ① 등록된 NAS 목록
        list_group = QGroupBox("등록된 NAS 목록")
        list_layout = QVBoxLayout(list_group)

        self.nas_list = QListWidget()
        self.nas_list.setMinimumHeight(120)
        self.nas_list.currentRowChanged.connect(self._on_select)
        list_layout.addWidget(self.nas_list)

        list_btn_row = QHBoxLayout()
        self.btn_delete = QPushButton("🗑 선택 삭제")
        self.btn_delete.setEnabled(False)
        self.btn_delete.clicked.connect(self._delete_nas)
        self.btn_test = QPushButton("🔌 연결 테스트")
        self.btn_test.setEnabled(False)
        self.btn_test.clicked.connect(self._test_connection)
        list_btn_row.addWidget(self.btn_test)
        list_btn_row.addStretch()
        list_btn_row.addWidget(self.btn_delete)
        list_layout.addLayout(list_btn_row)

        root.addWidget(list_group)

        # ② 새 NAS 추가 폼
        add_group = QGroupBox("새 NAS 추가")
        form = QFormLayout(add_group)
        form.setSpacing(8)

        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText("예: 사무실NAS")
        form.addRow("이름 *", self.input_name)

        self.input_host = QLineEdit()
        self.input_host.setPlaceholderText("예: 192.168.1.100  또는  \\\\서버명")
        form.addRow("주소 *", self.input_host)

        self.input_share = QLineEdit()
        self.input_share.setPlaceholderText("예: shared  또는  data")
        form.addRow("공유 폴더", self.input_share)

        self.input_user = QLineEdit()
        self.input_user.setPlaceholderText("예: admin")
        form.addRow("아이디", self.input_user)

        self.input_pw = QLineEdit()
        self.input_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_pw.setPlaceholderText("비밀번호")
        form.addRow("비밀번호", self.input_pw)

        self.input_path = QLineEdit()
        self.input_path.setPlaceholderText("예: /documents  (비워두면 루트)")
        form.addRow("검색 경로", self.input_path)

        btn_add_row = QHBoxLayout()
        btn_add_row.addStretch()
        self.btn_add = QPushButton("➕ NAS 추가")
        self.btn_add.setFixedHeight(36)
        self.btn_add.setStyleSheet(
            "QPushButton { background-color: #0078d4; color: white; "
            "border-radius: 4px; font-weight: bold; }"
            "QPushButton:hover { background-color: #106ebe; }"
        )
        self.btn_add.clicked.connect(self._add_nas)
        btn_add_row.addWidget(self.btn_add)
        form.addRow("", btn_add_row)

        root.addWidget(add_group)

        # ③ 하단 닫기 버튼
        close_row = QHBoxLayout()
        close_row.addStretch()
        btn_close = QPushButton("닫기")
        btn_close.setFixedWidth(80)
        btn_close.clicked.connect(self.accept)
        close_row.addWidget(btn_close)
        root.addLayout(close_row)

    # ── 목록 로드 ─────────────────────────────────────────
    def _load_nas_list(self):
        self.nas_list.clear()
        for nas in self.config.get_nas_list():
            name = nas.get("name", "이름없음")
            host = nas.get("host", "")
            item = QListWidgetItem(f"  {name}  ({host})")
            item.setData(Qt.ItemDataRole.UserRole, nas)
            self.nas_list.addItem(item)

    # ── 항목 선택 ─────────────────────────────────────────
    def _on_select(self, row):
        enabled = row >= 0
        self.btn_delete.setEnabled(enabled)
        self.btn_test.setEnabled(enabled)

    # ── NAS 추가 ──────────────────────────────────────────
    def _add_nas(self):
        name = self.input_name.text().strip()
        host = self.input_host.text().strip()
        share = self.input_share.text().strip()
        user = self.input_user.text().strip()
        pw = self.input_pw.text()
        path = self.input_path.text().strip() or "/"

        if not name:
            QMessageBox.warning(self, "입력 오류", "이름을 입력해주세요.")
            self.input_name.setFocus()
            return
        if not host:
            QMessageBox.warning(self, "입력 오류", "NAS 주소를 입력해주세요.")
            self.input_host.setFocus()
            return

        # 이름 중복 확인
        existing = [n.get("name") for n in self.config.get_nas_list()]
        if name in existing:
            QMessageBox.warning(self, "중복", f"'{name}' 이름의 NAS가 이미 있습니다.")
            return

        # 비밀번호는 keyring 에 저장
        if pw:
            try:
                keyring.set_password("nas_search", f"{name}_password", pw)
            except Exception:
                pass  # keyring 실패 시 무시

        nas_entry = {
            "name": name,
            "host": host,
            "share": share,
            "username": user,
            "path": path,
        }

        self.config.add_nas(nas_entry)

        # 입력 초기화
        self.input_name.clear()
        self.input_host.clear()
        self.input_share.clear()
        self.input_user.clear()
        self.input_pw.clear()
        self.input_path.clear()

        self._load_nas_list()
        QMessageBox.information(self, "추가 완료", f"'{name}' NAS가 추가되었습니다.")

    # ── NAS 삭제 ──────────────────────────────────────────
    def _delete_nas(self):
        row = self.nas_list.currentRow()
        if row < 0:
            return
        item = self.nas_list.item(row)
        nas = item.data(Qt.ItemDataRole.UserRole)
        name = nas.get("name", "")

        reply = QMessageBox.question(
            self, "삭제 확인",
            f"'{name}' NAS를 삭제할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.config.remove_nas(name)
            try:
                keyring.delete_password("nas_search", f"{name}_password")
            except Exception:
                pass
            self._load_nas_list()

    # ── 연결 테스트 ───────────────────────────────────────
    def _test_connection(self):
        row = self.nas_list.currentRow()
        if row < 0:
            return
        item = self.nas_list.item(row)
        nas = item.data(Qt.ItemDataRole.UserRole)

        try:
            from app.core.nas_connector import NASConnector
            connector = NASConnector(nas, self.config)
            ok, msg = connector.test_connection()
            if ok:
                QMessageBox.information(self, "연결 성공", f"✅ {msg}")
            else:
                QMessageBox.warning(self, "연결 실패", f"❌ {msg}")
        except Exception as e:
            QMessageBox.critical(self, "오류", str(e))

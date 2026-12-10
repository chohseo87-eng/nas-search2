# app/settings_dialog.py
import re
from PyQt6.QtWidgets import (
    QDialog, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QListWidget,
    QMessageBox, QFormLayout, QGroupBox, QCheckBox,
    QScrollArea, QFrame
)
from PyQt6.QtCore import Qt


# ── 카테고리별 확장자 정의 ────────────────────────────────────────
EXTENSION_CATEGORIES = {
    "📝 한글 문서": [
        ".hwp", ".hwpx", ".hml", ".hwt"
    ],
    "📄 MS Word": [
        ".doc", ".docx", ".docm", ".dot", ".dotx", ".dotm",
        ".rtf", ".odt", ".wps"
    ],
    "📊 MS Excel": [
        ".xls", ".xlsx", ".xlsm", ".xlsb", ".xlt", ".xltx", ".xltm",
        ".csv", ".tsv", ".ods"
    ],
    "📊 MS PowerPoint": [
        ".ppt", ".pptx", ".pptm", ".pot", ".potx", ".potm",
        ".pps", ".ppsx", ".odp"
    ],
    "📕 PDF / 전자문서": [
        ".pdf", ".xps", ".oxps", ".epub", ".djvu"
    ],
    "📃 텍스트 / 마크업": [
        ".txt", ".md", ".markdown", ".rst", ".log",
        ".xml", ".html", ".htm", ".tex"
    ],
    "⚙️ 설정 / 구성 파일": [
        ".ini", ".cfg", ".conf", ".yaml", ".yml", ".toml", ".json"
    ],
    "🗜️ 압축 파일": [
        ".zip", ".7z", ".rar", ".tar", ".gz", ".bz2"
    ],
    "💻 코드 파일": [
        ".py", ".js", ".ts", ".java", ".c", ".cpp", ".cs",
        ".go", ".rb", ".php", ".sql", ".sh", ".bat", ".ps1",
        ".swift", ".kt"
    ],
    "🖼️ 이미지 문서": [
        ".tif", ".tiff"
    ],
    "📐 CAD / 도면": [
        ".dwg", ".dxf"
    ],
    "🗂️ 기타 오피스": [
        ".vsd", ".vsdx", ".mpp", ".pub", ".one", ".wpd", ".wri"
    ],
    "📚 전자책": [
        ".mobi", ".azw", ".azw3"
    ],
}


# ── 확장자 탭 ─────────────────────────────────────────────────────
class ExtensionTab(QWidget):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self._category_checkboxes = {}
        self._ext_checkboxes = {}
        self._build_ui()
        self._load_current_state()

    def _build_ui(self):
        root_layout = QVBoxLayout(self)
        root_layout.setSpacing(6)

        # 상단 버튼 바
        top_bar = QHBoxLayout()
        lbl = QLabel("카테고리별로 체크하거나 직접 확장자를 추가하세요")
        lbl.setStyleSheet("font-weight: bold; font-size: 13px;")
        top_bar.addWidget(lbl)
        top_bar.addStretch()

        select_all_btn = QPushButton("전체 선택")
        select_all_btn.setFixedWidth(80)
        select_all_btn.clicked.connect(lambda: self._set_all(True))

        deselect_all_btn = QPushButton("전체 해제")
        deselect_all_btn.setFixedWidth(80)
        deselect_all_btn.clicked.connect(lambda: self._set_all(False))

        self.count_label = QLabel()
        self.count_label.setStyleSheet("color: #555; font-size: 12px;")

        top_bar.addWidget(select_all_btn)
        top_bar.addWidget(deselect_all_btn)
        top_bar.addWidget(self.count_label)
        root_layout.addLayout(top_bar)

        # 스크롤 영역 (카테고리 체크박스)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(8)

        for category, exts in EXTENSION_CATEGORIES.items():
            group = self._make_category_group(category, exts)
            scroll_layout.addWidget(group)

        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        root_layout.addWidget(scroll, stretch=1)

        # 기타 직접 추가 영역
        custom_group = QGroupBox("➕ 기타 — 직접 확장자 추가")
        custom_group.setStyleSheet("QGroupBox { font-weight: bold; }")
        custom_layout = QVBoxLayout(custom_group)

        input_row = QHBoxLayout()
        self.ext_input = QLineEdit()
        self.ext_input.setPlaceholderText(
            "확장자 입력 후 Enter  (예: .hwpx  또는  hwpx,  여러 개는 쉼표로 구분)"
        )
        self.ext_input.returnPressed.connect(self._add_custom_extension)

        add_btn = QPushButton("추가")
        add_btn.setFixedWidth(60)
        add_btn.clicked.connect(self._add_custom_extension)

        input_row.addWidget(self.ext_input)
        input_row.addWidget(add_btn)
        custom_layout.addLayout(input_row)

        custom_list_label = QLabel("직접 추가한 확장자:")
        custom_list_label.setStyleSheet("color: #555; font-size: 12px;")
        custom_layout.addWidget(custom_list_label)

        self.custom_list = QListWidget()
        self.custom_list.setFixedHeight(90)
        self.custom_list.setSelectionMode(
            QListWidget.SelectionMode.ExtendedSelection
        )
        custom_layout.addWidget(self.custom_list)

        custom_del_btn = QPushButton("선택 항목 삭제")
        custom_del_btn.setStyleSheet("color: red;")
        custom_del_btn.setFixedWidth(120)
        custom_del_btn.clicked.connect(self._remove_custom_extension)
        custom_layout.addWidget(
            custom_del_btn, alignment=Qt.AlignmentFlag.AlignRight
        )

        root_layout.addWidget(custom_group)

    def _make_category_group(self, category: str, exts: list) -> QGroupBox:
        group = QGroupBox()
        group.setStyleSheet("""
            QGroupBox {
                border: 1px solid #ddd;
                border-radius: 6px;
                margin-top: 4px;
                padding: 6px;
            }
        """)
        layout = QVBoxLayout(group)
        layout.setSpacing(4)

        # 카테고리 헤더 체크박스
        header_row = QHBoxLayout()
        cat_cb = QCheckBox(f"  {category}")
        cat_cb.setStyleSheet("font-weight: bold; font-size: 13px;")
        cat_cb.setTristate(True)
        cat_cb.clicked.connect(
            lambda checked, c=category: self._toggle_category(c, checked)
        )
        self._category_checkboxes[category] = cat_cb
        header_row.addWidget(cat_cb)
        header_row.addStretch()
        layout.addLayout(header_row)

        # 확장자 체크박스 (8개마다 줄바꿈)
        ext_row = QHBoxLayout()
        ext_row.setSpacing(4)
        ext_row.setContentsMargins(20, 0, 0, 0)

        for i, ext in enumerate(exts):
            cb = QCheckBox(ext)
            cb.setStyleSheet("font-size: 12px;")
            cb.stateChanged.connect(
                lambda _, c=category: self._on_ext_changed(c)
            )
            cb.stateChanged.connect(self._update_count)
            self._ext_checkboxes[ext] = cb
            ext_row.addWidget(cb)

            if (i + 1) % 8 == 0:
                layout.addLayout(ext_row)
                ext_row = QHBoxLayout()
                ext_row.setSpacing(4)
                ext_row.setContentsMargins(20, 0, 0, 0)

        if ext_row.count() > 0:
            ext_row.addStretch()
            layout.addLayout(ext_row)

        return group

    def _load_current_state(self):
        current = set(self.config.index_extensions)

        all_category_exts = set()
        for exts in EXTENSION_CATEGORIES.values():
            all_category_exts.update(exts)

        for ext, cb in self._ext_checkboxes.items():
            cb.setChecked(ext in current)

        for category in EXTENSION_CATEGORIES:
            self._on_ext_changed(category)

        # 카테고리에 없는 항목은 직접 추가 목록에
        custom_exts = current - all_category_exts
        for ext in sorted(custom_exts):
            self.custom_list.addItem(ext)

        self._update_count()

    def _toggle_category(self, category: str, checked: bool):
        exts = EXTENSION_CATEGORIES.get(category, [])
        for ext in exts:
            if ext in self._ext_checkboxes:
                self._ext_checkboxes[ext].setChecked(checked)
        self._update_count()

    def _on_ext_changed(self, category: str):
        exts = EXTENSION_CATEGORIES.get(category, [])
        cat_cb = self._category_checkboxes.get(category)
        if not cat_cb:
            return

        checked_count = sum(
            1 for ext in exts
            if ext in self._ext_checkboxes
            and self._ext_checkboxes[ext].isChecked()
        )

        cat_cb.blockSignals(True)
        if checked_count == 0:
            cat_cb.setCheckState(Qt.CheckState.Unchecked)
        elif checked_count == len(exts):
            cat_cb.setCheckState(Qt.CheckState.Checked)
        else:
            cat_cb.setCheckState(Qt.CheckState.PartiallyChecked)
        cat_cb.blockSignals(False)

    def _set_all(self, checked: bool):
        for cb in self._ext_checkboxes.values():
            cb.setChecked(checked)
        self._update_count()

    def _update_count(self):
        checked = sum(
            1 for cb in self._ext_checkboxes.values() if cb.isChecked()
        )
        custom = self.custom_list.count() if hasattr(self, "custom_list") else 0
        self.count_label.setText(f"✅ 총 {checked + custom}개 선택됨")

    def _add_custom_extension(self):
        raw = self.ext_input.text().strip().lower()
        if not raw:
            return

        items = [x.strip() for x in raw.split(",") if x.strip()]
        added, skipped = [], []

        all_category_exts = set()
        for exts in EXTENSION_CATEGORIES.values():
            all_category_exts.update(exts)

        existing_custom = [
            self.custom_list.item(i).text()
            for i in range(self.custom_list.count())
        ]

        for item in items:
            if not item.startswith("."):
                item = "." + item
            if item == ".":
                continue
            if not re.match(r'^\.[a-z0-9_+\-]+$', item):
                skipped.append(f"{item}(형식오류)")
                continue

            # 카테고리에 있으면 해당 체크박스 자동 체크
            if item in all_category_exts:
                if item in self._ext_checkboxes:
                    self._ext_checkboxes[item].setChecked(True)
                added.append(item)
                continue

            if item in existing_custom:
                skipped.append(f"{item}(중복)")
                continue

            self.custom_list.addItem(item)
            existing_custom.append(item)
            added.append(item)

        self.ext_input.clear()
        self._update_count()

        if skipped:
            QMessageBox.information(
                self, "일부 건너뜀",
                f"추가됨: {', '.join(added) if added else '없음'}\n"
                f"건너뜀: {', '.join(skipped)}"
            )

    def _remove_custom_extension(self):
        selected = self.custom_list.selectedItems()
        if not selected:
            QMessageBox.information(self, "선택 없음", "삭제할 항목을 선택해주세요.")
            return
        for item in selected:
            self.custom_list.takeItem(self.custom_list.row(item))
        self._update_count()

    def get_extensions(self) -> list:
        result = set()
        for ext, cb in self._ext_checkboxes.items():
            if cb.isChecked():
                result.add(ext)
        for i in range(self.custom_list.count()):
            result.add(self.custom_list.item(i).text())
        return sorted(result)


# ── NAS 탭 ────────────────────────────────────────────────────────
class NasTab(QWidget):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("🖥️ NAS / 공유 폴더 목록"))

        self.nas_list_widget = QListWidget()
        self._refresh_list()
        layout.addWidget(self.nas_list_widget)

        form = QFormLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("표시 이름 (예: 회사NAS)")
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText(
            "경로 (예: \\\\192.168.0.10\\share  또는  file://Desktop-xxx/share)"
        )
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("사용자명 (없으면 비워두세요)")
        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_input.setPlaceholderText("비밀번호 (없으면 비워두세요)")

        form.addRow("이름:", self.name_input)
        form.addRow("경로:", self.path_input)
        form.addRow("계정:", self.user_input)
        form.addRow("비밀번호:", self.pass_input)
        layout.addLayout(form)

        btn_row = QHBoxLayout()
        add_btn = QPushButton("추가")
        add_btn.clicked.connect(self._add_nas)
        del_btn = QPushButton("선택 삭제")
        del_btn.setStyleSheet("color: red;")
        del_btn.clicked.connect(self._remove_nas)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(del_btn)
        layout.addLayout(btn_row)

    def _refresh_list(self):
        self.nas_list_widget.clear()
        for nas in self.config.nas_connections:
            self.nas_list_widget.addItem(
                f"{nas.get('name', '이름없음')}  →  {nas.get('path', '')}"
            )

    def _add_nas(self):
        name = self.name_input.text().strip()
        path = self.path_input.text().strip()
        if not name or not path:
            QMessageBox.warning(self, "입력 오류", "이름과 경로는 필수입니다.")
            return
        self.config.add_nas({
            "name": name,
            "path": path,
            "username": self.user_input.text().strip(),
            "password": self.pass_input.text().strip()
        })
        self._refresh_list()
        self.name_input.clear()
        self.path_input.clear()
        self.user_input.clear()
        self.pass_input.clear()

    def _remove_nas(self):
        row = self.nas_list_widget.currentRow()
        if row < 0:
            QMessageBox.information(self, "선택 없음", "삭제할 NAS를 선택해주세요.")
            return
        reply = QMessageBox.question(
            self, "삭제 확인", "선택한 NAS를 삭제하시겠습니까?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.config.remove_nas(row)
            self._refresh_list()


# ── 메인 설정 다이얼로그 ──────────────────────────────────────────
class SettingsDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("설정")
        self.setMinimumSize(700, 620)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        self.tabs = QTabWidget()
        self.nas_tab = NasTab(self.config)
        self.ext_tab = ExtensionTab(self.config)

        self.tabs.addTab(self.nas_tab, "🖥️ NAS 관리")
        self.tabs.addTab(self.ext_tab, "📄 확장자 관리")
        layout.addWidget(self.tabs)

        btn_row = QHBoxLayout()
        save_btn = QPushButton("💾 저장")
        save_btn.setStyleSheet("font-weight: bold; padding: 6px 20px;")
        save_btn.clicked.connect(self._save)
        close_btn = QPushButton("닫기")
        close_btn.setStyleSheet("padding: 6px 20px;")
        close_btn.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(save_btn)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _save(self):
        self.config.index_extensions = self.ext_tab.get_extensions()
        QMessageBox.information(self, "저장 완료", "설정이 저장되었습니다.")
        self.accept()

# app/ui/settings_dialog.py
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QTabWidget, QWidget,
    QLabel, QLineEdit, QPushButton, QListWidget, QListWidgetItem,
    QMessageBox, QCheckBox, QGroupBox, QScrollArea, QSizePolicy
)
from PyQt6.QtCore import Qt


# ── 확장자 카테고리 정의 ──────────────────────────────────
EXT_CATEGORIES = [
    ("📝 한글 문서",        [".hwp", ".hwpx", ".hml", ".hwt"]),
    ("📄 MS Word",          [".doc", ".docx", ".docm", ".dot",
                              ".dotx", ".dotm", ".rtf", ".odt", ".wps"]),
    ("📊 MS Excel",         [".xls", ".xlsx", ".xlsm", ".xlsb",
                              ".xlt", ".xltx", ".xltm",
                              ".csv", ".tsv", ".ods"]),
    ("📊 MS PowerPoint",    [".ppt", ".pptx", ".pptm", ".pot",
                              ".potx", ".potm", ".pps", ".ppsx", ".odp"]),
    ("📕 PDF · 전자문서",   [".pdf", ".xps", ".oxps", ".epub", ".djvu"]),
    ("📃 텍스트 · 마크업",  [".txt", ".md", ".markdown", ".rst",
                              ".log", ".xml", ".html", ".htm", ".tex"]),
    ("⚙️ 설정 파일",        [".ini", ".cfg", ".conf",
                              ".yaml", ".yml", ".toml", ".json"]),
    ("🗜️ 압축",             [".zip", ".7z", ".rar",
                              ".tar", ".gz", ".bz2"]),
    ("💻 코드",             [".py", ".js", ".ts", ".java",
                              ".c", ".cpp", ".cs", ".go",
                              ".rb", ".php", ".sql",
                              ".sh", ".bat", ".ps1", ".swift", ".kt"]),
    ("📐 CAD",              [".dwg", ".dxf"]),
    ("🖼️ 이미지 문서",      [".tif", ".tiff"]),
    ("📚 기타 오피스",      [".vsd", ".vsdx", ".mpp",
                              ".pub", ".one", ".wpd", ".wri"]),
    ("📖 전자책",           [".mobi", ".azw", ".azw3"]),
]


class SettingsDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("설정")
        self.setMinimumSize(640, 560)
        self._build_ui()

    # ── 전체 UI ───────────────────────────────────────────
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setSpacing(8)
        root.setContentsMargins(10, 10, 10, 10)

        tabs = QTabWidget()
        tabs.addTab(self._build_nas_tab(),  "🖥 NAS 관리")
        tabs.addTab(self._build_ext_tab(),  "📂 확장자 관리")
        root.addWidget(tabs)

        # 하단 버튼
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_save  = QPushButton("💾 저장")
        btn_close = QPushButton("닫기")
        btn_save.setFixedWidth(90)
        btn_close.setFixedWidth(90)
        btn_save.clicked.connect(self._save)
        btn_close.clicked.connect(self.reject)
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_close)
        root.addLayout(btn_row)

    # ════════════════════════════════════════════════════
    # NAS 관리 탭
    # ════════════════════════════════════════════════════
    def _build_nas_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)

        lay.addWidget(QLabel("🖥 NAS / 공유 폴더 목록"))

        self.nas_list_widget = QListWidget()
        self.nas_list_widget.setMinimumHeight(160)
        self.nas_list_widget.currentRowChanged.connect(
            self._on_nas_selected
        )
        lay.addWidget(self.nas_list_widget)

        # 입력 폼
        form = QGroupBox("NAS 정보 입력")
        form_lay = QVBoxLayout(form)

        def _row(label, placeholder):
            h = QHBoxLayout()
            lbl = QLabel(label)
            lbl.setFixedWidth(70)
            edit = QLineEdit()
            edit.setPlaceholderText(placeholder)
            h.addWidget(lbl)
            h.addWidget(edit)
            return h, edit

        r1, self.inp_name = _row(
            "이름:", "표시 이름 (예: 회사NAS)")
        r2, self.inp_path = _row(
            "경로:", "예: \\\\192.168.0.10\\share  또는  file://Desktop-xxx/share")
        r3, self.inp_user = _row(
            "계정:", "사용자명 (없으면 비워두세요)")
        r4, self.inp_pass = _row(
            "비밀번호:", "비밀번호 (없으면 비워두세요)")
        self.inp_pass.setEchoMode(QLineEdit.EchoMode.Password)

        form_lay.addLayout(r1)
        form_lay.addLayout(r2)
        form_lay.addLayout(r3)
        form_lay.addLayout(r4)
        lay.addWidget(form)

        # 버튼 행
        btn_row = QHBoxLayout()
        btn_add  = QPushButton("추가")
        btn_del  = QPushButton("선택 삭제")
        btn_test = QPushButton("🔌 연결 테스트")
        btn_del.setStyleSheet("color: red;")
        btn_add.clicked.connect(self._add_nas)
        btn_del.clicked.connect(self._del_nas)
        btn_test.clicked.connect(self._test_connection)
        btn_row.addWidget(btn_add)
        btn_row.addWidget(btn_del)
        btn_row.addStretch()
        btn_row.addWidget(btn_test)
        lay.addLayout(btn_row)

        self._reload_nas_list()
        return w

    def _reload_nas_list(self):
        self.nas_list_widget.clear()
        for nas in self.config.nas_connections:
            name = nas.get("name", "")
            path = nas.get("path", "")
            self.nas_list_widget.addItem(f"{name}  →  {path}")

    def _on_nas_selected(self, row: int):
        nas_list = self.config.nas_connections
        if row < 0 or row >= len(nas_list):
            return
        nas = nas_list[row]
        self.inp_name.setText(nas.get("name", ""))
        self.inp_path.setText(nas.get("path", ""))
        self.inp_user.setText(nas.get("username", ""))
        self.inp_pass.setText(nas.get("password", ""))

    def _add_nas(self):
        name = self.inp_name.text().strip()
        path = self.inp_path.text().strip()
        if not name or not path:
            QMessageBox.warning(self, "입력 오류", "이름과 경로는 필수입니다.")
            return
        self.config.add_nas({
            "name":     name,
            "path":     path,
            "username": self.inp_user.text().strip(),
            "password": self.inp_pass.text().strip(),
        })
        self._reload_nas_list()
        self.inp_name.clear()
        self.inp_path.clear()
        self.inp_user.clear()
        self.inp_pass.clear()

    def _del_nas(self):
        row = self.nas_list_widget.currentRow()
        if row < 0:
            QMessageBox.warning(self, "선택 없음", "삭제할 NAS를 선택해주세요.")
            return
        reply = QMessageBox.question(
            self, "삭제 확인",
            f"'{self.nas_list_widget.currentItem().text()}'\n을 삭제할까요?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.config.remove_nas(row)
            self._reload_nas_list()

    def _test_connection(self):
        path = self.inp_path.text().strip()
        if not path:
            QMessageBox.warning(self, "경로 없음", "경로를 먼저 입력해주세요.")
            return

        nas_entry = {
            "name":     self.inp_name.text().strip() or "테스트",
            "path":     path,
            "username": self.inp_user.text().strip(),
            "password": self.inp_pass.text().strip(),
        }

        btn = self.sender()
        btn.setEnabled(False)
        btn.setText("연결 중...")
        from PyQt6.QtWidgets import QApplication
        QApplication.processEvents()

        try:
            from app.core.nas_connector import test_connection
            success, msg = test_connection(nas_entry)
            if success:
                QMessageBox.information(self, "연결 성공 ✅", msg)
            else:
                QMessageBox.critical(self, "연결 실패 ❌", msg)
        except Exception as e:
            QMessageBox.critical(self, "오류", str(e))
        finally:
            btn.setEnabled(True)
            btn.setText("🔌 연결 테스트")

    # ════════════════════════════════════════════════════
    # 확장자 관리 탭
    # ════════════════════════════════════════════════════
    def _build_ext_tab(self) -> QWidget:
        w   = QWidget()
        lay = QVBoxLayout(w)
        lay.setSpacing(6)

        # 전체 선택/해제
        top_row = QHBoxLayout()
        btn_all  = QPushButton("전체 선택")
        btn_none = QPushButton("전체 해제")
        btn_all.setFixedWidth(90)
        btn_none.setFixedWidth(90)
        btn_all.clicked.connect(lambda: self._set_all_checks(True))
        btn_none.clicked.connect(lambda: self._set_all_checks(False))
        top_row.addWidget(btn_all)
        top_row.addWidget(btn_none)
        top_row.addStretch()
        lay.addLayout(top_row)

        # 스크롤 영역
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        inner  = QWidget()
        inner_lay = QVBoxLayout(inner)
        inner_lay.setSpacing(4)

        current_exts = set(self.config.index_extensions)
        self._ext_checkboxes: dict[str, QCheckBox] = {}
        self._cat_checkboxes: dict[str, tuple[QCheckBox, list]] = {}

        for cat_name, exts in EXT_CATEGORIES:
            group   = QGroupBox(cat_name)
            g_lay   = QVBoxLayout(group)
            g_lay.setSpacing(2)

            # 카테고리 헤더 체크박스
            cat_cb = QCheckBox(f"전체 ({len(exts)}개)")
            cat_cb.setStyleSheet("font-weight: bold;")
            g_lay.addWidget(cat_cb)

            # 개별 확장자 체크박스 (가로 배치)
            row_w   = QWidget()
            row_lay = QHBoxLayout(row_w)
            row_lay.setContentsMargins(16, 0, 0, 0)
            row_lay.setSpacing(6)

            cb_list: list[QCheckBox] = []
            for ext in exts:
                cb = QCheckBox(ext)
                cb.setChecked(ext in current_exts)
                cb.stateChanged.connect(
                    lambda _, c=cat_name: self._update_cat_check(c)
                )
                row_lay.addWidget(cb)
                self._ext_checkboxes[ext] = cb
                cb_list.append(cb)

            row_lay.addStretch()
            g_lay.addWidget(row_w)
            inner_lay.addWidget(group)

            # 카테고리 체크박스 동작
            self._cat_checkboxes[cat_name] = (cat_cb, cb_list)
            cat_cb.stateChanged.connect(
                lambda state, cbs=cb_list, c=cat_name:
                    self._on_cat_check(state, cbs, c)
            )
            self._update_cat_check(cat_name)

        inner_lay.addStretch()
        scroll.setWidget(inner)
        lay.addWidget(scroll)

        # 사용자 정의 확장자
        lay.addWidget(QLabel("직접 추가 (쉼표 구분, 예: .log,.bak):"))
        custom_row = QHBoxLayout()
        self.inp_custom_ext = QLineEdit()
        self.inp_custom_ext.setPlaceholderText(".log, .bak, .dat")
        btn_add_ext = QPushButton("추가")
        btn_add_ext.setFixedWidth(60)
        btn_add_ext.clicked.connect(self._add_custom_ext)
        custom_row.addWidget(self.inp_custom_ext)
        custom_row.addWidget(btn_add_ext)
        lay.addLayout(custom_row)

        self.custom_ext_list = QListWidget()
        self.custom_ext_list.setMaximumHeight(80)
        lay.addWidget(self.custom_ext_list)

        btn_del_ext = QPushButton("선택 항목 삭제")
        btn_del_ext.clicked.connect(self._del_custom_ext)
        lay.addWidget(btn_del_ext)

        return w

    def _update_cat_check(self, cat_name: str):
        cat_cb, cb_list = self._cat_checkboxes[cat_name]
        checked = sum(1 for cb in cb_list if cb.isChecked())
        cat_cb.blockSignals(True)
        if checked == 0:
            cat_cb.setCheckState(Qt.CheckState.Unchecked)
        elif checked == len(cb_list):
            cat_cb.setCheckState(Qt.CheckState.Checked)
        else:
            cat_cb.setCheckState(Qt.CheckState.PartiallyChecked)
        cat_cb.blockSignals(False)

    def _on_cat_check(self, state: int, cb_list: list, cat_name: str):
        if state == Qt.CheckState.PartiallyChecked.value:
            return
        checked = state == Qt.CheckState.Checked.value
        for cb in cb_list:
            cb.blockSignals(True)
            cb.setChecked(checked)
            cb.blockSignals(False)

    def _set_all_checks(self, checked: bool):
        for cb in self._ext_checkboxes.values():
            cb.blockSignals(True)
            cb.setChecked(checked)
            cb.blockSignals(False)
        for cat_name in self._cat_checkboxes:
            self._update_cat_check(cat_name)

    def _add_custom_ext(self):
        raw = self.inp_custom_ext.text().strip()
        if not raw:
            return
        for ext in raw.split(","):
            ext = ext.strip().lower()
            if ext and not ext.startswith("."):
                ext = "." + ext
            if ext and ext not in self._ext_checkboxes:
                self.custom_ext_list.addItem(ext)
        self.inp_custom_ext.clear()

    def _del_custom_ext(self):
        row = self.custom_ext_list.currentRow()
        if row >= 0:
            self.custom_ext_list.takeItem(row)

    # ── 저장 ──────────────────────────────────────────────
    def _save(self):
        # 체크된 확장자 수집
        selected = [
            ext for ext, cb in self._ext_checkboxes.items()
            if cb.isChecked()
        ]
        # 사용자 정의 확장자 추가
        for i in range(self.custom_ext_list.count()):
            ext = self.custom_ext_list.item(i).text()
            if ext not in selected:
                selected.append(ext)

        self.config.index_extensions = sorted(selected)
        QMessageBox.information(
            self, "저장 완료",
            f"확장자 {len(selected)}개가 저장되었습니다."
        )
        self.accept()

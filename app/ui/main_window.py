# app/ui/main_window.py
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QComboBox,
    QProgressBar, QStatusBar, QMessageBox, QApplication,
    QSlider, QDoubleSpinBox
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal

from app.utils.config import ConfigManager
from app.core.searcher import Searcher
from app.ui.settings_dialog import SettingsDialog


# 필터 콤보박스용 (표시 레이블 → 실제 확장자 값)
EXT_FILTER_ITEMS = [
    ("전체",                          None),
    ("📝 한글문서  .hwp / .hwpx",      [".hwp", ".hwpx", ".hml", ".hwt"]),
    ("📄 Word  .doc / .docx",         [".doc", ".docx", ".docm", ".dot",
                                       ".dotx", ".dotm", ".rtf", ".odt"]),
    ("📊 Excel  .xls / .xlsx",        [".xls", ".xlsx", ".xlsm", ".xlsb",
                                       ".xlt", ".xltx", ".xltm", ".csv",
                                       ".tsv", ".ods"]),
    ("📊 PPT  .ppt / .pptx",          [".ppt", ".pptx", ".pptm", ".pot",
                                       ".potx", ".potm", ".pps", ".ppsx",
                                       ".odp"]),
    ("📕 PDF  .pdf",                   [".pdf", ".xps", ".oxps",
                                       ".epub", ".djvu"]),
    ("📃 텍스트  .txt / .md",          [".txt", ".md", ".markdown",
                                       ".rst", ".log"]),
    ("⚙️ 설정파일  .yaml / .json",     [".yaml", ".yml", ".toml", ".json",
                                       ".ini", ".cfg", ".conf"]),
    ("🗜️ 압축  .zip / .7z",           [".zip", ".7z", ".rar",
                                       ".tar", ".gz", ".bz2"]),
    ("💻 코드  .py / .js",             [".py", ".js", ".ts", ".java",
                                       ".c", ".cpp", ".cs", ".go",
                                       ".rb", ".php", ".sql",
                                       ".sh", ".bat", ".ps1"]),
    ("📐 CAD  .dwg / .dxf",           [".dwg", ".dxf"]),
    ("📚 전자책  .epub / .mobi",       [".mobi", ".azw", ".azw3"]),
]


# ── 인덱싱 워커 스레드 ────────────────────────────────────
class IndexWorker(QThread):
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)

    def __init__(self, nas_entry: dict, config):
        super().__init__()
        self.nas_entry = nas_entry
        self.config    = config
        self._stop     = False

    def stop(self):
        self._stop = True

    def run(self):
        try:
            from app.core.indexer import Indexer
            indexer = Indexer(self.config)
            indexer.index_nas(
                self.nas_entry,
                progress_callback=self._on_progress,
                stop_flag=lambda: self._stop
            )
            self.finished.emit(True, "인덱싱 완료!")
        except Exception as e:
            self.finished.emit(False, str(e))

    def _on_progress(self, percent: int, msg: str):
        self.progress.emit(percent, msg)


# ── 메인 윈도우 ───────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config       = ConfigManager()
        self.searcher     = Searcher(self.config)
        self.index_worker = None

        self.setWindowTitle(self.config.window_title)
        self.setMinimumSize(
            self.config.window_width,
            self.config.window_height
        )
        self._build_ui()
        self._refresh_nas_combo()

    # ── UI 구성 ───────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(8)
        root.setContentsMargins(12, 12, 12, 12)

        # ① 상단 툴바
        toolbar = QHBoxLayout()
        self.btn_settings = QPushButton("⚙ NAS 설정")
        self.btn_settings.clicked.connect(self._open_settings)
        self.btn_index = QPushButton("🔄 인덱싱 시작")
        self.btn_index.clicked.connect(self._start_index)
        self.btn_stop = QPushButton("⏹ 중단")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._stop_index)

        self.nas_combo = QComboBox()
        self.nas_combo.setMinimumWidth(160)
        self.nas_combo.setToolTip("인덱싱할 NAS 선택")

        toolbar.addWidget(QLabel("NAS:"))
        toolbar.addWidget(self.nas_combo)
        toolbar.addWidget(self.btn_index)
        toolbar.addWidget(self.btn_stop)
        toolbar.addStretch()
        toolbar.addWidget(self.btn_settings)
        root.addLayout(toolbar)

        # ② 진행률 바
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setTextVisible(True)
        root.addWidget(self.progress_bar)

        # ③ 검색창
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("예: 지원기관 보고서")
        self.search_input.setMinimumHeight(36)
        self.search_input.returnPressed.connect(self._do_search)

        self.btn_search = QPushButton("🔍 검색")
        self.btn_search.setMinimumHeight(36)
        self.btn_search.setFixedWidth(90)
        self.btn_search.clicked.connect(self._do_search)

        search_row.addWidget(self.search_input)
        search_row.addWidget(self.btn_search)
        root.addLayout(search_row)

        # ④ 필터 행
        filter_row = QHBoxLayout()
        filter_row.addWidget(QLabel("파일 종류:"))

        self.filter_ext = QComboBox()
        self.filter_ext.setMinimumWidth(220)
        for label, _ in EXT_FILTER_ITEMS:
            self.filter_ext.addItem(label)

        filter_row.addWidget(self.filter_ext)
        filter_row.addSpacing(12)

        filter_row.addWidget(QLabel("연도:"))
        self.filter_year = QComboBox()
        self.filter_year.addItems(
            ["전체"] + [str(y) for y in range(2030, 2018, -1)]
        )
        self.filter_year.setFixedWidth(80)
        filter_row.addWidget(self.filter_year)
        filter_row.addSpacing(12)

        filter_row.addWidget(QLabel("검색 NAS:"))
        self.search_nas_combo = QComboBox()
        self.search_nas_combo.setMinimumWidth(140)
        filter_row.addWidget(self.search_nas_combo)
        filter_row.addSpacing(12)

        # ★ 유사도 임계값 슬라이더
        filter_row.addWidget(QLabel("유사도:"))

        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(0, 100)
        self.threshold_slider.setFixedWidth(110)
        self.threshold_slider.setTickInterval(10)
        self.threshold_slider.setTickPosition(
            QSlider.TickPosition.TicksBelow
        )

        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.0, 1.0)
        self.threshold_spin.setSingleStep(0.01)
        self.threshold_spin.setDecimals(2)
        self.threshold_spin.setFixedWidth(60)

        init_val = getattr(self.config, "similarity_threshold", 0.10)
        self.threshold_slider.setValue(int(init_val * 100))
        self.threshold_spin.setValue(init_val)

        # 슬라이더 ↔ 스핀박스 양방향 동기화
        self.threshold_slider.valueChanged.connect(
            lambda v: self.threshold_spin.setValue(v / 100)
        )
        self.threshold_spin.valueChanged.connect(
            lambda v: self.threshold_slider.setValue(int(v * 100))
        )

        filter_row.addWidget(self.threshold_slider)
        filter_row.addWidget(self.threshold_spin)

        filter_row.addStretch()
        self.result_count_label = QLabel("결과: 0건")
        filter_row.addWidget(self.result_count_label)
        root.addLayout(filter_row)

        # ⑤ 결과 테이블
        self.table = QTableWidget()
        self.table.setColumnCount(6)
        self.table.setHorizontalHeaderLabels(
            ["파일명", "경로", "NAS", "확장자", "수정일", "유사도"]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.table.doubleClicked.connect(self._copy_path)
        self.table.setAlternatingRowColors(True)
        root.addWidget(self.table)

        # ⑥ 하단 안내
        bottom = QHBoxLayout()
        bottom.addWidget(
            QLabel("💡 행을 더블클릭하면 경로가 클립보드에 복사됩니다.")
        )
        bottom.addStretch()
        self.btn_copy = QPushButton("📋 경로 복사")
        self.btn_copy.clicked.connect(self._copy_path)
        bottom.addWidget(self.btn_copy)
        root.addLayout(bottom)

        # 상태바
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("준비")

    # ── NAS 콤보 갱신 ─────────────────────────────────────
    def _refresh_nas_combo(self):
        nas_list = self.config.nas_connections
        names    = [n.get("name", "") for n in nas_list]

        self.nas_combo.clear()
        self.nas_combo.addItems(names)

        self.search_nas_combo.clear()
        self.search_nas_combo.addItem("전체")
        self.search_nas_combo.addItems(names)

    # ── NAS 설정 열기 ─────────────────────────────────────
    def _open_settings(self):
        dlg = SettingsDialog(self.config, self)
        dlg.exec()
        self._refresh_nas_combo()

    # ── 인덱싱 시작 ───────────────────────────────────────
    def _start_index(self):
        nas_list = self.config.nas_connections
        if not nas_list:
            QMessageBox.warning(
                self, "NAS 없음",
                "먼저 NAS 설정에서 NAS를 추가해주세요."
            )
            return

        idx = self.nas_combo.currentIndex()
        if idx < 0 or idx >= len(nas_list):
            QMessageBox.warning(self, "선택 오류", "NAS를 선택해주세요.")
            return

        nas_entry = nas_list[idx]
        self.index_worker = IndexWorker(nas_entry, self.config)
        self.index_worker.progress.connect(self._on_progress)
        self.index_worker.finished.connect(self._on_index_done)

        self.btn_index.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_bar.showMessage(
            f"인덱싱 중: {nas_entry.get('name', '')}"
        )
        self.index_worker.start()

    # ── 인덱싱 중단 ───────────────────────────────────────
    def _stop_index(self):
        if self.index_worker:
            self.index_worker.stop()
        self.btn_stop.setEnabled(False)
        self.status_bar.showMessage("중단 요청됨...")

    # ── 인덱싱 진행률 ─────────────────────────────────────
    def _on_progress(self, percent: int, msg: str):
        self.progress_bar.setValue(percent)
        self.status_bar.showMessage(msg)

    # ── 인덱싱 완료 ───────────────────────────────────────
    def _on_index_done(self, success: bool, msg: str):
        self.btn_index.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.progress_bar.setVisible(False)
        if success:
            self.status_bar.showMessage(msg)
            QMessageBox.information(self, "완료", msg)
        else:
            self.status_bar.showMessage(f"오류: {msg}")
            QMessageBox.critical(self, "인덱싱 오류", msg)

    # ── 검색 실행 ─────────────────────────────────────────
    def _do_search(self):
        query = self.search_input.text().strip()
        if not query:
            return

        ext_idx   = self.filter_ext.currentIndex()
        ext_value = EXT_FILTER_ITEMS[ext_idx][1]

        year     = self.filter_year.currentText()
        nas_name = self.search_nas_combo.currentText()

        year_filter = None if year     == "전체" else year
        nas_filter  = None if nas_name == "전체" else nas_name

        # ★ 슬라이더에서 유사도 임계값 읽기
        threshold = round(self.threshold_spin.value(), 2)

        self.status_bar.showMessage("검색 중...")
        QApplication.processEvents()

        try:
            results = self.searcher.search(
                query,
                nas_name=nas_filter,
                ext_filter=ext_value,
                year_filter=year_filter,
                threshold=threshold,
            )
            self._show_results(results)
            self.status_bar.showMessage(f"검색 완료 — {len(results)}건")
        except Exception as e:
            QMessageBox.critical(self, "검색 오류", str(e))
            self.status_bar.showMessage("검색 오류")

    # ── 결과 표시 ─────────────────────────────────────────
    def _show_results(self, results: list):
        self.table.setRowCount(0)
        self.result_count_label.setText(f"결과: {len(results)}건")

        for row_idx, item in enumerate(results):
            self.table.insertRow(row_idx)
            self.table.setItem(
                row_idx, 0,
                QTableWidgetItem(item.get("file_name", ""))
            )
            self.table.setItem(
                row_idx, 1,
                QTableWidgetItem(item.get("file_path", ""))
            )
            self.table.setItem(
                row_idx, 2,
                QTableWidgetItem(item.get("nas_name", ""))
            )
            self.table.setItem(
                row_idx, 3,
                QTableWidgetItem(item.get("extension", ""))
            )
            self.table.setItem(
                row_idx, 4,
                QTableWidgetItem(item.get("modified_date", ""))
            )
            score_item = QTableWidgetItem(
                f"{item.get('score', 0):.2f}"
            )
            score_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.table.setItem(row_idx, 5, score_item)

    # ── 경로 복사 ─────────────────────────────────────────
    def _copy_path(self):
        row = self.table.currentRow()
        if row < 0:
            return
        path_item = self.table.item(row, 1)
        if path_item:
            QApplication.clipboard().setText(path_item.text())
            self.status_bar.showMessage(f"복사됨: {path_item.text()}")

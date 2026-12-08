"""
app/ui/widgets.py
공통 위젯 - 검색 결과 카드, 점수 배지 등
"""

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout,
    QLabel, QPushButton, QFrame
)
from PyQt6.QtCore  import Qt, pyqtSignal
from PyQt6.QtGui   import QFont, QColor, QPalette, QCursor


class ResultCard(QFrame):
    """검색 결과 1건 카드 위젯"""

    path_copy_requested = pyqtSignal(str)   # 경로 복사 시그널

    EXT_COLORS = {
        ".hwp" : ("#e0f2fe", "#0369a1"),
        ".pdf" : ("#fee2e2", "#991b1b"),
        ".xlsx": ("#dcfce7", "#166534"),
        ".xls" : ("#dcfce7", "#166534"),
        ".docx": ("#ede9fe", "#5b21b6"),
        ".doc" : ("#ede9fe", "#5b21b6"),
        ".pptx": ("#fff7ed", "#9a3412"),
        ".ppt" : ("#fff7ed", "#9a3412"),
    }

    def __init__(self, result: dict, parent=None):
        super().__init__(parent)
        self.result = result
        self._build_ui()

    def _build_ui(self):
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet("""
            ResultCard {
                background: white;
                border: 1px solid #e5e7eb;
                border-radius: 8px;
                margin: 2px 0;
            }
            ResultCard:hover {
                border-color: #1a56db;
                background: #f8faff;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        # ── 상단: 파일명 + 점수 ──────────────────────────────
        top = QHBoxLayout()

        # 확장자 배지
        ext   = self.result.get("extension", "")
        bg, fg = self.EXT_COLORS.get(ext, ("#f3f4f6", "#374151"))
        ext_badge = QLabel(ext or "?")
        ext_badge.setStyleSheet(
            f"background:{bg}; color:{fg}; border-radius:4px;"
            f"padding:1px 6px; font-size:11px; font-weight:bold;"
        )
        ext_badge.setFixedHeight(20)

        # 파일명
        fname = QLabel(self.result.get("filename", ""))
        fname.setFont(QFont("맑은 고딕", 10, QFont.Weight.Bold))
        fname.setStyleSheet("color:#111827;")

        # 점수 배지
        pct = self.result.get("score_pct", 0)
        score_color = (
            "#065f46" if pct >= 80 else
            "#92400e" if pct >= 60 else "#374151"
        )
        score_bg = (
            "#d1fae5" if pct >= 80 else
            "#fef3c7" if pct >= 60 else "#f3f4f6"
        )
        score_lbl = QLabel(f"{pct}%")
        score_lbl.setStyleSheet(
            f"background:{score_bg}; color:{score_color};"
            f"border-radius:10px; padding:2px 10px;"
            f"font-size:11px; font-weight:bold;"
        )
        score_lbl.setFixedHeight(22)

        top.addWidget(ext_badge)
        top.addSpacing(6)
        top.addWidget(fname, stretch=1)
        top.addWidget(score_lbl)
        layout.addLayout(top)

        # ── 경로 ────────────────────────────────────────────
        path_lbl = QLabel(self.result.get("filepath", ""))
        path_lbl.setStyleSheet(
            "color:#6b7280; font-size:11px;"
        )
        path_lbl.setWordWrap(True)
        layout.addWidget(path_lbl)

        # ── 하단: 메타 + 복사 버튼 ──────────────────────────
        bottom = QHBoxLayout()

        mod  = self.result.get("modified_at", "")[:10]
        year = self.result.get("file_year", "")
        size = self.result.get("size_str", "")

        meta_parts = [f"수정: {mod}"]
        if year:
            meta_parts.append(f"연도: {year}")
        if size:
            meta_parts.append(size)

        meta_lbl = QLabel("  |  ".join(meta_parts))
        meta_lbl.setStyleSheet("color:#9ca3af; font-size:10px;")

        copy_btn = QPushButton("📋 경로 복사")
        copy_btn.setStyleSheet("""
            QPushButton {
                background: #f9fafb; border: 1px solid #d1d5db;
                border-radius: 4px; padding: 3px 10px;
                font-size: 11px; color: #374151;
            }
            QPushButton:hover { background: #e5e7eb; }
        """)
        copy_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        copy_btn.clicked.connect(
            lambda: self.path_copy_requested.emit(
                self.result.get("filepath", "")
            )
        )

        bottom.addWidget(meta_lbl, stretch=1)
        bottom.addWidget(copy_btn)
        layout.addLayout(bottom)
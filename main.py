import sys
import traceback
from pathlib import Path


def write_error_log(exc_type, exc_value, exc_tb):
    """오류를 exe 옆 error_log.txt 에 저장"""
    try:
        if getattr(sys, 'frozen', False):
            base = Path(sys.executable).parent
        else:
            base = Path(__file__).parent
        log_path = base / "error_log.txt"
        with open(log_path, "w", encoding="utf-8") as f:
            f.write("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    except Exception:
        pass


def excepthook(exc_type, exc_value, exc_tb):
    write_error_log(exc_type, exc_value, exc_tb)
    # GUI 오류 다이얼로그 표시 시도
    try:
        from PyQt6.QtWidgets import QApplication, QMessageBox
        app = QApplication.instance() or QApplication(sys.argv)
        msg = QMessageBox()
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle("오류 발생")
        msg.setText("프로그램 실행 중 오류가 발생했습니다.\n"
                    "exe 폴더의 error_log.txt 를 확인해주세요.")
        msg.setDetailedText("".join(
            traceback.format_exception(exc_type, exc_value, exc_tb)))
        msg.exec()
    except Exception:
        pass


sys.excepthook = excepthook

try:
    from PyQt6.QtWidgets import QApplication
    from app.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("NAS 검색")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

except Exception:
    excepthook(*sys.exc_info())

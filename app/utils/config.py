# app/utils/config.py
import json
from pathlib import Path

DEFAULT_EXTENSIONS = [
    ".hwp", ".hwpx", ".hml", ".hwt",
    ".doc", ".docx", ".docm", ".dot", ".dotx", ".dotm",
    ".rtf", ".odt", ".wps",
    ".xls", ".xlsx", ".xlsm", ".xlsb", ".xlt", ".xltx", ".xltm",
    ".csv", ".tsv", ".ods",
    ".ppt", ".pptx", ".pptm", ".pot", ".potx", ".potm",
    ".pps", ".ppsx", ".odp",
    ".pdf", ".xps", ".oxps", ".epub", ".djvu",
    ".txt", ".md", ".markdown", ".rst", ".log",
    ".xml", ".html", ".htm", ".tex",
    ".ini", ".cfg", ".conf", ".yaml", ".yml", ".toml", ".json",
    ".zip", ".7z", ".rar", ".tar", ".gz", ".bz2",
    ".py", ".js", ".ts", ".java", ".c", ".cpp", ".cs",
    ".go", ".rb", ".php", ".sql", ".sh", ".bat", ".ps1", ".swift", ".kt",
    ".tif", ".tiff",
    ".dwg", ".dxf",
    ".vsd", ".vsdx", ".mpp", ".pub", ".one", ".wpd", ".wri",
    ".mobi", ".azw", ".azw3"
]

CONFIG_PATH = Path(__file__).parent.parent.parent / "config.json"


class Config:
    def __init__(self):
        self._data = {}
        self.load()

    def load(self):
        if CONFIG_PATH.exists():
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        else:
            self._data = {
                "_comment": "NAS 검색 프로그램 설정 파일 - v2.1.0",
                "version": "2.1.0",
                "nas": {
                    "connections": [],
                    "exclude_folders": [
                        "$RECYCLE.BIN", "System Volume Information",
                        ".git", "__pycache__"
                    ],
                    "include_extensions": DEFAULT_EXTENSIONS.copy()
                },
                "model": {
                    "name": "jhgan/ko-sroberta-multitask",
                    "local_path": "./models/ko-sroberta-multitask",
                    "batch_size": 64
                },
                "search": {
                    "top_k": 30,
                    "similarity_threshold": 0.4,
                    "keyword_bonus": 0.15,
                    "year_bonus": 0.10
                },
                "app": {
                    "window_title": "NAS 파일 검색",
                    "window_width": 1100,
                    "window_height": 720,
                    "theme": "light"
                }
            }
            self.save()

    def save(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    # ── NAS 연결 ─────────────────────────────────────────────────
    @property
    def nas_connections(self) -> list:
        return self._data.get("nas", {}).get("connections", [])

    # settings_dialog.py 의 nas_list 호환용
    @property
    def nas_list(self) -> list:
        return self.nas_connections

    def add_nas(self, nas: dict):
        self._data.setdefault("nas", {}).setdefault("connections", []).append(nas)
        self.save()

    def remove_nas(self, index: int):
        lst = self._data.get("nas", {}).get("connections", [])
        if 0 <= index < len(lst):
            lst.pop(index)
            self.save()

    def update_nas(self, index: int, nas: dict):
        lst = self._data.get("nas", {}).get("connections", [])
        if 0 <= index < len(lst):
            lst[index] = nas
            self.save()

    # ── 확장자 ───────────────────────────────────────────────────
    @property
    def index_extensions(self) -> list:
        return self._data.get("nas", {}).get(
            "include_extensions", DEFAULT_EXTENSIONS.copy()
        )

    @index_extensions.setter
    def index_extensions(self, value: list):
        self._data.setdefault("nas", {})["include_extensions"] = sorted(value)
        self.save()

    def reset_extensions(self):
        self._data.setdefault("nas", {})["include_extensions"] = \
            DEFAULT_EXTENSIONS.copy()
        self.save()

    # ── 제외 폴더 ────────────────────────────────────────────────
    @property
    def exclude_folders(self) -> list:
        return self._data.get("nas", {}).get("exclude_folders", [])

    # ── 모델 ─────────────────────────────────────────────────────
    @property
    def model_name(self) -> str:
        return self._data.get("model", {}).get(
            "name", "jhgan/ko-sroberta-multitask"
        )

    @property
    def model_path(self) -> str:
        return self._data.get("model", {}).get(
            "local_path", "./models/ko-sroberta-multitask"
        )

    @property
    def batch_size(self) -> int:
        return self._data.get("model", {}).get("batch_size", 64)

    # ── 검색 ─────────────────────────────────────────────────────
    @property
    def top_k(self) -> int:
        return self._data.get("search", {}).get("top_k", 30)

    @property
    def similarity_threshold(self) -> float:
        return self._data.get("search", {}).get("similarity_threshold", 0.4)

    @property
    def keyword_bonus(self) -> float:
        return self._data.get("search", {}).get("keyword_bonus", 0.15)

    @property
    def year_bonus(self) -> float:
        return self._data.get("search", {}).get("year_bonus", 0.10)

    # ── 앱 ───────────────────────────────────────────────────────
    @property
    def window_title(self) -> str:
        return self._data.get("app", {}).get("window_title", "NAS 파일 검색")

    @property
    def window_width(self) -> int:
        return self._data.get("app", {}).get("window_width", 1100)

    @property
    def window_height(self) -> int:
        return self._data.get("app", {}).get("window_height", 720)

    @property
    def theme(self) -> str:
        return self._data.get("app", {}).get("theme", "light")

    # ── 범용 접근 ────────────────────────────────────────────────
    def get(self, key, default=None):
        return self._data.get(key, default)

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value


# ConfigManager = Config 별칭
# main_window.py 등에서 어느 이름으로 import해도 동작
ConfigManager = Config

import json
import os
from pathlib import Path


class ConfigManager:
    def __init__(self, config_path: str = None):
        if config_path is None:
            # .exe 실행 시 exe 위치 기준, 개발 시 프로젝트 루트 기준
            base_dir = Path(getattr(__import__('sys'), 'executable'
                if getattr(__import__('sys'), 'frozen', False) else '__file__')).parent
            config_path = base_dir / "config.json"

        self.config_path = Path(config_path)
        self.config = self._load()

    # ── 파일 로드 ─────────────────────────────────────────
    def _load(self) -> dict:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        # 파일 없거나 파싱 실패 시 기본값 반환
        return self._default_config()

    def _default_config(self) -> dict:
        return {
            "nas_list": [],
            "db_path": "db/index.db",
            "model_path": "models/ko-sroberta-multitask",
            "search": {
                "max_results": 50,
                "similarity_threshold": 0.3
            },
            "indexing": {
                "exclude_extensions": [".tmp", ".log", ".ds_store"],
                "max_file_size_mb": 0
            }
        }

    # ── 파일 저장 ─────────────────────────────────────────
    def save(self):
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except IOError as e:
            raise IOError(f"설정 저장 실패: {e}")

    # ── NAS 목록 ──────────────────────────────────────────
    def get_nas_list(self) -> list:
        return self.config.get("nas_list", [])

    def add_nas(self, nas_entry: dict):
        """NAS 항목 추가 후 저장"""
        nas_list = self.get_nas_list()
        nas_list.append(nas_entry)
        self.config["nas_list"] = nas_list
        self.save()

    def remove_nas(self, name: str):
        """이름 기준으로 NAS 항목 삭제 후 저장"""
        nas_list = [n for n in self.get_nas_list() if n.get("name") != name]
        self.config["nas_list"] = nas_list
        self.save()

    def get_nas_by_name(self, name: str) -> dict | None:
        """이름으로 NAS 항목 조회"""
        for nas in self.get_nas_list():
            if nas.get("name") == name:
                return nas
        return None

    def update_nas(self, name: str, updated_entry: dict):
        """기존 NAS 항목 수정 후 저장"""
        nas_list = self.get_nas_list()
        for i, nas in enumerate(nas_list):
            if nas.get("name") == name:
                nas_list[i] = updated_entry
                break
        self.config["nas_list"] = nas_list
        self.save()

    # ── 검색 설정 ─────────────────────────────────────────
    def get_search_config(self) -> dict:
        return self.config.get("search", {
            "max_results": 50,
            "similarity_threshold": 0.3
        })

    def set_search_config(self, max_results: int = None, threshold: float = None):
        search = self.get_search_config()
        if max_results is not None:
            search["max_results"] = max_results
        if threshold is not None:
            search["similarity_threshold"] = threshold
        self.config["search"] = search
        self.save()

    # ── 경로 설정 ─────────────────────────────────────────
    def get_db_path(self) -> str:
        return self.config.get("db_path", "db/index.db")

    def get_model_path(self) -> str:
        return self.config.get("model_path", "models/ko-sroberta-multitask")

    def set_db_path(self, path: str):
        self.config["db_path"] = path
        self.save()

    def set_model_path(self, path: str):
        self.config["model_path"] = path
        self.save()

    # ── 인덱싱 설정 ───────────────────────────────────────
    def get_indexing_config(self) -> dict:
        return self.config.get("indexing", {
            "exclude_extensions": [".tmp", ".log", ".ds_store"],
            "max_file_size_mb": 0
        })

    # ── 일반 키 접근 ──────────────────────────────────────
    def get(self, key: str, default=None):
        return self.config.get(key, default)

    def set(self, key: str, value):
        self.config[key] = value
        self.save()

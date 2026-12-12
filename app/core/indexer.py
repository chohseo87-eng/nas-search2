# app/core/indexer.py
import os
import sqlite3
import hashlib
from pathlib import Path
from datetime import datetime


def _should_index(filepath: str, extensions: list) -> bool:
    ext = Path(filepath).suffix.lower()
    return ext in extensions


def _get_file_hash(filepath: str) -> str:
    return hashlib.md5(filepath.encode("utf-8")).hexdigest()


def _init_db(db_path: str):
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS file_index (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            nas_name   TEXT,
            filepath   TEXT UNIQUE,
            filename   TEXT,
            extension  TEXT,
            file_hash  TEXT,
            embedding  BLOB,
            indexed_at TEXT
        )
    """)
    conn.commit()
    conn.close()


class Indexer:
    """
    NAS 파일 인덱서.
    파일명·경로만 임베딩하며 본문은 읽지 않음.
    """

    def __init__(self, config):
        self.config = config
        self._embedder = None

    def _get_embedder(self):
        if self._embedder is None:
            from sentence_transformers import SentenceTransformer
            model_path = self.config.model_path
            if Path(model_path).exists():
                self._embedder = SentenceTransformer(model_path)
            else:
                self._embedder = SentenceTransformer(self.config.model_name)
        return self._embedder

    def index_nas(
        self,
        nas_entry: dict,
        progress_callback=None,
        stop_flag=None
    ) -> int:
        """
        nas_entry: { "name": ..., "path": ..., "username": ..., "password": ... }
        progress_callback(percent: int, msg: str)
        stop_flag: callable → bool
        """
        from app.core.nas_connector import connect_nas

        nas_name  = nas_entry.get("name", "unknown")
        root_path = connect_nas(nas_entry)

        extensions     = self.config.index_extensions
        exclude_folders = self.config.exclude_folders
        db_path        = self.config.model_path.replace(
            "models/ko-sroberta-multitask", "db/index.db"
        )
        # db_path를 config에서 직접 읽을 수 없을 경우 기본값
        db_path = str(Path(__file__).parent.parent.parent / "db" / "index.db")

        _init_db(db_path)
        embedder = self._get_embedder()

        # 파일 목록 수집
        files_to_index = []
        for dirpath, dirnames, filenames in os.walk(root_path):
            dirnames[:] = [
                d for d in dirnames if d not in exclude_folders
            ]
            for fname in filenames:
                full_path = os.path.join(dirpath, fname)
                if _should_index(full_path, extensions):
                    files_to_index.append(full_path)

        total = len(files_to_index)
        if total == 0:
            if progress_callback:
                progress_callback(100, "인덱싱할 파일이 없습니다.")
            return 0

        conn = sqlite3.connect(db_path)
        cur  = conn.cursor()

        for i, full_path in enumerate(files_to_index):
            if stop_flag and stop_flag():
                break

            fname = Path(full_path).name
            ext   = Path(full_path).suffix.lower()
            file_hash = _get_file_hash(full_path)

            cur.execute(
                "SELECT id FROM file_index WHERE filepath = ?", (full_path,)
            )
            if cur.fetchone():
                percent = int((i + 1) / total * 100)
                if progress_callback:
                    progress_callback(percent, f"건너뜀: {fname}")
                continue

            text_to_embed = f"{fname} {full_path}"
            try:
                embedding      = embedder.encode(text_to_embed)
                embedding_blob = embedding.tobytes()
            except Exception:
                embedding_blob = None

            cur.execute("""
                INSERT OR REPLACE INTO file_index
                (nas_name, filepath, filename, extension,
                 file_hash, embedding, indexed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                nas_name, full_path, fname, ext,
                file_hash, embedding_blob,
                datetime.now().isoformat()
            ))

            percent = int((i + 1) / total * 100)
            if progress_callback:
                progress_callback(percent, f"인덱싱 중: {fname}")

        conn.commit()
        conn.close()
        return total

    def clear_index(self, nas_name: str):
        db_path = str(Path(__file__).parent.parent.parent / "db" / "index.db")
        conn = sqlite3.connect(db_path)
        cur  = conn.cursor()
        cur.execute("DELETE FROM file_index WHERE nas_name = ?", (nas_name,))
        conn.commit()
        conn.close()

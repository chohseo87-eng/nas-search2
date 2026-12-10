# app/indexer.py
import os
import sqlite3
import hashlib
from pathlib import Path
from datetime import datetime


def should_index(filepath: str, extensions: list) -> bool:
    """등록된 확장자만 인덱싱 대상으로 허용"""
    ext = Path(filepath).suffix.lower()
    return ext in extensions


def should_exclude(dirpath: str, exclude_folders: list) -> bool:
    """제외 폴더 목록에 해당하면 True"""
    folder_name = Path(dirpath).name
    return folder_name in exclude_folders


def get_file_hash(filepath: str) -> str:
    """파일 경로 기반 해시 (본문 읽지 않음)"""
    return hashlib.md5(filepath.encode("utf-8")).hexdigest()


def init_db(db_path: str):
    """DB 초기화 — 테이블 없으면 생성"""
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


def index_files(
    nas_name: str,
    root_path: str,
    extensions: list,
    exclude_folders: list,
    db_path: str,
    embedder,
    progress_callback=None
) -> int:
    """
    root_path 하위 파일을 재귀 탐색하여 인덱싱.
    파일명·경로만 임베딩 (본문 읽지 않음).
    제외 폴더 및 이미 인덱싱된 파일은 건너뜀.
    """
    init_db(db_path)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    files_to_index = []
    for dirpath, dirnames, filenames in os.walk(root_path):
        # 제외 폴더 건너뜀 (in-place 수정으로 하위 탐색도 차단)
        dirnames[:] = [
            d for d in dirnames
            if d not in exclude_folders
        ]
        for fname in filenames:
            full_path = os.path.join(dirpath, fname)
            if should_index(full_path, extensions):
                files_to_index.append(full_path)

    total = len(files_to_index)

    for i, full_path in enumerate(files_to_index):
        fname = Path(full_path).name
        ext = Path(full_path).suffix.lower()
        file_hash = get_file_hash(full_path)

        # 이미 인덱싱된 파일 건너뜀
        cur.execute(
            "SELECT id FROM file_index WHERE filepath = ?", (full_path,)
        )
        if cur.fetchone():
            if progress_callback:
                progress_callback(i + 1, total, fname, skipped=True)
            continue

        # 파일명 + 경로 임베딩
        text_to_embed = f"{fname} {full_path}"
        try:
            embedding = embedder.encode(text_to_embed)
            embedding_blob = embedding.tobytes()
        except Exception:
            embedding_blob = None

        cur.execute("""
            INSERT OR REPLACE INTO file_index
            (nas_name, filepath, filename, extension, file_hash, embedding, indexed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            nas_name, full_path, fname, ext,
            file_hash, embedding_blob,
            datetime.now().isoformat()
        ))

        if progress_callback:
            progress_callback(i + 1, total, fname, skipped=False)

    conn.commit()
    conn.close()
    return total


def clear_index(nas_name: str, db_path: str):
    """특정 NAS의 인덱스 전체 삭제"""
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM file_index WHERE nas_name = ?", (nas_name,)
    )
    conn.commit()
    conn.close()

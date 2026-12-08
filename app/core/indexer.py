"""
app/core/indexer.py
NAS 스캔 → 메타데이터 추출 → 임베딩 → SQLite 저장
"""

import os
import re
import json
import sqlite3
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Callable, Optional

from app.utils.config import load_config, DB_PATH, MODELS_DIR

YEAR_RE = re.compile(r'\b(20\d{2}|19\d{2})\b')


# ── DB 초기화 ───────────────────────────────────────────────
def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS files (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            filename      TEXT    NOT NULL,
            filename_stem TEXT    NOT NULL,
            filepath      TEXT    NOT NULL UNIQUE,
            extension     TEXT,
            path_parts    TEXT,
            full_text     TEXT,
            file_year     INTEGER,
            file_size     INTEGER,
            modified_at   TEXT,
            created_at    TEXT,
            embedding     BLOB,
            indexed_at    TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_ext      ON files(extension);
        CREATE INDEX IF NOT EXISTS idx_year     ON files(file_year);
        CREATE INDEX IF NOT EXISTS idx_modified ON files(modified_at);

        CREATE TABLE IF NOT EXISTS meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
        INSERT OR IGNORE INTO meta VALUES ('schema_version','2.0.0');
    """)
    conn.commit()
    conn.close()


# ── 유틸 ────────────────────────────────────────────────────
def extract_year(text: str) -> Optional[int]:
    m = YEAR_RE.search(text)
    return int(m.group(1)) if m else None


def build_full_text(fpath: Path, nas_root: Path) -> str:
    try:
        parts = list(fpath.relative_to(nas_root).parts)
    except ValueError:
        parts = list(fpath.parts[-4:])
    parts[-1] = re.sub(r'[_\-\.]+', ' ', fpath.stem)
    return ' '.join(parts)


# ── 파일 스캔 ───────────────────────────────────────────────
def scan_files(nas_paths: list[str],
               include_ext: list[str],
               exclude_folders: list[str]):
    ext_set  = {e.lower() for e in include_ext}
    excl_set = {f.lower() for f in exclude_folders}

    for root_str in nas_paths:
        root = Path(root_str)
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [
                d for d in dirnames
                if d.lower() not in excl_set
                and not d.startswith('.')
            ]
            for fname in filenames:
                fpath = Path(dirpath) / fname
                if fpath.suffix.lower() in ext_set:
                    yield fpath


# ── 메타데이터 추출 ─────────────────────────────────────────
def extract_metadata(fpath: Path, nas_root: Path) -> dict:
    stat = fpath.stat()
    full_text = build_full_text(fpath, nas_root)
    return {
        "filename"     : fpath.name,
        "filename_stem": fpath.stem,
        "filepath"     : str(fpath),
        "extension"    : fpath.suffix.lower(),
        "path_parts"   : json.dumps(list(fpath.parts),
                                    ensure_ascii=False),
        "full_text"    : full_text,
        "file_year"    : extract_year(str(fpath)),
        "file_size"    : stat.st_size,
        "modified_at"  : datetime.fromtimestamp(stat.st_mtime)
                         .strftime("%Y-%m-%d %H:%M:%S"),
        "created_at"   : datetime.fromtimestamp(stat.st_ctime)
                         .strftime("%Y-%m-%d %H:%M:%S"),
        "indexed_at"   : datetime.now()
                         .strftime("%Y-%m-%d %H:%M:%S"),
    }


# ── DB upsert ───────────────────────────────────────────────
def upsert_file(conn: sqlite3.Connection,
                meta: dict, emb: np.ndarray):
    conn.execute("""
        INSERT INTO files
            (filename, filename_stem, filepath, extension,
             path_parts, full_text, file_year, file_size,
             modified_at, created_at, embedding, indexed_at)
        VALUES
            (:filename, :filename_stem, :filepath, :extension,
             :path_parts, :full_text, :file_year, :file_size,
             :modified_at, :created_at, :embedding, :indexed_at)
        ON CONFLICT(filepath) DO UPDATE SET
            filename      = excluded.filename,
            filename_stem = excluded.filename_stem,
            extension     = excluded.extension,
            full_text     = excluded.full_text,
            file_year     = excluded.file_year,
            file_size     = excluded.file_size,
            modified_at   = excluded.modified_at,
            embedding     = excluded.embedding,
            indexed_at    = excluded.indexed_at
    """, {**meta, "embedding": emb.astype(np.float32).tobytes()})


# ── 메인 인덱싱 ─────────────────────────────────────────────
def run_index(
    progress_cb: Callable[[int, int, str], None] = None,
    cancel_flag: list = None          # [False] → [True] 로 바꾸면 중단
) -> dict:
    """
    progress_cb(current, total, current_file_path)
    cancel_flag: [False] 리스트 — True로 바꾸면 중단
    Returns: {"total": int, "success": int, "skipped": int}
    """
    init_db()
    config  = load_config()
    cfg_nas = config["nas"]

    # 활성화된 NAS 경로만 수집
    nas_paths = [
        c["path"] for c in cfg_nas.get("connections", [])
        if c.get("enabled", True)
    ]
    if not nas_paths:
        return {"total": 0, "success": 0, "skipped": 0,
                "error": "활성화된 NAS 경로가 없습니다."}

    # 모델 로드
    from sentence_transformers import SentenceTransformer
    model_path = MODELS_DIR / Path(
        config["model"]["local_path"]).name
    model = SentenceTransformer(str(model_path))

    batch_size = config["model"]["batch_size"]
    all_files  = list(scan_files(
        nas_paths,
        cfg_nas["include_extensions"],
        cfg_nas["exclude_folders"]
    ))
    total   = len(all_files)
    success = 0
    skipped = 0

    conn = sqlite3.connect(DB_PATH)

    for start in range(0, total, batch_size):
        if cancel_flag and cancel_flag[0]:
            break

        batch = all_files[start: start + batch_size]
        metas, texts = [], []

        for fpath in batch:
            try:
                meta = extract_metadata(fpath, Path(nas_paths[0]))
                metas.append(meta)
                texts.append(meta["full_text"])
            except Exception:
                skipped += 1

        if not texts:
            continue

        embeddings = model.encode(
            texts, batch_size=batch_size,
            show_progress_bar=False,
            convert_to_numpy=True
        )

        for meta, emb in zip(metas, embeddings):
            upsert_file(conn, meta, emb)
            success += 1

        conn.commit()

        done = min(start + batch_size, total)
        if progress_cb:
            progress_cb(done, total, str(batch[-1]))

    conn.close()
    return {"total": total, "success": success, "skipped": skipped}
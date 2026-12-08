import sqlite3
import numpy as np
from pathlib import Path
from app.utils.config import ConfigManager


class Searcher:
    def __init__(self, config_manager: ConfigManager):
        self.config = config_manager
        self.model = None  # 첫 검색 시 로드

    def _get_base(self) -> Path:
        import sys
        if getattr(sys, 'frozen', False):
            return Path(sys.executable).parent
        return Path(__file__).parent.parent.parent

    def _ensure_model(self):
        """첫 검색 호출 시 모델 로드 (지연 로딩)"""
        if self.model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
            model_path = self._get_base() / self.config.get_model_path()
            if model_path.exists():
                self.model = SentenceTransformer(str(model_path))
            else:
                self.model = SentenceTransformer(
                    self.config.get_model_path())
        except Exception as e:
            raise RuntimeError(f"모델 로드 실패: {e}")

    def _get_db_path(self) -> Path:
        return self._get_base() / self.config.get_db_path()

    def search(self, query: str, nas_name: str = None,
               ext_filter: str = None, year_filter: str = None,
               max_results: int = None) -> list[dict]:

        if not query.strip():
            return []

        db_path = self._get_db_path()
        if not db_path.exists():
            return []

        self._ensure_model()  # 여기서 모델 로드

        search_cfg = self.config.get_search_config()
        limit = max_results or search_cfg.get("max_results", 50)
        threshold = search_cfg.get("similarity_threshold", 0.3)

        query_vec = self.model.encode(query, convert_to_numpy=True)

        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        conditions = []
        params = []
        if nas_name:
            conditions.append("nas_name = ?")
            params.append(nas_name)
        if ext_filter:
            conditions.append("extension = ?")
            params.append(ext_filter.lower())
        if year_filter:
            conditions.append("modified_year = ?")
            params.append(year_filter)

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""
        cur.execute(
            f"SELECT id, nas_name, file_path, file_name, extension, "
            f"modified_date, file_size, embedding FROM files {where}",
            params
        )
        rows = cur.fetchall()
        conn.close()

        if not rows:
            return []

        results = []
        for row in rows:
            emb_blob = row["embedding"]
            if emb_blob is None:
                continue
            emb = np.frombuffer(emb_blob, dtype=np.float32)
            sim = float(np.dot(query_vec, emb) /
                        (np.linalg.norm(query_vec) * np.linalg.norm(emb) + 1e-9))

            bonus = 0.0
            fname_lower = row["file_name"].lower()
            for word in query.lower().split():
                if word in fname_lower:
                    bonus += 0.15

            score = min(sim + bonus, 1.0)
            if score >= threshold:
                results.append({
                    "score": score,
                    "nas_name": row["nas_name"],
                    "file_path": row["file_path"],
                    "file_name": row["file_name"],
                    "extension": row["extension"],
                    "modified_date": row["modified_date"],
                    "file_size": row["file_size"],
                })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

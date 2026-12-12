# app/core/searcher.py
import sqlite3
import numpy as np
from pathlib import Path


class Searcher:
    def __init__(self, config):
        self.config = config
        self.model  = None  # 첫 검색 시 지연 로딩

    # ── 경로 헬퍼 ─────────────────────────────────────────
    def _base(self) -> Path:
        import sys
        if getattr(sys, "frozen", False):
            return Path(sys.executable).parent
        return Path(__file__).parent.parent.parent

    def _db_path(self) -> Path:
        return self._base() / "db" / "index.db"

    # ── 모델 지연 로딩 ────────────────────────────────────
    def _ensure_model(self):
        if self.model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
            local = self._base() / self.config.model_path
            if local.exists():
                self.model = SentenceTransformer(str(local))
            else:
                self.model = SentenceTransformer(self.config.model_name)
        except Exception as e:
            raise RuntimeError(f"모델 로드 실패: {e}")

    # ── 검색 ──────────────────────────────────────────────
    def search(
        self,
        query:      str,
        nas_name:   str | None        = None,
        ext_filter: list | str | None = None,  # 리스트 또는 단일 문자열 모두 허용
        year_filter: str | None       = None,
        max_results: int | None       = None,
    ) -> list[dict]:

        if not query.strip():
            return []

        db_path = self._db_path()
        if not db_path.exists():
            return []

        self._ensure_model()

        limit     = max_results or self.config.top_k
        threshold = self.config.similarity_threshold

        query_vec = self.model.encode(query, convert_to_numpy=True)

        # ── SQL 조건 구성 ──────────────────────────────────
        conditions: list[str] = []
        params:     list      = []

        if nas_name:
            conditions.append("nas_name = ?")
            params.append(nas_name)

        # ext_filter: None / 단일 str / list[str] 모두 처리
        if ext_filter:
            if isinstance(ext_filter, str):
                ext_list = [ext_filter.lower()]
            else:
                ext_list = [e.lower() for e in ext_filter]

            placeholders = ",".join("?" * len(ext_list))
            conditions.append(f"extension IN ({placeholders})")
            params.extend(ext_list)

        if year_filter:
            # modified_date 가 ISO 형식(YYYY-MM-DD...) 이므로 LIKE 사용
            conditions.append("modified_date LIKE ?")
            params.append(f"{year_filter}%")

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        cur  = conn.cursor()

        cur.execute(
            f"""
            SELECT nas_name, filepath, filename, extension,
                   indexed_at, embedding
            FROM   file_index
            {where}
            """,
            params,
        )
        rows = cur.fetchall()
        conn.close()

        if not rows:
            return []

        # ── 유사도 계산 ────────────────────────────────────
        results: list[dict] = []
        kw_bonus   = self.config.keyword_bonus
        yr_bonus   = self.config.year_bonus
        query_norm = np.linalg.norm(query_vec) + 1e-9

        for row in rows:
            emb_blob = row["embedding"]
            if emb_blob is None:
                continue

            emb = np.frombuffer(emb_blob, dtype=np.float32)
            sim = float(
                np.dot(query_vec, emb)
                / (query_norm * (np.linalg.norm(emb) + 1e-9))
            )

            bonus      = 0.0
            fname_lower = row["filename"].lower()
            for word in query.lower().split():
                if len(word) >= 2 and word in fname_lower:
                    bonus += kw_bonus

            # 연도 보너스: 쿼리에 연도가 포함되고 파일명에도 있으면 가산
            import re
            years_in_query = re.findall(r"\b(20\d{2})\b", query)
            for yr in years_in_query:
                if yr in row["filepath"]:
                    bonus += yr_bonus

            score = min(sim + bonus, 1.0)
            if score < threshold:
                continue

            results.append({
                "score":         round(score, 4),
                "nas_name":      row["nas_name"],
                "file_path":     row["filepath"],
                "file_name":     row["filename"],
                "extension":     row["extension"],
                "modified_date": row["indexed_at"],
                "file_size":     "",   # file_index 테이블에 file_size 없음
            })

        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

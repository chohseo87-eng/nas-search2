# app/core/searcher.py
import sqlite3
import numpy as np
import re
from pathlib import Path


class Searcher:
    def __init__(self, config):
        self.config = config
        self.model  = None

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
        query:       str,
        nas_name:    str | None        = None,
        ext_filter:  list | str | None = None,
        year_filter: str | None        = None,
        max_results: int | None        = None,
        threshold:   float | None      = None,
    ) -> list[dict]:

        if not query.strip():
            return []

        db_path = self._db_path()
        if not db_path.exists():
            print(f"[DEBUG] DB 파일 없음: {db_path}")
            return []

        self._ensure_model()

        limit = max_results or self.config.top_k

        if threshold is not None:
            effective_threshold = threshold
        else:
            effective_threshold = min(
                getattr(self.config, "similarity_threshold", 0.10), 0.15
            )

        print(f"[DEBUG] 검색어: '{query}' | threshold: {effective_threshold}")

        query_vec = self.model.encode(query, convert_to_numpy=True)

        # ── SQL 조건 구성 ──────────────────────────────────
        conditions: list[str] = []
        params:     list      = []

        if nas_name:
            conditions.append("nas_name = ?")
            params.append(nas_name)

        if ext_filter:
            if isinstance(ext_filter, str):
                ext_list = [ext_filter.lower()]
            else:
                ext_list = [e.lower() for e in ext_filter if e]
            if ext_list:
                placeholders = ",".join("?" * len(ext_list))
                conditions.append(f"extension IN ({placeholders})")
                params.extend(ext_list)

        if year_filter and year_filter != "전체":
            conditions.append("(indexed_at LIKE ? OR filepath LIKE ?)")
            params.extend([f"{year_filter}%", f"%{year_filter}%"])

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        print(f"[DEBUG] SQL where: '{where}' | params: {params}")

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

        print(f"[DEBUG] DB 조회 행 수: {len(rows)}")

        if not rows:
            print(f"[DEBUG] DB 조회 결과 없음 — where: {where}, params: {params}")
            return []

        # ── 키워드 준비 ────────────────────────────────────
        kw_bonus    = getattr(self.config, "keyword_bonus", 0.2)
        yr_bonus    = getattr(self.config, "year_bonus", 0.1)
        query_norm  = np.linalg.norm(query_vec) + 1e-9
        query_lower = query.lower()
        keywords    = [w for w in query_lower.split() if len(w) >= 2]
        years_in_q  = re.findall(r"\b(20\d{2})\b", query)

        print(f"[DEBUG] keywords: {keywords} | years: {years_in_q}")

        # ── 전체 파일명 목록 출력 (최대 20개) ─────────────
        print(f"[DEBUG] ── 조회된 파일 목록 (최대 20개) ──")
        for i, row in enumerate(rows[:20]):
            fname_lower   = row["filename"].lower()
            keyword_hit   = any(kw in fname_lower for kw in keywords)
            has_embedding = row["embedding"] is not None
            print(
                f"[DEBUG]  {i+1:>3}. {row['filename']}"
                f" | keyword_hit={keyword_hit}"
                f" | embedding={'있음' if has_embedding else '없음(NULL)'}"
                f" | nas={row['nas_name']}"
            )

        # ── 유사도 계산 ────────────────────────────────────
        results: list[dict] = []

        for row in rows:
            emb_blob = row["embedding"]

            if emb_blob:
                emb = np.frombuffer(emb_blob, dtype=np.float32)
                sim = float(
                    np.dot(query_vec, emb)
                    / (query_norm * (np.linalg.norm(emb) + 1e-9))
                )
            else:
                sim = 0.0

            fname_lower = row["filename"].lower()
            path_lower  = row["filepath"].lower()
            bonus = 0.0

            for kw in keywords:
                if kw in fname_lower:
                    bonus += kw_bonus
                elif kw in path_lower:
                    bonus += kw_bonus * 0.5

            for yr in years_in_q:
                if yr in path_lower or yr in fname_lower:
                    bonus += yr_bonus

            score = min(sim + bonus, 1.0)
            keyword_hit = any(kw in fname_lower for kw in keywords)

            # ★ 키워드가 파일명에 직접 매칭되면 threshold 무시
            if score < effective_threshold and not keyword_hit:
                continue

            results.append({
                "score":         round(score, 4),
                "nas_name":      row["nas_name"],
                "file_path":     row["filepath"],
                "file_name":     row["filename"],
                "extension":     row["extension"],
                "modified_date": row["indexed_at"],
                "file_size":     "",
            })

        print(f"[DEBUG] 최종 결과 수: {len(results)}")
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:limit]

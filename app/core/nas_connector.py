# app/nas_connector.py
import os
import re
import subprocess
from pathlib import Path


def normalize_path(raw_path: str) -> str:
    """
    다양한 경로 형식을 UNC 또는 로컬 경로로 정규화
      file://Desktop-xxx/share  →  \\Desktop-xxx\share
      \\192.168.0.10\share      →  그대로
      C:\Users\...              →  그대로 (로컬)
    """
    path = raw_path.strip()

    if path.lower().startswith("file://"):
        path = path[7:]
        path = path.replace("/", "\\")
        if not path.startswith("\\\\"):
            path = "\\\\" + path

    elif path.startswith("\\\\"):
        pass

    elif re.match(r'^[A-Za-z]:\\', path):
        pass

    return path


def connect_nas(config: dict) -> str:
    """
    NAS 또는 공유 폴더 연결 후 정규화된 경로 반환.
    로컬 경로는 연결 없이 존재 여부만 확인.
    """
    raw = config.get("path", "")
    path = normalize_path(raw)

    # 로컬 경로
    if re.match(r'^[A-Za-z]:\\', path):
        if os.path.exists(path):
            return path
        raise FileNotFoundError(f"로컬 경로를 찾을 수 없습니다: {path}")

    # UNC 경로 — net use 연결
    username = config.get("username", "").strip()
    password = config.get("password", "").strip()

    cmd = ["net", "use", path]
    if username:
        cmd += [f"/user:{username}", password]
    cmd += ["/persistent:no"]

    result = subprocess.run(
        cmd, capture_output=True, text=True,
        encoding="utf-8", errors="replace"
    )

    if result.returncode != 0:
        err = result.stderr.strip() or result.stdout.strip()
        raise ConnectionError(f"연결 실패: {err}")

    return path


def disconnect_nas(path: str):
    """연결 해제"""
    normalized = normalize_path(path)
    if normalized.startswith("\\\\"):
        subprocess.run(
            ["net", "use", normalized, "/delete", "/yes"],
            capture_output=True
        )

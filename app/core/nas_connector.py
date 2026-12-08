"""
app/core/nas_connector.py
NAS 연결 관리 - 3단계 자동 인증 + 수동 입력 폴백
"""

import subprocess
import platform
from pathlib import Path
from typing import Optional

try:
    import keyring
    KEYRING_AVAILABLE = True
except ImportError:
    KEYRING_AVAILABLE = False

from app.utils.config import load_config, save_config

KEYRING_SERVICE = "nas-file-search"


# ── 비밀번호 keyring 관리 ───────────────────────────────────
def save_password(nas_id: str, password: str) -> bool:
    if not KEYRING_AVAILABLE:
        return False
    try:
        keyring.set_password(KEYRING_SERVICE, nas_id, password)
        return True
    except Exception:
        return False


def load_password(nas_id: str) -> Optional[str]:
    if not KEYRING_AVAILABLE:
        return None
    try:
        return keyring.get_password(KEYRING_SERVICE, nas_id)
    except Exception:
        return None


def delete_password(nas_id: str):
    if not KEYRING_AVAILABLE:
        return
    try:
        keyring.delete_password(KEYRING_SERVICE, nas_id)
    except Exception:
        pass


# ── Windows net use 연결 ────────────────────────────────────
def _net_use(path: str, username: str = "",
             password: str = "") -> dict:
    """net use 명령 실행 공통 함수"""
    if platform.system() != "Windows":
        return {"success": False, "message": "Windows 전용 기능입니다."}

    cmd = ["net", "use", path]
    if username:
        cmd += [f"/user:{username}", password]
    cmd += ["/persistent:no"]

    try:
        r = subprocess.run(
            cmd, capture_output=True,
            text=True, encoding="cp949", timeout=15
        )
        if r.returncode == 0:
            return {"success": True}
        err = (r.stderr or r.stdout).strip()
        return {"success": False, "message": err}
    except subprocess.TimeoutExpired:
        return {"success": False, "message": "연결 시간 초과 (15초)"}
    except Exception as e:
        return {"success": False, "message": str(e)}


def _disconnect(path: str):
    try:
        subprocess.run(
            ["net", "use", path, "/delete", "/yes"],
            capture_output=True, timeout=10
        )
    except Exception:
        pass


# ── 3단계 자동 연결 ─────────────────────────────────────────
def _try_direct(path: str) -> dict:
    """1단계: 직접 접근 (도메인/이미 마운트)"""
    try:
        p = Path(path)
        if p.exists():
            return {"success": True,
                    "auth_type": "direct",
                    "message": "직접 접근 성공"}
        return {"success": False, "auth_type": "direct",
                "message": "경로 없음"}
    except Exception as e:
        return {"success": False, "auth_type": "direct",
                "message": str(e)}


def _try_windows_credential(path: str) -> dict:
    """2단계: Windows 자격증명 관리자 자동 사용"""
    try:
        result = subprocess.run(
            ["cmdkey", "/list"],
            capture_output=True, text=True,
            encoding="cp949", timeout=5
        )
        server = path.lstrip("\\").split("\\")[0].lower()
        if server not in result.stdout.lower():
            return {"success": False,
                    "auth_type": "windows_credential",
                    "message": "Windows 자격증명 없음"}

        r = _net_use(path)
        if r["success"]:
            return {"success": True,
                    "auth_type": "windows_credential",
                    "message": "Windows 자격증명으로 자동 연결"}
        return {"success": False,
                "auth_type": "windows_credential",
                "message": r.get("message", "")}
    except Exception as e:
        return {"success": False,
                "auth_type": "windows_credential",
                "message": str(e)}


def _try_keyring(nas_id: str, path: str, username: str) -> dict:
    """3단계: 프로그램 저장 비밀번호 사용"""
    password = load_password(nas_id)
    if not password:
        return {"success": False, "auth_type": "keyring",
                "message": "저장된 비밀번호 없음"}
    _disconnect(path)
    r = _net_use(path, username, password)
    if r["success"]:
        return {"success": True, "auth_type": "keyring",
                "message": "저장된 비밀번호로 자동 연결"}
    return {"success": False, "auth_type": "keyring",
            "message": r.get("message", "")}


def auto_connect(nas_id: str, path: str,
                 username: str = "") -> dict:
    """
    3단계 폴백 자동 연결
    Returns: {success, auth_type, message, need_input}
    """
    for fn in [
        lambda: _try_direct(path),
        lambda: _try_windows_credential(path),
        lambda: _try_keyring(nas_id, path, username),
    ]:
        result = fn()
        if result["success"]:
            return {**result, "need_input": False}

    return {
        "success"   : False,
        "auth_type" : "manual_required",
        "message"   : "자동 연결 실패 — 아이디/비밀번호를 입력해주세요",
        "need_input": True,
        "nas_id"    : nas_id,
        "path"      : path,
    }


def connect_with_credential(path: str, username: str,
                             password: str) -> dict:
    """수동 입력 자격증명으로 연결 (테스트/저장 후 연결)"""
    _disconnect(path)
    r = _net_use(path, username, password)
    if r["success"]:
        try:
            items = list(Path(path).iterdir())
            return {"success": True,
                    "message": "연결 성공",
                    "file_count": len(items)}
        except Exception:
            return {"success": True,
                    "message": "연결 성공", "file_count": 0}
    return {"success": False,
            "message": r.get("message", "연결 실패")}


def connect_all_enabled() -> list[dict]:
    """활성화된 모든 NAS 자동 연결 시도"""
    config = load_config()
    results = []
    for conn in config["nas"].get("connections", []):
        if not conn.get("enabled", True):
            continue
        result = auto_connect(
            conn["id"], conn["path"],
            conn.get("username", "")
        )
        result["id"]    = conn["id"]
        result["label"] = conn.get("label", conn["id"])
        results.append(result)
    return results


# ── 연결 정보 CRUD ──────────────────────────────────────────
def load_connections() -> list[dict]:
    config = load_config()
    connections = config["nas"].get("connections", [])
    for c in connections:
        c["has_password"] = load_password(c["id"]) is not None
    return connections


def save_connection(conn_data: dict,
                    password: str = None) -> dict:
    config = load_config()
    connections = config["nas"].get("connections", [])
    existing_ids = [c["id"] for c in connections]

    new_conn = {
        "id"              : conn_data["id"],
        "label"           : conn_data.get("label", ""),
        "path"            : conn_data["path"],
        "username"        : conn_data.get("username", ""),
        "_password_stored": bool(password),
        "enabled"         : conn_data.get("enabled", True),
    }

    if conn_data["id"] in existing_ids:
        idx = existing_ids.index(conn_data["id"])
        connections[idx] = new_conn
    else:
        connections.append(new_conn)

    config["nas"]["connections"] = connections
    save_config(config)

    if password:
        save_password(conn_data["id"], password)

    return {"success": True}


def delete_connection(nas_id: str):
    config = load_config()
    config["nas"]["connections"] = [
        c for c in config["nas"].get("connections", [])
        if c["id"] != nas_id
    ]
    save_config(config)
    delete_password(nas_id)
# app/core/nas_connector.py
import os
import re
import subprocess
from pathlib import Path


def _normalize_path(raw: str) -> str:
    """
    file://Desktop-xxx/share  →  \\Desktop-xxx\share
    \\server\share            →  그대로
    /mnt/nas/share            →  그대로 (Linux/Mac)
    """
    raw = raw.strip()

    # file:// 형태 → UNC 변환
    if raw.lower().startswith("file://"):
        unc = raw[7:]                        # Desktop-xxx/share
        unc = unc.replace("/", "\\")
        if not unc.startswith("\\\\"):
            unc = "\\\\" + unc
        return unc

    # 슬래시 혼용 정리
    if raw.startswith("\\\\") or raw.startswith("//"):
        return raw.replace("/", "\\")

    return raw


def connect_nas(nas_entry: dict) -> str:
    """
    NAS에 연결하고 접근 가능한 루트 경로 문자열을 반환.
    실패 시 RuntimeError 발생.
    """
    raw_path = nas_entry.get("path", "").strip()
    username = nas_entry.get("username", "").strip()
    password = nas_entry.get("password", "").strip()

    if not raw_path:
        raise RuntimeError("NAS 경로가 비어 있습니다.")

    path = _normalize_path(raw_path)

    # UNC 경로인 경우 net use 로 연결 시도
    if path.startswith("\\\\"):
        _net_use(path, username, password)

    # 경로 접근 가능 여부 확인
    if not os.path.exists(path):
        raise RuntimeError(
            f"경로에 접근할 수 없습니다: {path}\n"
            "NAS가 켜져 있는지, 경로·계정 정보를 확인해주세요."
        )

    return path


def test_connection(nas_entry: dict) -> tuple[bool, str]:
    """
    연결 테스트. (성공여부, 메시지) 반환.
    """
    try:
        path = connect_nas(nas_entry)
        # 폴더 목록 1개만 읽어서 실제 접근 확인
        entries = os.listdir(path)
        count   = len(entries)
        return True, f"연결 성공! ({count}개 항목 확인됨)\n경로: {path}"
    except Exception as e:
        return False, str(e)


def _net_use(unc: str, username: str, password: str):
    """
    Windows net use 로 UNC 경로 마운트.
    이미 연결된 경우 조용히 넘어감.
    """
    # 이미 접근 가능하면 스킵
    if os.path.exists(unc):
        return

    cmd = ["net", "use", unc]
    if password:
        cmd.append(password)
    if username:
        cmd += ["/user:" + username]
    cmd.append("/persistent:no")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=15
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"net use 실패: {result.stderr.strip() or result.stdout.strip()}"
            )
    except subprocess.TimeoutExpired:
        raise RuntimeError("NAS 연결 시간 초과 (15초)")
    except FileNotFoundError:
        # net use 명령어 없는 환경(Linux 등) 무시
        pass

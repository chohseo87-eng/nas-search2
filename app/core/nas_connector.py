import os
import subprocess
from app.utils.config import ConfigManager


class NASConnector:
    def __init__(self, nas: dict, config_manager: ConfigManager = None):
        self.nas = nas
        self.config = config_manager

    def _get_password(self) -> str:
        """keyring에서 비밀번호 조회, 없으면 빈 문자열 반환."""
        try:
            import keyring
            pw = keyring.get_password("nas_search", f"{self.nas.get('name')}_password")
            return pw or ""
        except Exception:
            return ""

    def test_connection(self) -> tuple[bool, str]:
        """NAS 연결 테스트. (성공여부, 메시지) 반환."""
        host = self.nas.get("host", "").strip()
        share = self.nas.get("share", "").strip()
        username = self.nas.get("username", "").strip()
        password = self._get_password()

        if not host:
            return False, "NAS 주소가 비어 있습니다."

        # UNC 경로 조합
        if share:
            unc = f"\\\\{host}\\{share}"
        else:
            unc = f"\\\\{host}"

        # 이미 접근 가능한지 먼저 확인
        if os.path.exists(unc):
            return True, f"{unc} 연결 성공"

        # net use 로 인증 시도
        try:
            cmd = ["net", "use", unc]
            if username:
                cmd += [f"/user:{username}", password]
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=10
            )
            if result.returncode == 0:
                return True, f"{unc} 연결 성공"
            else:
                err = result.stderr.strip() or result.stdout.strip()
                return False, f"연결 실패: {err}"
        except subprocess.TimeoutExpired:
            return False, "연결 시간 초과 (10초)"
        except Exception as e:
            return False, f"오류: {str(e)}"

    def get_unc_path(self) -> str:
        """검색에 사용할 UNC 경로 반환."""
        host = self.nas.get("host", "").strip()
        share = self.nas.get("share", "").strip()
        sub_path = self.nas.get("path", "/").strip().lstrip("/")

        if share:
            base = f"\\\\{host}\\{share}"
        else:
            base = f"\\\\{host}"

        if sub_path:
            return os.path.join(base, sub_path.replace("/", "\\"))
        return base

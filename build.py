"""
GitHub Actions 에서 실행되는 PyInstaller 빌드 스크립트
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent

# sentence_transformers 패키지 위치 확인
import sentence_transformers
ST_PATH = Path(sentence_transformers.__file__).parent

import transformers
TF_PATH = Path(transformers.__file__).parent

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--windowed",                      # 콘솔 창 숨김
    "--name", "NAS검색",

    # ── 데이터 파일 포함 ──────────────────────────────
    "--add-data", f"{ST_PATH};sentence_transformers",
    "--add-data", f"{TF_PATH};transformers",

    # ── 숨겨진 import 명시 ────────────────────────────
    "--hidden-import", "sentence_transformers",
    "--hidden-import", "sentence_transformers.models",
    "--hidden-import", "sentence_transformers.losses",
    "--hidden-import", "transformers",
    "--hidden-import", "transformers.models",
    "--hidden-import", "transformers.modeling_utils",
    "--hidden-import", "huggingface_hub",
    "--hidden-import", "tokenizers",
    "--hidden-import", "tqdm",
    "--hidden-import", "numpy",
    "--hidden-import", "torch",
    "--hidden-import", "sklearn.metrics.pairwise",
    "--hidden-import", "scipy.spatial.distance",
    "--hidden-import", "keyring",
    "--hidden-import", "keyring.backends",
    "--hidden-import", "keyring.backends.Windows",

    # ── 불필요한 모듈 제외 (용량 절감) ───────────────
    "--exclude-module", "matplotlib",
    "--exclude-module", "IPython",
    "--exclude-module", "jupyter",
    "--exclude-module", "notebook",
    "--exclude-module", "PIL",
    "--exclude-module", "cv2",

    # ── 엔트리포인트 ──────────────────────────────────
    "main.py",
]

print("=" * 60)
print("PyInstaller 빌드 시작")
print("=" * 60)

result = subprocess.run(cmd, check=True)
print("\n✅ 빌드 완료: dist/NAS검색/NAS검색.exe")

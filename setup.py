"""
setup.py
개발 환경 구성 + 모델 다운로드
빌드 전 1회 실행
"""

import sys
import subprocess
import platform
from pathlib import Path

BASE_DIR  = Path(__file__).parent
ENV_DIR   = BASE_DIR / "env"
IS_WIN    = platform.system() == "Windows"
PYTHON    = ENV_DIR / ("Scripts/python.exe" if IS_WIN else "bin/python")
PIP       = ENV_DIR / ("Scripts/pip.exe"    if IS_WIN else "bin/pip")

PACKAGES = [
    "torch==2.3.1+cpu",
    "sentence-transformers==3.0.1",
    "PyQt6==6.7.0",
    "numpy==1.26.4",
    "keyring==25.2.1",
    "pyinstaller==6.8.0",
]
TORCH_INDEX = "https://download.pytorch.org/whl/cpu"


def run(cmd, **kw):
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        print(f"[ERROR] {' '.join(str(c) for c in cmd)}")
        sys.exit(1)


def main():
    print("\n🔧 개발 환경 구성 시작\n")

    # 가상환경
    if not PYTHON.exists():
        run([sys.executable, "-m", "venv", str(ENV_DIR)])
        print("✅ 가상환경 생성")

    # torch (CPU)
    run([str(PIP), "install", "torch==2.3.1+cpu",
         "--index-url", TORCH_INDEX, "--quiet"])

    # 나머지 패키지
    others = [p for p in PACKAGES if not p.startswith("torch")]
    run([str(PIP), "install"] + others + ["--quiet"])
    print("✅ 패키지 설치 완료")

    # 모델 다운로드
    model_dir = BASE_DIR / "models" / "ko-sroberta-multitask"
    if not (model_dir / "config.json").exists():
        model_dir.mkdir(parents=True, exist_ok=True)
        print("⏳ 임베딩 모델 다운로드 중...")
        run([str(PYTHON), "-c", f"""
from sentence_transformers import SentenceTransformer
m = SentenceTransformer('jhgan/ko-sroberta-multitask')
m.save(r'{model_dir}')
print('✅ 모델 저장 완료')
"""])
    else:
        print("✅ 모델 이미 존재")

    # resources 폴더
    (BASE_DIR / "resources").mkdir(exist_ok=True)
    ico = BASE_DIR / "resources" / "icon.ico"
    if not ico.exists():
        print("⚠️  resources/icon.ico 없음 — 기본 아이콘 사용됨")

    print("\n✅ 환경 구성 완료!")
    print("   다음 단계:")
    print("   1. env\\Scripts\\python.exe main.py  ← 실행 테스트")
    print("   2. env\\Scripts\\python.exe build.py ← .exe 빌드")


if __name__ == "__main__":
    main()
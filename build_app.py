#!/usr/bin/env python3
"""
통합 빌드 스크립트 - Mac 및 Windows 지원
사용법:
    python build_app.py --platform mac
    python build_app.py --platform win
    python build_app.py --platform all
"""

import os
import sys
import subprocess
import argparse
import platform
from pathlib import Path

BASE_DIR = Path(__file__).parent.absolute()
SPEC_FILE = BASE_DIR / "ExcelReportGenerator.spec"


def build_mac():
    """macOS 앱 빌드"""
    print("=" * 60)
    print("macOS 앱 빌드 시작...")
    print("=" * 60)
    
    if not SPEC_FILE.exists():
        print(f"오류: {SPEC_FILE} 파일을 찾을 수 없습니다.")
        return False
    
    try:
        # PyInstaller 실행
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--clean",
            str(SPEC_FILE)
        ]
        
        print(f"실행 명령: {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=BASE_DIR, check=True)
        
        app_path = BASE_DIR / "dist" / "ExcelReportGenerator.app"
        if app_path.exists():
            print(f"\n✅ 빌드 성공: {app_path}")
            print(f"\n앱 크기: {get_size(app_path)}")
            return True
        else:
            print("❌ 빌드 실패: 앱 파일을 찾을 수 없습니다.")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"❌ 빌드 오류: {e}")
        return False
    except Exception as e:
        print(f"❌ 예상치 못한 오류: {e}")
        return False


def build_windows():
    """Windows 앱 빌드"""
    print("=" * 60)
    print("Windows 앱 빌드 시작...")
    print("=" * 60)
    
    if platform.system() != "Windows":
        print("경고: Windows가 아닌 시스템에서 Windows 빌드를 시도합니다.")
    
    if not SPEC_FILE.exists():
        print(f"오류: {SPEC_FILE} 파일을 찾을 수 없습니다.")
        return False
    
    try:
        # Windows용 spec 파일 수정 필요할 수 있음
        cmd = [
            sys.executable, "-m", "PyInstaller",
            "--clean",
            "--onefile",  # Windows는 단일 실행 파일로
            str(SPEC_FILE)
        ]
        
        print(f"실행 명령: {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=BASE_DIR, check=True)
        
        exe_path = BASE_DIR / "dist" / "ExcelReportGenerator.exe"
        if exe_path.exists():
            print(f"\n✅ 빌드 성공: {exe_path}")
            print(f"\n실행 파일 크기: {get_size(exe_path)}")
            return True
        else:
            print("❌ 빌드 실패: 실행 파일을 찾을 수 없습니다.")
            return False
            
    except subprocess.CalledProcessError as e:
        print(f"❌ 빌드 오류: {e}")
        return False
    except Exception as e:
        print(f"❌ 예상치 못한 오류: {e}")
        return False


def build_dmg():
    """DMG 파일 생성 (macOS만)"""
    if platform.system() != "Darwin":
        print("DMG는 macOS에서만 생성할 수 있습니다.")
        return False
    
    dmg_script = BASE_DIR / "build_dmg.sh"
    if not dmg_script.exists():
        print(f"경고: {dmg_script} 파일을 찾을 수 없습니다.")
        return False
    
    try:
        subprocess.run(["bash", str(dmg_script)], cwd=BASE_DIR, check=True)
        dmg_path = BASE_DIR / "ExcelReportGenerator.dmg"
        if dmg_path.exists():
            print(f"\n✅ DMG 생성 성공: {dmg_path}")
            print(f"DMG 크기: {get_size(dmg_path)}")
            return True
        return False
    except Exception as e:
        print(f"❌ DMG 생성 오류: {e}")
        return False


def get_size(path):
    """파일/디렉토리 크기 반환"""
    if path.is_file():
        size = path.stat().st_size
    else:
        size = sum(f.stat().st_size for f in path.rglob('*') if f.is_file())
    
    # 크기를 읽기 쉬운 형식으로 변환
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.2f} {unit}"
        size /= 1024.0
    return f"{size:.2f} TB"


def check_dependencies():
    """필수 의존성 확인"""
    print("의존성 확인 중...")
    required = ['PyInstaller', 'pandas', 'matplotlib', 'openpyxl', 'seaborn']
    missing = []
    
    for package in required:
        try:
            __import__(package.lower().replace('-', '_'))
            print(f"  ✅ {package}")
        except ImportError:
            print(f"  ❌ {package} (누락)")
            missing.append(package)
    
    if missing:
        print(f"\n경고: 다음 패키지가 설치되지 않았습니다: {', '.join(missing)}")
        print("다음 명령으로 설치하세요:")
        print(f"  pip install {' '.join(missing)}")
        return False
    
    return True


def main():
    parser = argparse.ArgumentParser(description="ExcelReportGenerator 앱 빌드 스크립트")
    parser.add_argument(
        "--platform",
        choices=["mac", "win", "all"],
        default="mac" if platform.system() == "Darwin" else "win",
        help="빌드할 플랫폼 선택"
    )
    parser.add_argument(
        "--dmg",
        action="store_true",
        help="DMG 파일 생성 (macOS만)"
    )
    parser.add_argument(
        "--check-deps",
        action="store_true",
        help="의존성만 확인"
    )
    
    args = parser.parse_args()
    
    if args.check_deps:
        check_dependencies()
        return
    
    if not check_dependencies():
        print("\n의존성을 먼저 설치해주세요.")
        sys.exit(1)
    
    success = True
    
    if args.platform in ["mac", "all"]:
        success = build_mac() and success
        if args.dmg and success:
            build_dmg()
    
    if args.platform in ["win", "all"]:
        success = build_windows() and success
    
    if success:
        print("\n" + "=" * 60)
        print("✅ 빌드 완료!")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("❌ 빌드 중 오류가 발생했습니다.")
        print("=" * 60)
        sys.exit(1)


if __name__ == "__main__":
    main()


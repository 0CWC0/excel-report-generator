#!/usr/bin/env python3
"""
PyPI 배포 자동화 스크립트

사용법:
  python deploy_pypi.py --test    # Test PyPI에 배포
  python deploy_pypi.py           # 실제 PyPI에 배포
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def run_command(cmd, error_msg="명령 실행 실패"):
    """명령 실행 및 오류 처리"""
    print(f"🔧 실행 중: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode != 0:
        print(f"❌ {error_msg}")
        print(f"에러: {result.stderr}")
        sys.exit(1)
    
    print(f"✅ 완료")
    return result.stdout


def check_prerequisites():
    """사전 요구사항 확인"""
    print("=" * 60)
    print("📋 사전 요구사항 확인")
    print("=" * 60)
    
    # Git 상태 확인
    print("\n1. Git 상태 확인...")
    status = subprocess.run(
        "git status --porcelain", 
        shell=True, 
        capture_output=True, 
        text=True
    )
    
    if status.stdout.strip():
        print("⚠️  커밋되지 않은 변경사항이 있습니다:")
        print(status.stdout)
        response = input("계속하시겠습니까? (y/N): ")
        if response.lower() != 'y':
            print("❌ 배포 취소")
            sys.exit(0)
    else:
        print("✅ Git 상태 깔끔함")
    
    # 필수 파일 확인
    print("\n2. 필수 파일 확인...")
    required_files = [
        'README.md',
        'LICENSE',
        'requirements.txt',
    ]
    
    # setup.py 또는 pyproject.toml 중 하나는 있어야 함
    has_setup = Path('setup.py').exists() or Path('pyproject.toml').exists()
    
    if not has_setup:
        print("❌ setup.py 또는 pyproject.toml이 필요합니다")
        sys.exit(1)
    
    missing_files = [f for f in required_files if not Path(f).exists()]
    
    if missing_files:
        print(f"❌ 누락된 파일: {', '.join(missing_files)}")
        sys.exit(1)
    
    print("✅ 모든 필수 파일 존재")
    
    # 패키지 확인
    print("\n3. 필수 패키지 확인...")
    try:
        import build
        import twine
        print("✅ build, twine 설치됨")
    except ImportError:
        print("❌ 필수 패키지 설치 필요")
        print("실행: pip install build twine")
        sys.exit(1)


def clean_build_dirs():
    """이전 빌드 디렉토리 정리"""
    print("\n" + "=" * 60)
    print("🧹 빌드 디렉토리 정리")
    print("=" * 60)
    
    dirs_to_clean = ['build', 'dist', '*.egg-info']
    
    for pattern in dirs_to_clean:
        if '*' in pattern:
            # glob 패턴
            for path in Path('.').glob(pattern):
                if path.is_dir():
                    print(f"삭제: {path}")
                    shutil.rmtree(path)
        else:
            # 일반 디렉토리
            if Path(pattern).exists():
                print(f"삭제: {pattern}")
                shutil.rmtree(pattern)
    
    print("✅ 정리 완료")


def run_tests():
    """테스트 실행"""
    print("\n" + "=" * 60)
    print("🧪 테스트 실행")
    print("=" * 60)
    
    if Path('tests').exists():
        print("테스트 실행 중...")
        result = subprocess.run(
            "python -m pytest tests/ -v",
            shell=True,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print("❌ 테스트 실패")
            print(result.stdout)
            print(result.stderr)
            
            response = input("테스트 실패했지만 계속하시겠습니까? (y/N): ")
            if response.lower() != 'y':
                sys.exit(1)
        else:
            print("✅ 모든 테스트 통과")
    else:
        print("⚠️  tests/ 폴더가 없습니다. 테스트 건너뜀")


def build_package():
    """패키지 빌드"""
    print("\n" + "=" * 60)
    print("📦 패키지 빌드")
    print("=" * 60)
    
    run_command(
        "python -m build",
        "패키지 빌드 실패"
    )
    
    # 생성된 파일 확인
    dist_files = list(Path('dist').glob('*'))
    print(f"\n생성된 파일:")
    for f in dist_files:
        print(f"  - {f.name}")


def check_package():
    """패키지 검증"""
    print("\n" + "=" * 60)
    print("🔍 패키지 검증")
    print("=" * 60)
    
    run_command(
        "python -m twine check dist/*",
        "패키지 검증 실패"
    )


def upload_package(test=False):
    """패키지 업로드"""
    print("\n" + "=" * 60)
    if test:
        print("📤 Test PyPI에 업로드")
    else:
        print("📤 PyPI에 업로드")
    print("=" * 60)
    
    if test:
        repository = "--repository testpypi"
        url = "https://test.pypi.org/project/"
    else:
        repository = ""
        url = "https://pypi.org/project/"
        
        # 실제 PyPI는 확인 한번 더
        print("\n⚠️  실제 PyPI에 업로드하려고 합니다!")
        print("이 작업은 되돌릴 수 없습니다.")
        response = input("정말 진행하시겠습니까? (yes 입력 필요): ")
        if response != 'yes':
            print("❌ 업로드 취소")
            sys.exit(0)
    
    cmd = f"python -m twine upload {repository} dist/*"
    run_command(cmd, "업로드 실패")
    
    # 패키지 이름 추출
    import configparser
    config = configparser.ConfigParser()
    
    package_name = None
    if Path('setup.py').exists():
        # setup.py에서 추출 (간단한 방법)
        with open('setup.py') as f:
            content = f.read()
            import re
            match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                package_name = match.group(1)
    elif Path('pyproject.toml').exists():
        # pyproject.toml에서 추출
        with open('pyproject.toml') as f:
            content = f.read()
            import re
            match = re.search(r'name\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                package_name = match.group(1)
    
    if package_name:
        print(f"\n✅ 업로드 완료!")
        print(f"🔗 {url}{package_name}")


def create_git_tag():
    """Git 태그 생성"""
    print("\n" + "=" * 60)
    print("🏷️  Git 태그 생성")
    print("=" * 60)
    
    # 버전 읽기
    version = None
    if Path('excel_report_generator/__version__.py').exists():
        with open('excel_report_generator/__version__.py') as f:
            content = f.read()
            import re
            match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
            if match:
                version = match.group(1)
    
    if not version:
        version = input("버전 번호를 입력하세요 (예: 0.1.0): ")
    
    tag_name = f"v{version}"
    
    # 태그 이미 존재하는지 확인
    result = subprocess.run(
        f"git tag -l {tag_name}",
        shell=True,
        capture_output=True,
        text=True
    )
    
    if result.stdout.strip():
        print(f"⚠️  태그 {tag_name}이 이미 존재합니다")
        return
    
    # 태그 생성
    response = input(f"태그 {tag_name}을 생성하시겠습니까? (y/N): ")
    if response.lower() == 'y':
        run_command(
            f'git tag -a {tag_name} -m "Release {version}"',
            "태그 생성 실패"
        )
        
        print(f"태그를 푸시하시겠습니까?")
        response = input("(y/N): ")
        if response.lower() == 'y':
            run_command(
                f"git push origin {tag_name}",
                "태그 푸시 실패"
            )


def main():
    """메인 실행"""
    # 인자 확인
    test_mode = '--test' in sys.argv
    
    print("=" * 60)
    if test_mode:
        print("🧪 Test PyPI 배포 시작")
    else:
        print("🚀 PyPI 배포 시작")
    print("=" * 60)
    
    try:
        # 1. 사전 확인
        check_prerequisites()
        
        # 2. 빌드 디렉토리 정리
        clean_build_dirs()
        
        # 3. 테스트 실행
        run_tests()
        
        # 4. 패키지 빌드
        build_package()
        
        # 5. 패키지 검증
        check_package()
        
        # 6. 업로드
        upload_package(test=test_mode)
        
        # 7. Git 태그 (실제 배포시에만)
        if not test_mode:
            create_git_tag()
        
        print("\n" + "=" * 60)
        print("✅ 배포 완료!")
        print("=" * 60)
        
        if test_mode:
            print("\n다음 단계:")
            print("1. Test PyPI에서 설치 테스트:")
            print("   pip install --index-url https://test.pypi.org/simple/ your-package")
            print("2. 문제 없으면 실제 배포:")
            print("   python deploy_pypi.py")
        else:
            print("\n다음 단계:")
            print("1. PyPI에서 설치 테스트:")
            print("   pip install your-package")
            print("2. GitHub Release 생성")
            print("3. 홍보 시작!")
        
    except KeyboardInterrupt:
        print("\n\n❌ 사용자가 취소했습니다")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 예상치 못한 오류: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()

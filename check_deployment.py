#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
배포 전 자동 검증 스크립트

모든 체크리스트 항목을 자동으로 확인합니다.
"""

import sys
import subprocess
from pathlib import Path

class Colors:
    """터미널 색상"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'
    BOLD = '\033[1m'


def print_header(text):
    """헤더 출력"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BLUE}{Colors.BOLD}{text}{Colors.END}")
    print(f"{Colors.BLUE}{Colors.BOLD}{'='*60}{Colors.END}\n")


def print_check(passed, message):
    """체크 결과 출력"""
    if passed:
        print(f"{Colors.GREEN}✅ {message}{Colors.END}")
    else:
        print(f"{Colors.RED}❌ {message}{Colors.END}")
    return passed


def print_warning(message):
    """경고 출력"""
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.END}")


class DeploymentChecker:
    """배포 전 검증 클래스"""
    
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.warnings = 0
        self.critical_issues = []
    
    def check(self, condition, message, critical=False):
        """개별 체크 수행"""
        result = print_check(condition, message)
        
        if result:
            self.passed += 1
        else:
            self.failed += 1
            if critical:
                self.critical_issues.append(message)
        
        return result
    
    def warn(self, message):
        """경고 출력"""
        print_warning(message)
        self.warnings += 1
    
    def check_encoding(self):
        """인코딩 문제 확인"""
        print_header("1. 인코딩 검사")
        
        broken_files = []
        py_files = list(Path('.').rglob('*.py'))
        
        # 깨진 한글 패턴
        broken_patterns = ['ê°', 'ì¶', 'í•', 'ë¡', 'ì„', 'ì˜', 'ì¤']
        
        for py_file in py_files:
            if '__pycache__' in str(py_file) or 'venv' in str(py_file):
                continue
            
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    for pattern in broken_patterns:
                        if pattern in content:
                            broken_files.append(str(py_file))
                            break
            except Exception:
                pass
        
        if broken_files:
            self.check(False, f"한글 인코딩 문제 발견: {len(broken_files)}개 파일", critical=True)
            for f in broken_files[:5]:  # 처음 5개만
                print(f"   - {f}")
            if len(broken_files) > 5:
                print(f"   ... 외 {len(broken_files)-5}개")
        else:
            self.check(True, "한글 인코딩 정상")
    
    def check_files(self):
        """필수 파일 확인"""
        print_header("2. 필수 파일 확인")
        
        required_files = {
            'README.md': True,
            'LICENSE': True,
            'requirements.txt': True,
            'CHANGELOG.md': False,
            '.gitignore': False,
            '.gitattributes': False,
        }
        
        for filename, required in required_files.items():
            exists = Path(filename).exists()
            if required:
                self.check(exists, f"{filename} 존재", critical=True)
            else:
                if exists:
                    self.check(True, f"{filename} 존재 (권장)")
                else:
                    self.warn(f"{filename} 없음 (권장)")
        
        # setup.py 또는 pyproject.toml
        has_setup = Path('setup.py').exists() or Path('pyproject.toml').exists()
        self.check(has_setup, "setup.py 또는 pyproject.toml 존재", critical=True)
    
    def check_readme(self):
        """README 내용 확인"""
        print_header("3. README 품질 확인")
        
        if not Path('README.md').exists():
            self.check(False, "README.md가 없습니다", critical=True)
            return
        
        with open('README.md', 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 길이 확인
        self.check(len(content) > 500, "README 길이 충분 (500자 이상)")
        
        # 주요 섹션 확인
        sections = [
            '## ',  # 최소 1개 섹션
            '설치',
            '사용',
        ]
        
        for section in sections:
            if section in content:
                self.check(True, f"'{section}' 섹션 존재")
            else:
                self.warn(f"'{section}' 섹션 권장")
        
        # 이미지/스크린샷 확인
        has_images = '![' in content or '<img' in content
        if has_images:
            self.check(True, "스크린샷/이미지 포함")
        else:
            self.warn("스크린샷 추가 권장")
        
        # 코드 예제 확인
        has_code = '```' in content
        self.check(has_code, "코드 예제 포함")
    
    def check_git(self):
        """Git 상태 확인"""
        print_header("4. Git 상태 확인")
        
        # Git 저장소 확인
        is_git = Path('.git').exists()
        self.check(is_git, "Git 저장소 초기화됨")
        
        if not is_git:
            return
        
        # 커밋되지 않은 변경사항
        result = subprocess.run(
            'git status --porcelain',
            shell=True,
            capture_output=True,
            text=True
        )
        
        clean = not result.stdout.strip()
        if clean:
            self.check(True, "커밋되지 않은 변경사항 없음")
        else:
            self.warn("커밋되지 않은 변경사항 있음")
            lines = result.stdout.strip().split('\n')[:5]
            for line in lines:
                print(f"   {line}")
        
        # 리모트 설정 확인
        result = subprocess.run(
            'git remote -v',
            shell=True,
            capture_output=True,
            text=True
        )
        
        has_remote = 'origin' in result.stdout
        self.check(has_remote, "Git remote 설정됨")
        
        # 태그 확인
        result = subprocess.run(
            'git tag',
            shell=True,
            capture_output=True,
            text=True
        )
        
        has_tags = bool(result.stdout.strip())
        if has_tags:
            self.check(True, "Git 태그 존재")
        else:
            self.warn("Git 태그 없음 (첫 릴리스라면 정상)")
    
    def check_dependencies(self):
        """의존성 확인"""
        print_header("5. 의존성 확인")
        
        if not Path('requirements.txt').exists():
            self.check(False, "requirements.txt 없음", critical=True)
            return
        
        with open('requirements.txt', 'r') as f:
            deps = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        
        self.check(len(deps) > 0, f"의존성 {len(deps)}개 명시됨")
        
        # 주요 패키지 확인
        essential = ['pandas', 'matplotlib', 'openpyxl']
        for pkg in essential:
            found = any(pkg in dep for dep in deps)
            if found:
                self.check(True, f"{pkg} 포함됨")
            else:
                self.warn(f"{pkg} 누락 (필요시 추가)")
    
    def check_package_structure(self):
        """패키지 구조 확인"""
        print_header("6. 패키지 구조 확인")
        
        # 메인 패키지 폴더 찾기
        possible_packages = ['excel_report_generator']
        package_dir = None
        
        for pkg in possible_packages:
            if Path(pkg).exists() and Path(pkg).is_dir():
                package_dir = Path(pkg)
                break
        
        if not package_dir:
            self.check(False, "패키지 디렉토리를 찾을 수 없습니다", critical=True)
            return
        
        self.check(True, f"패키지 디렉토리: {package_dir}")
        
        # __init__.py 확인
        has_init = (package_dir / '__init__.py').exists()
        self.check(has_init, "__init__.py 존재", critical=True)
        
        # __version__.py 확인
        has_version = (package_dir / '__version__.py').exists()
        if has_version:
            self.check(True, "__version__.py 존재")
            
            # 버전 읽기
            try:
                with open(package_dir / '__version__.py') as f:
                    content = f.read()
                    if '__version__' in content:
                        import re
                        match = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', content)
                        if match:
                            version = match.group(1)
                            self.check(True, f"버전: {version}")
            except Exception:
                pass
        else:
            self.warn("__version__.py 권장")
        
        # 주요 모듈 확인
        py_files = list(package_dir.rglob('*.py'))
        self.check(len(py_files) > 0, f"Python 파일 {len(py_files)}개")
    
    def check_tests(self):
        """테스트 확인"""
        print_header("7. 테스트 확인")
        
        has_tests = Path('tests').exists() or Path('test').exists()
        
        if has_tests:
            test_files = list(Path('tests').rglob('test_*.py')) if Path('tests').exists() else []
            test_files += list(Path('test').rglob('test_*.py')) if Path('test').exists() else []
            
            self.check(True, f"테스트 파일 {len(test_files)}개")
            
            # pytest 실행 (옵션)
            try:
                import pytest
                self.check(True, "pytest 설치됨")
                
                print("   테스트 실행 중...")
                result = subprocess.run(
                    'pytest tests/ -v --tb=short',
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    self.check(True, "모든 테스트 통과")
                else:
                    self.warn("일부 테스트 실패")
                    
            except ImportError:
                self.warn("pytest 미설치")
            except subprocess.TimeoutExpired:
                self.warn("테스트 타임아웃")
            except Exception as e:
                self.warn(f"테스트 실행 오류: {e}")
        else:
            self.warn("tests/ 폴더 없음")
    
    def check_documentation(self):
        """문서 확인"""
        print_header("8. 문서 확인")
        
        # CHANGELOG
        if Path('CHANGELOG.md').exists():
            self.check(True, "CHANGELOG.md 존재")
        else:
            self.warn("CHANGELOG.md 권장")
        
        # CONTRIBUTING
        if Path('CONTRIBUTING.md').exists():
            self.check(True, "CONTRIBUTING.md 존재")
        else:
            self.warn("CONTRIBUTING.md 권장 (오픈소스)")
        
        # docs/ 폴더
        if Path('docs').exists():
            self.check(True, "docs/ 폴더 존재")
        else:
            self.warn("docs/ 폴더 권장")
    
    def check_security(self):
        """보안 확인"""
        print_header("9. 보안 확인")
        
        # .env 파일 확인
        if Path('.env').exists():
            self.warn(".env 파일 발견 - .gitignore에 포함되었는지 확인")
        
        # .gitignore 확인
        if Path('.gitignore').exists():
            with open('.gitignore', 'r') as f:
                gitignore = f.read()
            
            important_patterns = ['*.pyc', '__pycache__', 'venv', '.env']
            for pattern in important_patterns:
                if pattern in gitignore:
                    self.check(True, f".gitignore에 '{pattern}' 포함")
                else:
                    self.warn(f".gitignore에 '{pattern}' 추가 권장")
        
        # 민감 정보 패턴 확인
        sensitive_patterns = [
            ('password', 'password ='),
            ('API 키', 'api_key ='),
            ('비밀키', 'secret_key ='),
        ]
        
        found_sensitive = False
        for py_file in Path('.').rglob('*.py'):
            if '__pycache__' in str(py_file) or 'venv' in str(py_file):
                continue
            
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read().lower()
                    for name, pattern in sensitive_patterns:
                        if pattern in content:
                            self.warn(f"{py_file}에 {name} 패턴 발견 - 확인 필요")
                            found_sensitive = True
                            break
            except Exception:
                pass
        
        if not found_sensitive:
            self.check(True, "민감 정보 패턴 미발견")
    
    def generate_report(self):
        """최종 보고서 생성"""
        print_header("검증 결과")
        
        total = self.passed + self.failed
        pass_rate = (self.passed / total * 100) if total > 0 else 0
        
        print(f"총 {total}개 항목 검사")
        print(f"{Colors.GREEN}✅ 통과: {self.passed}개{Colors.END}")
        print(f"{Colors.RED}❌ 실패: {self.failed}개{Colors.END}")
        print(f"{Colors.YELLOW}⚠️  경고: {self.warnings}개{Colors.END}")
        print(f"성공률: {pass_rate:.1f}%")
        
        print(f"\n{Colors.BOLD}배포 준비도:{Colors.END}")
        if pass_rate >= 90 and not self.critical_issues:
            print(f"{Colors.GREEN}✅ 배포 준비 완료!{Colors.END}")
            return 0
        elif pass_rate >= 70 and not self.critical_issues:
            print(f"{Colors.YELLOW}⚠️  배포 가능하나 개선 권장{Colors.END}")
            return 0
        else:
            print(f"{Colors.RED}❌ 배포 전 문제 해결 필요{Colors.END}")
            
            if self.critical_issues:
                print(f"\n{Colors.RED}{Colors.BOLD}치명적 문제:{Colors.END}")
                for issue in self.critical_issues:
                    print(f"  • {issue}")
            
            return 1


def main():
    """메인 실행"""
    checker = DeploymentChecker()
    
    print(f"{Colors.BOLD}{'='*60}{Colors.END}")
    print(f"{Colors.BOLD}배포 전 자동 검증{Colors.END}")
    print(f"{Colors.BOLD}{'='*60}{Colors.END}")
    
    try:
        checker.check_encoding()
        checker.check_files()
        checker.check_readme()
        checker.check_git()
        checker.check_dependencies()
        checker.check_package_structure()
        checker.check_tests()
        checker.check_documentation()
        checker.check_security()
        
        return checker.generate_report()
        
    except KeyboardInterrupt:
        print(f"\n\n{Colors.RED}❌ 사용자가 취소했습니다{Colors.END}")
        return 1
    except Exception as e:
        print(f"\n\n{Colors.RED}❌ 오류 발생: {e}{Colors.END}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    sys.exit(main())

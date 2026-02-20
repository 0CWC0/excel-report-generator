"""
Excel Report Generator - Setup Script

이 파일을 프로젝트 루트 디렉토리에 위치시키세요.
"""

from setuptools import setup, find_packages
import os

# 버전 정보 읽기
version = {}
with open("excel_report_generator/__version__.py") as f:
    exec(f.read(), version)

# README 읽기
with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

# requirements.txt 읽기
with open("requirements.txt", "r", encoding="utf-8") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="excel-report-generator",
    version=version["__version__"],
    
    # 프로젝트 정보
    description="자동 Excel 데이터 분석 및 리포트 생성 도구",
    long_description=long_description,
    long_description_content_type="text/markdown",
    
    # 작성자 정보 (수정 필요)
    author="Your Name",
    author_email="your.email@example.com",
    url="https://github.com/yourusername/excel-report-generator",
    
    # 라이선스
    license="MIT",
    
    # 패키지 설정
    packages=find_packages(exclude=["tests", "tests.*", "examples"]),
    include_package_data=True,
    
    # Python 버전
    python_requires=">=3.7",
    
    # 의존성
    install_requires=requirements,
    
    # 추가 의존성 (옵션)
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.0",
            "black>=21.0",
            "flake8>=3.9",
        ],
        "docs": [
            "sphinx>=4.0",
            "sphinx-rtd-theme>=0.5",
        ],
    },
    
    # 실행 파일 (CLI 도구로 사용할 경우)
    entry_points={
        "console_scripts": [
            "excel-report=excel_report_generator.cli:main",  # CLI가 있다면
        ],
        "gui_scripts": [
            "excel-report-gui=excel_report_generator.gui:main",  # GUI 실행
        ],
    },
    
    # 패키지 데이터 (폰트, 설정 파일 등)
    package_data={
        "excel_report_generator": [
            "assets/fonts/*.ttf",
            "config/*.json",
            "templates/*.xlsx",
        ],
    },
    
    # 분류
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: End Users/Desktop",
        "Topic :: Office/Business",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Operating System :: OS Independent",
        "Natural Language :: Korean",
    ],
    
    # 키워드
    keywords="excel data-analysis report-generator visualization pandas",
    
    # 프로젝트 URL
    project_urls={
        "Bug Reports": "https://github.com/yourusername/excel-report-generator/issues",
        "Source": "https://github.com/yourusername/excel-report-generator",
        "Documentation": "https://excel-report-generator.readthedocs.io",
    },
)

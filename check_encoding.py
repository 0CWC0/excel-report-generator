#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
인코딩 문제 진단 및 보고서 생성 스크립트

프로젝트 내 Python 파일들의 인코딩 상태를 점검하고,
문제가 있는 파일들을 식별합니다.
"""

import os
import sys
import chardet
from pathlib import Path


def detect_file_encoding(file_path):
    """파일의 인코딩 감지"""
    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
            result = chardet.detect(raw_data)
            return result['encoding'], result['confidence']
    except Exception as e:
        return None, 0


def check_korean_text(file_path):
    """파일 내 한글 텍스트 깨짐 확인"""
    issues = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # 깨진 한글 패턴 확인
        broken_patterns = ['ê°', 'ì¶', 'í•', 'ë¡', 'ì„', 'ì˜', 'ì¤']
        
        for i, line in enumerate(content.split('\n'), 1):
            for pattern in broken_patterns:
                if pattern in line:
                    issues.append({
                        'line': i,
                        'content': line.strip()[:100]  # 처음 100자만
                    })
                    break
    
    except Exception as e:
        issues.append({
            'line': 0,
            'content': f"파일 읽기 오류: {str(e)}"
        })
    
    return issues


def scan_project(project_path):
    """프로젝트 전체 스캔"""
    results = {
        'total_files': 0,
        'utf8_files': 0,
        'non_utf8_files': [],
        'broken_korean_files': [],
        'problematic_files': []
    }
    
    project_path = Path(project_path)
    
    for py_file in project_path.glob('**/*.py'):
        if '__pycache__' in str(py_file):
            continue
            
        results['total_files'] += 1
        
        # 인코딩 확인
        encoding, confidence = detect_file_encoding(py_file)
        
        if encoding and 'utf' in encoding.lower():
            results['utf8_files'] += 1
        else:
            results['non_utf8_files'].append({
                'file': str(py_file),
                'encoding': encoding,
                'confidence': confidence
            })
        
        # 한글 깨짐 확인
        korean_issues = check_korean_text(py_file)
        if korean_issues:
            results['broken_korean_files'].append({
                'file': str(py_file),
                'issues': korean_issues[:5]  # 처음 5개만
            })
            
            if str(py_file) not in [f['file'] for f in results['problematic_files']]:
                results['problematic_files'].append({
                    'file': str(py_file),
                    'encoding': encoding,
                    'korean_issues': len(korean_issues)
                })
    
    return results


def generate_report(results, output_path):
    """진단 보고서 생성"""
    report = []
    
    report.append("=" * 80)
    report.append("인코딩 진단 보고서")
    report.append("=" * 80)
    report.append("")
    
    # 요약
    report.append("## 요약")
    report.append(f"- 전체 Python 파일: {results['total_files']}개")
    report.append(f"- UTF-8 파일: {results['utf8_files']}개")
    report.append(f"- Non-UTF-8 파일: {len(results['non_utf8_files'])}개")
    report.append(f"- 한글 깨짐 파일: {len(results['broken_korean_files'])}개")
    report.append("")
    
    # 문제 파일 상세
    if results['problematic_files']:
        report.append("## ⚠️  문제 파일 목록")
        report.append("")
        
        for item in results['problematic_files']:
            file_name = Path(item['file']).name
            report.append(f"### {file_name}")
            report.append(f"- 경로: {item['file']}")
            report.append(f"- 감지된 인코딩: {item['encoding']}")
            report.append(f"- 한글 깨짐 발견: {item['korean_issues']}곳")
            report.append("")
        
        # 상세 깨짐 내용
        report.append("## 📋 한글 깨짐 상세 내용")
        report.append("")
        
        for item in results['broken_korean_files']:
            file_name = Path(item['file']).name
            report.append(f"### {file_name}")
            
            for issue in item['issues']:
                if issue['line'] > 0:
                    report.append(f"- 라인 {issue['line']}: {issue['content']}")
                else:
                    report.append(f"- {issue['content']}")
            
            report.append("")
    
    # Non-UTF-8 파일
    if results['non_utf8_files']:
        report.append("## 📄 Non-UTF-8 파일 목록")
        report.append("")
        
        for item in results['non_utf8_files']:
            file_name = Path(item['file']).name
            report.append(f"- {file_name}: {item['encoding']} (신뢰도: {item['confidence']:.2f})")
        
        report.append("")
    
    # 권장 사항
    report.append("## 💡 권장 조치")
    report.append("")
    
    if results['broken_korean_files']:
        report.append("### 한글 깨짐 수정")
        report.append("1. 깨진 파일들을 UTF-8 인코딩으로 다시 저장")
        report.append("2. IDE/에디터에서 '파일 인코딩 변환' 기능 사용")
        report.append("3. 또는 iconv 명령어 사용:")
        report.append("   ```bash")
        for item in results['broken_korean_files'][:3]:  # 처음 3개만 예시
            file_path = item['file']
            report.append(f"   iconv -f UTF-8 -t UTF-8 {file_path} -o {file_path}.fixed")
        report.append("   ```")
        report.append("")
    
    if results['non_utf8_files']:
        report.append("### Non-UTF-8 파일 변환")
        report.append("1. 파일을 UTF-8로 변환")
        report.append("2. Git에서 .gitattributes 설정 확인")
        report.append("")
    
    report.append("=" * 80)
    report.append("보고서 생성 완료")
    report.append("=" * 80)
    
    # 파일로 저장
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(report))
    
    return '\n'.join(report)


def main():
    """메인 실행"""
    project_path = '/mnt/project'
    output_path = os.path.join(os.getcwd(), "encoding_report.md")
    
    print("프로젝트 인코딩 검사 시작...")
    print(f"대상 경로: {project_path}")
    print()
    
    # 스캔 실행
    results = scan_project(project_path)
    
    # 보고서 생성
    report = generate_report(results, output_path)
    
    # 콘솔 출력
    print(report)
    print()
    print(f"✅ 보고서 저장: {output_path}")
    
    # 문제 파일이 있으면 종료 코드 1
    if results['problematic_files']:
        print(f"\n⚠️  {len(results['problematic_files'])}개의 문제 파일 발견!")
        return 1
    else:
        print("\n✅ 모든 파일이 정상입니다!")
        return 0


if __name__ == '__main__':
    sys.exit(main())

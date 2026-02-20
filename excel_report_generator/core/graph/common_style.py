import os
import warnings
import matplotlib
matplotlib.use("Agg")  # 항상 비-GUI 백엔드 사용 (macOS 크래시 방지)
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# 한글 글리프 누락 경고 억제 (폰트 미설치 시 터미널 과다 출력 방지)
warnings.filterwarnings("ignore", message=".*Glyph.*missing from font.*", category=UserWarning)
# findfont 경고도 억제 (폰트 캐시 관련)
warnings.filterwarnings("ignore", message=".*findfont.*", category=UserWarning)

# 패키지 번들 한글 폰트 (excel_report_generator/assets/fonts/ 기준)
def _bundled_korean_font_path():
    """패키지 내 assets/fonts/NanumGothic-Regular.ttf 절대 경로 반환."""
    pkg_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    return os.path.join(pkg_root, "assets", "fonts", "NanumGothic-Regular.ttf")

# 모던한 색상 팔레트
COLOR_PALETTE = {
    'primary': '#4A90E2',      # 메인 블루
    'secondary': '#50C878',    # 그린
    'accent': '#FF6B6B',       # 코랄
    'warning': '#FFA726',     # 오렌지
    'info': '#42A5F5',        # 라이트 블루
    'dark': '#2C3E50',        # 다크 그레이
    'light': '#ECF0F1',       # 라이트 그레이
    'gradient_start': '#667EEA',  # 그라데이션 시작
    'gradient_end': '#764BA2',    # 그라데이션 끝
}

def get_gradient_colors(n=10):
    """그라데이션 색상 생성"""
    colors = []
    for i in range(n):
        ratio = i / (n - 1) if n > 1 else 0
        r = int(102 + (118 - 102) * ratio)  # 667EEA -> 764BA2
        g = int(126 + (75 - 126) * ratio)
        b = int(234 + (162 - 234) * ratio)
        colors.append(f'#{r:02x}{g:02x}{b:02x}')
    return colors


def _setup_korean_font():
    """
    한글 폰트 설정 (개선 버전)
    1) 패키지 번들 폰트 우선
    2) 시스템 한글 폰트 검색 (Apple LiGothic 제외)
    3) 실패 시 조용히 fallback
    """
    try:
        import matplotlib.font_manager as fm
        
        # 1) 패키지 번들 폰트 시도
        font_path = _bundled_korean_font_path()
        if os.path.isfile(font_path):
            try:
                # matplotlib 3.2+ 지원
                if hasattr(fm.fontManager, 'addfont'):
                    fm.fontManager.addfont(font_path)
                prop = fm.FontProperties(fname=font_path)
                font_name = prop.get_name()
                plt.rcParams["font.family"] = font_name
                # sans-serif 리스트 맨 앞에 추가
                current = plt.rcParams.get("font.sans-serif", [])
                if isinstance(current, str):
                    current = [current]
                plt.rcParams["font.sans-serif"] = [font_name] + [c for c in current if c != font_name]
                print(f"✓ 한글 폰트 설정 완료: {font_name}")
                return True
            except Exception as e:
                print(f"✗ 번들 폰트 로드 실패: {e}")
        
        # 2) 시스템 한글 폰트 검색
        priority_keywords = [
            "apple sd gothic neo",
            "applegothic",
            "nanum gothic",
            "nanumbarungothic",
            "malgun gothic",
            "맑은 고딕",
            "dotum",
            "돋움",
        ]
        
        chosen = None
        for kw in priority_keywords:
            for f in fm.fontManager.ttflist:
                n = f.name.lower()
                # Apple LiGothic 제외 (한글 깨짐 방지)
                if "apple ligothic" in n or "ligothic" in n:
                    continue
                if kw in n:
                    chosen = f.name
                    break
            if chosen:
                break
        
        # 키워드 매칭 실패 시 전체 검색
        if not chosen:
            for f in fm.fontManager.ttflist:
                n = f.name
                if "Apple LiGothic" in n or "LiGothic" in n:
                    continue
                if any(k in n for k in ("Nanum", "Malgun", "맑은", "Dotum", "돋움", "Apple SD Gothic", "AppleGothic")):
                    chosen = n
                    break
        
        if chosen:
            plt.rcParams["font.family"] = chosen
            current = plt.rcParams.get("font.sans-serif", [])
            if isinstance(current, str):
                current = [current]
            plt.rcParams["font.sans-serif"] = [chosen] + [c for c in current if c != chosen]
            print(f"✓ 시스템 한글 폰트 설정 완료: {chosen}")
            return True
        
        # 3) 폰트를 찾지 못함 (경고 출력)
        print("⚠ 한글 폰트를 찾을 수 없습니다. 한글이 깨져 보일 수 있습니다.")
        print("→ 나눔고딕 또는 맑은고딕 폰트 설치를 권장합니다.")
        return False
        
    except Exception as e:
        print(f"⚠ 한글 폰트 설정 중 오류: {e}")
        return False


def apply_common_style():
    """
    Report / commercial-grade matplotlib style
    세련된 비즈니스 리포트 스타일 + 한글 완벽 지원
    """
    plt.rcParams.update({
        # Figure - 고해상도 설정
        "figure.figsize": (11, 7),  # 더 큰 크기
        "figure.dpi": 100,
        "savefig.dpi": 300,  # 인쇄 품질
        "savefig.bbox": "tight",
        "savefig.facecolor": "#FAFAFA",  # 약간의 배경색
        "savefig.edgecolor": "none",
        "savefig.format": "png",
        "savefig.pad_inches": 0.15,

        # Font - 더 명확한 폰트
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica", "Malgun Gothic", "NanumGothic"],
        "font.size": 13,  # 더 크게
        "axes.titlesize": 16,  # 제목 더 크게
        "axes.labelsize": 13,  # 레이블 더 크게
        "xtick.labelsize": 11,
        "ytick.labelsize": 11,
        "figure.titlesize": 18,

        # Axes - 더 세련된 스타일
        "axes.facecolor": "#FFFFFF",
        "axes.edgecolor": "#E0E0E0",  # 더 부드러운 테두리
        "axes.linewidth": 1.0,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.labelpad": 10,
        "axes.titlepad": 15,

        # Grid - 더 부드러운 그리드
        "grid.color": "#E8E8E8",
        "grid.linestyle": "--",  # 점선으로 변경
        "grid.linewidth": 0.5,
        "grid.alpha": 0.6,

        # Ticks - 더 명확한 눈금
        "xtick.color": "#666666",
        "ytick.color": "#666666",
        "xtick.direction": "out",
        "ytick.direction": "out",
        "xtick.major.size": 6,
        "ytick.major.size": 6,
        "xtick.major.width": 1.0,
        "ytick.major.width": 1.0,
        "xtick.minor.size": 3,
        "ytick.minor.size": 3,

        # 유니코드 마이너스 대신 ASCII '-' 사용 (폰트 경고 방지)
        "axes.unicode_minus": False,

        # Legend - 더 나은 범례
        "legend.frameon": True,
        "legend.fancybox": True,
        "legend.shadow": True,
        "legend.framealpha": 0.95,
        "legend.edgecolor": "#CCCCCC",
        "legend.facecolor": "#FFFFFF",
        "legend.fontsize": 11,
        "legend.loc": "best",
        "legend.borderpad": 0.8,
        "legend.labelspacing": 0.6,

        # Lines - 더 두꺼운 선
        "lines.linewidth": 3.0,  # 더 두껍게
        "lines.markersize": 8,
        "lines.antialiased": True,
        "lines.solid_capstyle": "round",

        # Spines - 상단/우측 제거
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": True,
        "axes.spines.bottom": True,
    })
    
    # 한글 폰트 설정 (개선 버전)
    _setup_korean_font()


def clean_spines(ax):
    """
    Remove top/right spines for cleaner look
    """
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


# 테스트 함수 (선택 사항)
def test_korean_display():
    """
    한글 폰트 정상 작동 여부 테스트
    """
    apply_common_style()
    
    fig, ax = plt.subplots(figsize=(8, 5))
    
    # 테스트 데이터
    categories = ['매출', '비용', '이익', '성장률']
    values = [100, 75, 25, 15]
    
    bars = ax.bar(categories, values, color=COLOR_PALETTE['primary'])
    ax.set_title('한글 폰트 테스트 그래프', fontsize=16, fontweight='bold')
    ax.set_ylabel('금액 (백만원)', fontsize=12)
    
    # 값 표시
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.0f}',
                ha='center', va='bottom', fontsize=11)
    
    clean_spines(ax)
    plt.tight_layout()
    
    # 저장
    test_file = '/tmp/korean_font_test.png'
    plt.savefig(test_file, dpi=150, bbox_inches='tight')
    plt.close()
    
    print(f"\n✓ 테스트 그래프 저장: {test_file}")
    print("→ 한글이 정상적으로 표시되는지 확인하세요!")
    return test_file


if __name__ == "__main__":
    # 직접 실행 시 테스트
    test_korean_display()
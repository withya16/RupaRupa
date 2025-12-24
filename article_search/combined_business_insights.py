#!/usr/bin/env python3
"""
통합 비즈니스 인사이트 HTML 생성기 - 2페이지 구성
"""

import pandas as pd
from datetime import datetime
from openai import OpenAI
import time
from weasyprint import HTML, CSS
from weasyprint.text.fonts import FontConfiguration
import os

# =============================================================================
# 🔑 API 키 설정
# =============================================================================
import os
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

class CombinedBusinessInsights:
    def __init__(self):
        """통합 비즈니스 인사이트 HTML 생성기 초기화"""
        self.client = OpenAI(api_key=OPENAI_API_KEY)
    
    def get_sample_articles(self):
        """샘플 기사 데이터"""
        return [
            {
                "title": "루피아 급락, 줄줄이 하락한 주식들",
                "url": "https://www.cnbcindonesia.com/research/20250926085620-128-670352/rupiah-jatuh-deretan-saham-ini-ikutan-menangis",
                "summary": "인니는 의약품 생산을 위한 원료 수입에 크게 의존 중이라 화쳬가치 하락이 큰 영향을 미침",
                "keywords": "루피아 약세, Rupiah 환율, 환율 하락, 통화 위기, 주식 시장, 주가 급락, 증시 하락, 관련 종목, 대형주 약세, 주식시장 충격",
                "date": "2025-09-26",
                "source": "CNBN Indonesia",
                "category": "경제/산업"
            },
           {
                "title": "프라보워 정부, 외국계 병원 인도네시아 운영 허용 논의",
                "url": "https://www.tempo.co/politik/reaksi-atas-prabowo-izinkan-rs-asing-beroperasi-di-indonesia-2025600?utm_source=chatgpt.com",
                "summary": "프라보워 차기 정부가 외국계 병원의 인도네시아 내 직접 운영을 허용하는 방침을 검토 중. 의료 서비스 경쟁력 향상을 목표로 하나 국내 병원계 반발도 존재.",
                "keywords": "외국계 병원, 의료 개방, 프라보워, 보건산업, 투자자 유치, 인도네시아 의료시장, 규제 완화",
                "date": "2025-09-26",
                "source": "Tempo.co",
                "category": "정부/정치/사회"
            },
            {
                "title": "의약품 국가 조달 요건 강화, 2025년 e-카탈로그 개편",
                "url": "https://ssek.com/blog/indonesia-issues-2025-framework-for-listing-medicine-in-national-e-katalog/?utm_source=chatgpt.com",
                "summary": "정부가 의약품 조달의 투명성을 높이기 위해 국가 e-카탈로그 등록 요건을 강화함. 현지 생산 우대 정책과 품질 인증 기준이 강화되어 해외 제약사 진입 장벽이 높아질 전망.",
                "keywords": "e-카탈로그, 의약품 조달, 현지생산, 규제강화, 국가조달, BPOM, 제약정책, 2025 프레임워크",
                "date": "2025-09-26",
                "source": "SSEK Law Firm",
                "category": "정부/정치/사회"
            },
            {
                "title": "Kalbe Farma, 2025년 상반기 매출·순이익 모두 성장",
                "url": "https://english.news.cn/asiapacific/20250522/9dd6c07baee94a4d928fde8b0bdc3001/c.html?utm_source=chatgpt.com",
                "summary": "Kalbe Farma는 2025년 상반기 매출과 순이익 모두 두 자릿수 성장세를 기록. 건강보조제 및 처방의약품 부문이 실적을 견인하며 원자재 비용 절감 효과도 반영됨.",
                "keywords": "Kalbe Farma, 매출 증가, 순이익, 제약 산업, 건강보조제, 처방의약품, 실적 향상",
                "date": "2025-05-22",
                "source": "Xinhua News",
                "category": "경쟁사/산업동향"
            },
            {
                "title": "인니 정부, 수입 규제 강화… 의약품 원료 확보 부담 심화",
                "url": "https://www.cnbcindonesia.com/news/20250920004235-4-668674/mendag-terbitkan-aturan-baru-batasi-impor-singkong-tapioka-etanol?utm_source=chatgpt.com",
                "summary": "상무부가 신규 수입 규제안을 발표해 의약품 및 식품 관련 원재료 수입 절차가 복잡해짐. 현지 제약사는 원료 확보 및 생산 비용 상승 압박을 받고 있음.",
                "keywords": "수입 규제, 원자재, 의약품 원료, 상무부 규정, 생산비 상승, 공급망 리스크, 인도네시아 제약산업",
                "date": "2025-09-20",
                "source": "CNBC Indonesia",
                "category": "헬스케어/제약/규제/혁신 연구"
            },  
            {
                "title": "BPOM, 불법 성분 함유한 한방 제품 19개 회수",
                "url": "https://www.cnbcindonesia.com/lifestyle/20250924171447-33-669913/daftar-19-obat-herbal-ilegal-ditarik-bpom-bisa-picu-gangguan-jantung?utm_source=chatgpt.com",
                "summary": "BPOM이 심장 질환 유발 가능 성분이 포함된 19개 한방 제품을 회수함. 온라인 유통 제품에 대한 감독 강화 방침 발표로 시장 감시가 강화될 전망.",
                "keywords": "BPOM, 불법 의약품, 한방 제품, 제품 회수, 성분 검증, 시장감시, 규제 강화",
                "date": "2025-09-24",
                "source": "CNBC Indonesia",
                "category": "헬스케어/제약/규제/혁신 연구"
            } 
        ]
    
    def categorize_articles(self, articles):
        """기사를 카테고리별로 분류"""
        categories = {
            "정부/정치/사회": [],
            "경제/산업": [],
            "헬스케어/제약/규제/혁신 연구": [],
            "경쟁사/산업동향": []
        }
        
        for article in articles:
            category = article.get('category', '경제/산업')
            if category in categories:
                categories[category].append(article)
            else:
                # 카테고리가 정확히 매칭되지 않는 경우 가장 적절한 카테고리에 배치
                if '정치' in category or '정부' in category:
                    categories["정부/정치/사회"].append(article)
                elif '헬스케어' in category or '제약' in category or '규제' in category:
                    categories["헬스케어/제약/규제/혁신 연구"].append(article)
                elif '경쟁' in category or '산업' in category:
                    categories["경쟁사/산업동향"].append(article)
                else:
                    categories["경제/산업"].append(article)
        
        return categories
    
    def create_combined_html(self, articles):
        """통합 비즈니스 인사이트 HTML 생성 (2페이지)"""
        categories = self.categorize_articles(articles)
        
        html_content = f"""
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>인도네시아 비즈니스 인사이트</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background-color: #ffffff;
            color: #333;
            line-height: 1.4;
        }}
        
        /* 페이지 1 스타일 */
        .page-1 {{
            display: flex;
            min-height: 100vh;
            page-break-after: always;
        }}
        
        .sidebar {{
            width: 60px;
            background: linear-gradient(180deg, #FF6B35, #FF8C42);
            position: relative;
        }}
        
        .sidebar::before {{
            content: '';
            position: absolute;
            top: 20px;
            left: 20px;
            width: 20px;
            height: 20px;
            background-color: #2E86AB;
            border-radius: 3px;
        }}
        
        .main-content {{
            flex: 1;
            padding: 40px;
            background-color: #ffffff;
        }}
        
        .header {{
            margin-bottom: 40px;
        }}
        
        .company-name {{
            font-size: 14px;
            color: #2E86AB;
            font-weight: 600;
            margin-bottom: 5px;
            letter-spacing: 1px;
        }}
        
        .main-title {{
            font-size: 28px;
            color: #2E86AB;
            font-weight: 700;
            margin-bottom: 10px;
        }}
        
        .title-line {{
            width: 60px;
            height: 3px;
            background-color: #FF6B35;
            margin-bottom: 15px;
        }}
        
        .issue-title {{
            font-size: 40px;
            color: #2E86AB;
            font-weight: 900;
            margin-bottom: 40px;
        }}
        
        .hero-section {{
            margin-bottom: 50px;
        }}
        
        .hero-content {{
            width: 100%;
            max-width: 800px;
            margin: 0 auto;
            background-color: #2E86AB;
            padding: 40px;
            border-radius: 8px;
            color: white;
        }}
        
        .hero-title {{
            font-size: 24px;
            font-weight: 700;
            color: #FF6B35;
            margin-bottom: 20px;
        }}
        
        .hero-text {{
            font-size: 16px;
            line-height: 1.6;
            color: rgba(255, 255, 255, 0.9);
        }}
        
        .categories-section {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 30px;
        }}
        
        .category {{
            background-color: #ffffff;
        }}
        
        .category-title {{
            font-size: 18px;
            font-weight: 700;
            color: #2E86AB;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
        }}
        
        .category-bullet {{
            width: 8px;
            height: 8px;
            background-color: #2E86AB;
            border-radius: 50%;
            margin-right: 10px;
        }}
        
        .article-list {{
            list-style: none;
        }}
        
        .article-item {{
            margin-bottom: 8px;
            padding-left: 20px;
            position: relative;
            font-size: 16px;
            line-height: 1.3;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }}
        
        .article-item::before {{
            content: '•';
            position: absolute;
            left: 0;
            color: #666;
            font-weight: bold;
        }}
        
        .article-link {{
            color: #333;
            text-decoration: none;
        }}
        
        .article-link:hover {{
            color: #2E86AB;
            text-decoration: underline;
        }}
        
        /* 페이지 2 스타일 */
        .page-2 {{
            padding: 40px;
            page-break-before: always;
        }}
        
        .page-2-header {{
            margin-bottom: 40px;
        }}
        
        .top-bar {{
            width: 100px;
            height: 4px;
            background-color: #2E86AB;
            margin-bottom: 20px;
        }}
        
        .page-2-company-name {{
            font-size: 18px;
            color: #2E86AB;
            font-weight: 600;
            margin-bottom: 15px;
            letter-spacing: 1px;
        }}
        
        .orange-line {{
            width: 100%;
            height: 2px;
            background-color: #FF6B35;
            margin-bottom: 30px;
        }}
        
        .next-step-box {{
            background-color: #2E86AB;
            padding: 20px 30px;
            margin-bottom: 40px;
            border-radius: 8px;
        }}
        
        .next-step-label {{
            color: white;
            font-size: 16px;
            font-weight: 600;
            margin-bottom: 5px;
        }}
        
        .next-step-title {{
            color: white;
            font-size: 36px;
            font-weight: 700;
        }}
        
        .data-insights {{
            margin-bottom: 50px;
        }}
        
        .insight-section {{
            margin-bottom: 30px;
        }}
        
        .insight-title {{
            font-size: 20px;
            font-weight: 700;
            color: #333;
            margin-bottom: 15px;
            display: flex;
            align-items: center;
        }}
        
        .insight-bullet {{
            width: 8px;
            height: 8px;
            background-color: #2E86AB;
            border-radius: 50%;
            margin-right: 12px;
            flex-shrink: 0;
        }}
        
        .insight-list {{
            list-style: none;
            padding-left: 20px;
        }}
        
        .insight-item {{
            margin-bottom: 12px;
            font-size: 16px;
            line-height: 1.6;
            position: relative;
        }}
        
        .insight-item::before {{
            content: '•';
            position: absolute;
            left: -15px;
            color: #666;
            font-weight: bold;
        }}
        
        .highlight {{
            font-weight: bold;
            color: #2E86AB;
        }}
        
        .marketing-box {{
            background-color: #2E86AB;
            padding: 20px 30px;
            margin-bottom: 30px;
            border-radius: 8px;
        }}
        
        .marketing-label {{
            color: white;
            font-size: 36px;
            font-weight: 700;
        }}
        
        .marketing-content {{
            margin-top: 30px;
        }}
        
        .marketing-headline {{
            font-size: 24px;
            font-weight: 700;
            color: #333;
            margin-bottom: 25px;
            line-height: 1.4;
        }}
        
        .marketing-paragraph {{
            font-size: 14px;
            line-height: 1.8;
            color: #333;
            margin-bottom: 20px;
        }}
        
        .quoted-text {{
            color: #2E86AB;
            font-weight: 600;
        }}
        
        .bold-text {{
            font-weight: bold;
            color: #2E86AB;
        }}
        
        @media (max-width: 768px) {{
            .hero-section {{
                flex-direction: column;
            }}
            
            .categories-section {{
                grid-template-columns: 1fr;
            }}
        }}
    </style>
</head>
<body>
    <!-- 페이지 1: 비즈니스 인사이트 -->
    <div class="page-1">
        <div class="sidebar"></div>
        <div class="main-content">
            <div class="header">
                <div class="company-name">DAEWOONGS COMPANY</div>
                <div class="main-title">인도네시아 비즈니스 인사이트</div>
                <div class="title-line"></div>
                <div class="issue-title">SEPTEMBER ISSUE</div>
            </div>
            
            <div class="hero-section">
                <div class="hero-content">
                    <div class="hero-title">이달의 주요 이벤트</div>
                    <div class="hero-text">
                        인도네시아 제약 시장의 급속한 성장과 함께 현지 제약사들의 신약 개발 및 생산 확장이 활발하게 진행되고 있습니다. 
                        특히 항암제 분야에서의 기술 혁신과 규제 환경 변화가 주목받고 있으며, 
                        이는 한국 제약사들의 인도네시아 시장 진출 전략에 중요한 시사점을 제공합니다.
                    </div>
                </div>
            </div>
            
            <div class="categories-section">
"""
        
        # 카테고리별 기사 추가
        for category, articles in categories.items():
            html_content += f"""
                <div class="category">
                    <div class="category-title">
                        <div class="category-bullet"></div>
                        {category}
                    </div>
                    <ul class="article-list">
"""
            
            for article in articles:
                html_content += f"""
                        <li class="article-item">
                            <a href="{article['url']}" class="article-link">
                                {article['title']}
                            </a>
                        </li>
"""
            
            html_content += """
                    </ul>
                </div>
"""
        
        html_content += """
            </div>
        </div>
    </div>
    
    <!-- 페이지 2: 데이터 인사이트 -->
    <div class="page-2">
        <div class="page-2-header">
            <div class="top-bar"></div>
            <div class="page-2-company-name">DAEWOONGS COMPANY</div>
            <div class="orange-line"></div>
        </div>
        
        <div class="next-step-box">
            <div class="next-step-label">NEXT STEP</div>
            <div class="next-step-title">데이터 인사이트</div>
        </div>
        
        <div class="data-insights">
            <div class="insight-section">
                <div class="insight-title">
                    <div class="insight-bullet"></div>
                    시장 규모 및 성장률
                </div>
                <ul class="insight-list">
                    <li class="insight-item">인도네시아 제약 시장은 2024년 기준 약 110억 달러 규모로 추산.</li>
                    <li class="insight-item">연평균 성장률(CAGR)은 6~7% 수준으로, 아세안 국가 중 가장 빠른 성장세를 보임.</li>
                    <li class="insight-item">고령화, 건강보험 보장 확대(JKN 제도) 덕분에 의약품 수요 증가가 두드러짐.</li>
                </ul>
            </div>
            
            <div class="insight-section">
                <div class="insight-title">
                    <div class="insight-bullet"></div>
                    소비자 행동 데이터
                </div>
                <ul class="insight-list">
                    <li class="insight-item">주요 도시(자카르타·수라바야)에서는 건강보조제/비타민 구매가 빠르게 증가 (전년 대비 +15%).</li>
                    <li class="insight-item">코로나19 이후, 온라인 약국 앱(예: Halodoc, KlikDokter) 이용률이 급증.</li>
                    <li class="insight-item">젊은 층은 자가 진단 키트, OTC 의약품 소비가 증가하는 반면, 고령층은 여전히 오프라인 약국 선호.</li>
                </ul>
            </div>
            
            <div class="insight-section">
                <div class="insight-title">
                    <div class="insight-bullet"></div>
                    수입 vs 국산 의약품 비중
                </div>
                <ul class="insight-list">
                    <li class="insight-item">전체 의약품 시장의 약 75% 이상이 현지 제조.</li>
                    <li class="insight-item">하지만 원자재(API, Active Pharmaceutical Ingredient)의 90% 이상을 수입에 의존.</li>
                    <li class="insight-item">최근 정부는 <span class="bold-text">원자재 국산화(특히 항생제·백신 원료)</span>를 주요 과제로 지정.</li>
                </ul>
            </div>
        </div>
        
        <div class="next-step-box">
            <div class="next-step-label">So What</div>
            <div class="next-step-title">마케팅 포인트</div>
        </div>
        
        <div class="marketing-content">
            <div class="marketing-headline">
                할랄·규제준수로 신뢰를 쌓고,<br>
                현지화된 옴니채널로 <span class="quoted-text">'합리적 프리미엄'</span>을 만든다.
            </div>
            
            <div class="marketing-paragraph">
                인증과 품질 중심의 컴플라이언스 마케팅을 전면에 둡니다. 할랄 인증 로드맵과 제조·품질 관리 과정을 투명하게 공개하고, 약사/병원 대상 교육·안전성 모니터링을 병행해 <span class="quoted-text">"안심하고 선택할 수 있는 브랜드"</span> 이미지를 강화합니다.
            </div>
            
            <div class="marketing-paragraph">
                젊은 층은 <span class="bold-text">온라인 약국·헬스케어 앱 제휴(쿠폰/구독형 비타민)</span>로, 중·장년층은 오프라인 약국 프로모션과 약사 추천으로 공략합니다. 의사·약사 KOL 콘텐츠, 앱→오프라인 연계(O2O) 혜택, CRM 기반 개인화 메시지로 재구매 전환을 높입니다.
            </div>
        </div>
    </div>
</body>
</html>
"""
        
        return html_content
    
    def create_pdf_from_html(self, html_content, output_path):
        """HTML을 PDF로 변환"""
        try:
            font_config = FontConfiguration()
            
            HTML(string=html_content).write_pdf(
                output_path,
                font_config=font_config,
                stylesheets=[CSS(string="""
                    @page {
                        size: A4;
                        margin: 0;
                    }
                    @page:first {
                        size: A4;
                        margin: 0;
                    }
                    @page:last {
                        size: A4;
                        margin: 0;
                    }
                    body {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        margin: 0;
                        padding: 0;
                    }
                    .page-1 {
                        width: 100%;
                        height: 100vh;
                        margin: 0;
                        padding: 0;
                        box-sizing: border-box;
                        page-break-after: always;
                    }
                    .page-2 {
                        width: 100%;
                        height: 100vh;
                        margin: 0;
                        padding: 0;
                        box-sizing: border-box;
                        page-break-before: always;
                    }
                    .categories-section {
                        display: block !important;
                    }
                    .category {
                        width: 100% !important;
                        margin-bottom: 20px !important;
                    }
                    .page-2-company-name {
                        display: none !important;
                    }
                    .page-2-header {
                        padding-top: 20px !important;
                    }
                    .marketing-box {
                        page-break-before: always !important;
                        margin-top: 50px !important;
                    }
                    .marketing-content {
                        margin-top: 30px !important;
                    }
                """)]
            )
            
            return output_path
            
        except Exception as e:
            return None

def generate_combined_insights():
    """통합 비즈니스 인사이트 생성 - 출력 없이 파일 경로만 반환"""
    generator = CombinedBusinessInsights()
    articles = generator.get_sample_articles()
    
    # HTML 생성
    html_content = generator.create_combined_html(articles)
    
    # HTML 파일 저장
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    html_path = f"/Users/withyou/studywithyou/해커톤/combined_insights_{timestamp}.html"
    with open(html_path, 'w', encoding='utf-8') as f:
        f.write(html_content)
    
    # PDF 생성
    pdf_path = f"/Users/withyou/studywithyou/해커톤/combined_insights_{timestamp}.pdf"
    result = generator.create_pdf_from_html(html_content, pdf_path)
    
    return result if result else None

def main():
    """메인 함수"""
    result = generate_combined_insights()
    return result

if __name__ == "__main__":
    result = main()
    if result:
        print(result)  # PDF 파일 경로만 출력
    else:
        print("PDF 생성 실패")

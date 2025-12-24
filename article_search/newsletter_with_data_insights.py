#!/usr/bin/env python3
"""
뉴스레터 HTML 생성기 - 데이터 인사이트 포함
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
from openai import OpenAI
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import warnings
warnings.filterwarnings('ignore')

# 한글 폰트 설정
plt.rcParams['font.family'] = 'AppleGothic'
plt.rcParams['axes.unicode_minus'] = False

class NewsletterWithDataInsights:
    def __init__(self):
        """뉴스레터 HTML 생성기 초기화"""
        import os
        self.openai_api_key = os.getenv('OPENAI_API_KEY', '')
        self.client = OpenAI(api_key=self.openai_api_key)
    
    def analyze_section_data(self, articles_df, section_name):
        """섹션별 데이터 분석"""
        if articles_df.empty:
            return "분석할 데이터가 없습니다."
        
        # 기본 통계
        total_articles = len(articles_df)
        
        # 날짜별 분석 (이번달 데이터만)
        articles_df['publish_date'] = pd.to_datetime(articles_df['publish_date'])
        # 이번달 날짜 범위 계산
        now = datetime.now()
        start_of_month = now.replace(day=1)
        end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        date_range = f"{start_of_month.strftime('%Y-%m-%d')} ~ {end_of_month.strftime('%Y-%m-%d')}"
        
        # 콘텐츠 길이 분석
        avg_content_length = articles_df['content'].str.len().mean()
        avg_title_length = articles_df['title_ko'].str.len().mean()
        
        # 키워드 분석 (제목에서 추출)
        all_titles = ' '.join(articles_df['title_ko'].fillna(''))
        keywords = self.extract_top_keywords(all_titles, 5)
        
        # 페이지별 분석
        page_counts = articles_df['pagename'].value_counts().head(5)
        
        # 데이터 인사이트 생성
        insights = f"""
        <div class="data-insights">
            <h3>📊 데이터 인사이트</h3>
            <div class="insight-grid">
                <div class="insight-item">
                    <div class="insight-label">총 기사 수</div>
                    <div class="insight-value">{total_articles}개</div>
                </div>
                <div class="insight-item">
                    <div class="insight-label">분석 기간</div>
                    <div class="insight-value">{date_range}</div>
                </div>
                <div class="insight-item">
                    <div class="insight-label">평균 기사 길이</div>
                    <div class="insight-value">{avg_content_length:.0f}자</div>
                </div>
            </div>
            
            <div class="keywords-section">
                <h4>🔍 주요 키워드</h4>
                <div class="keywords-list">
                    {', '.join([f'<span class="keyword">{kw}</span>' for kw in keywords])}
                </div>
            </div>
            
            <div class="sources-section">
                <h4>📰 주요 소스</h4>
                <div class="sources-list">
                    {self.format_sources(page_counts)}
                </div>
            </div>
        </div>
        """
        
        return insights
    
    def extract_top_keywords(self, text, top_n=10):
        """상위 키워드 추출 (조사, 특수문자 제거)"""
        import re
        
        # 조사와 특수문자 제거
        text = re.sub(r'[^\w\s]', ' ', text)  # 특수문자 제거
        text = re.sub(r'\s+', ' ', text)  # 연속 공백 제거
        
        # 한국어 조사 제거
        korean_particles = ['은', '는', '이', '가', '을', '를', '의', '에', '에서', '로', '으로', '와', '과', '도', '만', '부터', '까지', '처럼', '같이', '보다', '에게', '한테', '께', '더', '가장', '제일', '많이', '조금', '아주', '매우', '정말', '진짜', '완전', '너무', '그', '이', '저', '그런', '이런', '저런', '그때', '이때', '저때', '그곳', '이곳', '저곳']
        
        words = text.split()
        # 조사 제거 및 2글자 이상의 단어만 추출
        filtered_words = []
        for word in words:
            # 조사 제거
            for particle in korean_particles:
                word = word.replace(particle, '')
            # 2글자 이상이고 의미있는 단어만 추출
            if len(word) >= 2 and word.strip():
                filtered_words.append(word.strip())
        
        # 빈도수 계산
        word_counts = Counter(filtered_words)
        return [word for word, count in word_counts.most_common(top_n)]
    
    def format_sources(self, page_counts):
        """소스 포맷팅"""
        sources_html = ""
        for page, count in page_counts.items():
            sources_html += f'<div class="source-item"><span class="source-name">{page}</span><span class="source-count">{count}개</span></div>'
        return sources_html
    
    def generate_summary_with_gpt(self, articles_df, section_name, period_type):
        """GPT를 사용한 요약 생성"""
        try:
            # 모든 기사 내용을 결합
            all_contents = []
            for _, article in articles_df.iterrows():
                content = article.get('content', '')
                if content and len(str(content)) > 50:
                    all_contents.append(str(content)[:1000])  # 각 기사당 1000자로 제한
            
            if not all_contents:
                return f"{section_name} 관련 기사가 없습니다."
            
            combined_text = "\n\n".join(all_contents)
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": f"당신은 {section_name} 분야의 최고 전문 분석가입니다. 주어진 모든 뉴스 기사 내용을 철저히 읽고 분석한 후, 핵심 내용만 2-3줄로 간결하게 요약해주세요. 번호나 불릿 포인트(1., 2., • 등)를 사용하지 말고, 연속된 자연스러운 문장으로 작성해주세요. 비즈니스 관점에서 중요한 포인트를 강조하고, 반드시 한글로 작성해주세요."
                    },
                    {
                        "role": "user",
                        "content": f"다음은 {section_name} 관련 뉴스 기사들입니다. 모든 내용을 읽고 주요 내용을 2-3줄로 간결하게 한글로 요약해주세요:\n\n{combined_text}"
                    }
                ],
                max_tokens=500,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"요약 생성 중 오류: {e}")
            return f"{section_name} 관련 기사 요약을 생성하는 중 오류가 발생했습니다."
    
    def generate_article_summary(self, content, section_name):
        """개별 기사 요약 생성"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": f"당신은 {section_name} 분야의 전문 분석가입니다. 주어진 뉴스 기사 내용을 읽고 2-3줄로 간결하게 한글로 요약해주세요. 핵심 내용만 포함하고, 비즈니스 관점에서 중요한 포인트를 강조해주세요."
                    },
                    {
                        "role": "user",
                        "content": f"다음 뉴스 기사 내용을 2-3줄로 한글로 요약해주세요:\n\n{content}"
                    }
                ],
                max_tokens=300,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"기사 요약 생성 중 오류: {e}")
            return "기사 요약을 생성하는 중 오류가 발생했습니다."
    
    def generate_business_insights(self, articles_df, section_name):
        """비즈니스 인사이트 생성"""
        if articles_df.empty:
            return "분석할 수 있는 데이터가 없습니다."
        
        # 모든 기사 내용을 합쳐서 분석용 텍스트 생성
        all_contents = []
        for _, article in articles_df.head(5).iterrows():  # 최대 5개 기사만 사용
            content = article.get('content', '')
            if content and len(str(content)) > 50:
                all_contents.append(str(content)[:1000])  # 각 기사당 1000자로 제한
        
        if not all_contents:
            return "분석할 수 있는 내용이 없습니다."
        
        combined_text = "\n\n".join(all_contents)
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system", 
                        "content": f"당신은 {section_name} 분야의 비즈니스 전략 분석가입니다. 주어진 뉴스 기사들을 바탕으로 다음과 같은 분석을 제공해주세요:\n\n1. So What 분석: 이 뉴스들이 비즈니스에 어떤 의미인지\n2. 기회/위협: 주는 기회와 위협 요소\n3. 액션 포인트: 취해야 할 구체적인 행동\n\n각 항목을 2-3줄로 간결하게 한글로 작성해주세요. HTML 태그를 사용해서 구조화해주세요. ** 기호는 사용하지 말고 <strong> 태그를 사용해주세요. ```html 같은 코드 블록은 사용하지 말고 순수한 HTML 태그만 사용해주세요. 각 섹션은 <h2> 태그로 제목을 만들고, 내용은 <p> 태그로 작성해주세요. 기회/위협 섹션에서는 기회와 위협을 각각 별도의 <p> 태그로 작성해주세요. 각 섹션 사이에는 반드시 줄바꿈을 넣어주세요."
                    },
                    {
                        "role": "user",
                        "content": f"다음은 {section_name} 관련 뉴스 기사들입니다. 비즈니스 관점에서 분석해주세요:\n\n{combined_text}"
                    }
                ],
                max_tokens=800,
                temperature=0.3
            )
            
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"비즈니스 인사이트 생성 중 오류: {e}")
            return f"{section_name} 분야의 비즈니스 인사이트를 생성하는 중 오류가 발생했습니다."
    
    def create_newsletter_html(self, articles_df, section_name, period_type):
        """뉴스레터 HTML 생성 (데이터 인사이트 포함)"""
        if articles_df.empty:
            return self.create_empty_newsletter_html(section_name, period_type)
        
        # 전체 기사 요약 생성
        main_summary = self.generate_summary_with_gpt(articles_df, section_name, period_type)
        
        # 비즈니스 인사이트 생성
        business_insights = self.generate_business_insights(articles_df, section_name)
        
        # 데이터 인사이트 생성
        data_insights = self.analyze_section_data(articles_df, section_name)
        
        # HTML 생성
        html_content = f"""
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{section_name} {period_type} 뉴스레터</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            margin: 0;
            padding: 0;
            background-color: white;
        }}
        
        .container {{
            display: flex;
            min-height: 100vh;
        }}
        
        .sidebar {{
            width: 8px;
            background-color: #FF6B35;
        }}
        
        .main-content {{
            flex: 1;
            padding: 40px;
            max-width: 1000px;
        }}
        
        .company-name {{
            font-size: 16px;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 5px;
        }}
        
        .subtitle {{
            font-size: 14px;
            color: #666;
            margin-bottom: 30px;
        }}
        
        .main-title {{
            font-size: 36px;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 20px;
            position: relative;
        }}
        
        .title-line {{
            position: absolute;
            top: 50%;
            right: 0;
            width: 100px;
            height: 3px;
            background-color: #FF6B35;
            transform: translateY(-50%);
        }}
        
        .summary-box {{
            background-color: #1e3a8a;
            color: white;
            padding: 30px;
            border-radius: 8px;
            margin: 30px 0;
        }}
        
        .summary-title {{
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 15px;
        }}
        
        .summary-content {{
            font-size: 16px;
            line-height: 1.6;
        }}
        
        .section-title {{
            font-size: 20px;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 20px;
            display: flex;
            align-items: center;
        }}
        
        .section-bullet {{
            width: 8px;
            height: 8px;
            background-color: #1e3a8a;
            border-radius: 50%;
            margin-right: 10px;
        }}
        
        .next-step-container {{
            margin: 30px 0;
            text-align: center;
        }}
        
        .next-step-label {{
            font-size: 14px;
            color: #666;
            margin-bottom: 10px;
        }}
        
        .next-step-box {{
            display: inline-block;
            background-color: #1e3a8a;
            color: white;
            padding: 10px 20px;
            border-radius: 20px;
            font-weight: bold;
        }}
        
        .insights-section {{
            margin: 30px 0;
        }}
        
        .insights-content {{
            background-color: #f8f9fa;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #1e3a8a;
            font-size: 14px;
            line-height: 1.8;
            color: #333;
        }}
        
        .insights-content strong {{
            color: #1e3a8a;
            font-weight: bold;
            font-size: 15px;
        }}
        
        .insights-content h2 {{
            color: #1e3a8a;
            font-size: 16px;
            font-weight: bold;
            margin: 15px 0 8px 0;
            padding-bottom: 5px;
            border-bottom: 2px solid #e5e7eb;
        }}
        
        .insights-content h2:first-child {{
            margin-top: 0;
        }}
        
        .insights-content p {{
            margin: 8px 0;
            padding-left: 10px;
        }}
        
        /* 데이터 인사이트 스타일 */
        .data-insights {{
            background-color: #f0f8ff;
            padding: 20px;
            border-radius: 8px;
            border: 2px solid #1e3a8a;
            margin: 30px 0;
        }}
        
        .data-insights h3 {{
            color: #1e3a8a;
            font-size: 18px;
            margin-bottom: 15px;
        }}
        
        .insight-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }}
        
        .insight-item {{
            background-color: white;
            padding: 15px;
            border-radius: 6px;
            text-align: center;
            border: 1px solid #e5e7eb;
        }}
        
        .insight-label {{
            font-size: 12px;
            color: #666;
            margin-bottom: 5px;
        }}
        
        .insight-value {{
            font-size: 18px;
            font-weight: bold;
            color: #1e3a8a;
        }}
        
        .keywords-section, .sources-section {{
            margin: 15px 0;
        }}
        
        .keywords-section h4, .sources-section h4 {{
            color: #1e3a8a;
            font-size: 14px;
            margin-bottom: 10px;
        }}
        
        .keywords-list {{
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }}
        
        .keyword {{
            background-color: #1e3a8a;
            color: white;
            padding: 4px 8px;
            border-radius: 12px;
            font-size: 12px;
        }}
        
        .sources-list {{
            display: flex;
            flex-direction: column;
            gap: 5px;
        }}
        
        .source-item {{
            display: flex;
            justify-content: space-between;
            background-color: white;
            padding: 8px 12px;
            border-radius: 4px;
            border: 1px solid #e5e7eb;
        }}
        
        .source-name {{
            font-size: 12px;
            color: #333;
        }}
        
        .source-count {{
            font-size: 12px;
            color: #1e3a8a;
            font-weight: bold;
        }}
        
        .footer {{
            height: 4px;
            background-color: #1e3a8a;
            margin-top: 50px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="sidebar"></div>
        <div class="main-content">
            <div class="company-name">DAEWOONGS COMPANY</div>
            <div class="subtitle">인도네시아 비즈니스 인사이트</div>
            
            <div class="main-title">
                <div class="title-line"></div>
                THIS WEEK's ISSUE
            </div>
            
            <div class="summary-box">
                <div class="summary-title">주요 기사 요약</div>
                <div class="summary-content">{main_summary}</div>
            </div>
            
            
            <div class="next-step-container">
                <div class="next-step-label">NEXT STEP</div>
                <div class="next-step-box">데이터 인사이트</div>
            </div>
            
            <div class="insights-section">
                <div class="section-title">
                    <div class="section-bullet"></div>
                    비즈니스 인사이트
                </div>
                <div class="insights-content">
                    {business_insights}
                </div>
            </div>
            
            {data_insights}
            
        </div>
    </div>
    
    <div class="footer"></div>
</body>
</html>
"""
        
        return html_content
    
    def create_empty_newsletter_html(self, section_name, period_type):
        """빈 뉴스레터 HTML 생성"""
        now = datetime.now()
        if period_type == 'weekly':
            period_info = f"{now.strftime('%Y년 %m월 %d일')} 기준 주간"
        else:
            period_info = f"{now.strftime('%Y년 %m월')} 월간"
        
        return f"""
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{section_name} {period_type} 뉴스레터</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            margin: 0;
            padding: 0;
            background-color: white;
        }}
        .container {{
            display: flex;
            min-height: 100vh;
        }}
        .sidebar {{
            width: 8px;
            background-color: #FF6B35;
        }}
        .main-content {{
            flex: 1;
            padding: 40px;
            max-width: 1000px;
        }}
        .company-name {{
            font-size: 16px;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 5px;
        }}
        .subtitle {{
            font-size: 14px;
            color: #666;
            margin-bottom: 30px;
        }}
        .main-title {{
            font-size: 36px;
            font-weight: bold;
            color: #1e3a8a;
            margin-bottom: 20px;
        }}
        .empty-message {{
            text-align: center;
            padding: 50px;
            color: #666;
            font-size: 18px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="sidebar"></div>
        <div class="main-content">
            <div class="company-name">DAEWOONGS COMPANY</div>
            <div class="subtitle">인도네시아 비즈니스 인사이트</div>
            <div class="main-title">{period_type} {section_name} 뉴스레터</div>
            <div class="empty-message">
                {period_info} {section_name} 관련 기사가 없습니다.
            </div>
        </div>
    </div>
</body>
</html>
"""


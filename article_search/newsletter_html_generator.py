#!/usr/bin/env python3
"""
뉴스레터 HTML 생성기 - 섹션별 뉴스레터용
"""

import pandas as pd
from datetime import datetime, timedelta
import os
from openai import OpenAI

class NewsletterHTMLGenerator:
    def __init__(self):
        """뉴스레터 HTML 생성기 초기화"""
        import os
        self.openai_api_key = os.getenv('OPENAI_API_KEY', '')
        self.client = OpenAI(api_key=self.openai_api_key)
    
    def load_articles_data(self, csv_path):
        """CSV 파일에서 기사 데이터 로드"""
        try:
            df = pd.read_csv(csv_path)
            return df
        except Exception as e:
            print(f"데이터 로딩 중 오류가 발생했습니다: {e}")
            return pd.DataFrame()

    def filter_articles_by_section_and_period(self, df, section_number, period_type):
        """섹션과 기간에 따라 기사 필터링"""
        if df.empty:
            return pd.DataFrame()
        
        # 섹션 필터링 (section 컬럼에 해당 번호가 포함된 경우)
        section_filter = df['section'].astype(str).str.contains(str(section_number), na=False)
        filtered_df = df[section_filter].copy()
        
        if filtered_df.empty:
            return pd.DataFrame()
        
        # 날짜 컬럼을 datetime으로 변환
        filtered_df['publish_date'] = pd.to_datetime(filtered_df['publish_date'], errors='coerce')
        
        # 현재 날짜 기준으로 기간 필터링
        now = datetime.now()
        
        if period_type == 'weekly':
            # 이번 주 (월요일부터 일요일까지) - 더 넓은 범위로 설정
            start_of_week = now - timedelta(days=now.weekday() + 7)  # 지난 주부터
            end_of_week = now + timedelta(days=7)  # 다음 주까지
            date_filter = (filtered_df['publish_date'] >= start_of_week) & (filtered_df['publish_date'] <= end_of_week)
        else:  # monthly
            # 이번 달
            start_of_month = now.replace(day=1)
            if now.month == 12:
                end_of_month = now.replace(year=now.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                end_of_month = now.replace(month=now.month + 1, day=1) - timedelta(days=1)
            date_filter = (filtered_df['publish_date'] >= start_of_month) & (filtered_df['publish_date'] <= end_of_month)
        
        return filtered_df[date_filter]

    def generate_summary_with_gpt(self, articles_df, section_name, period_type):
        """GPT API를 사용해서 기사들을 요약"""
        if articles_df.empty:
            return "해당 기간의 뉴스가 없습니다."
        
        # 모든 기사의 content를 합쳐서 요약용 텍스트 생성
        all_contents = []
        for _, article in articles_df.iterrows():  # 모든 기사 사용
            content = article.get('content', '')
            if content and len(str(content)) > 50:  # 의미있는 내용만
                all_contents.append(str(content))  # 전체 내용 사용
        
        if not all_contents:
            return "요약할 수 있는 내용이 없습니다."
        
        combined_text = "\n\n".join(all_contents)
        
        try:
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
            
            summary = response.choices[0].message.content.strip()
            return summary
            
        except Exception as e:
            print(f"GPT API 요약 생성 중 오류: {e}")
            # GPT API 실패 시 첫 번째 기사 내용의 일부 사용
            first_article = articles_df.iloc[0]
            content = first_article.get('content', '')
            return content[:200] + "..." if len(str(content)) > 200 else content

    def generate_article_summary(self, content, section_name):
        """개별 기사 요약 생성"""
        if not content or len(str(content)) < 50:
            return "요약할 수 있는 내용이 없습니다."
        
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
            
            summary = response.choices[0].message.content.strip()
            return summary
            
        except Exception as e:
            print(f"개별 기사 요약 생성 중 오류: {e}")
            # GPT API 실패 시 원본 내용의 일부 사용
            return content[:150] + "..." if len(str(content)) > 150 else content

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
            
            insights = response.choices[0].message.content.strip()
            return insights
            
        except Exception as e:
            print(f"비즈니스 인사이트 생성 중 오류: {e}")
            return "인사이트 생성 중 오류가 발생했습니다."

    def create_newsletter_html(self, articles_df, section_name, period_type):
        """뉴스레터 HTML 생성"""
        if articles_df.empty:
            return self.create_empty_newsletter_html(section_name, period_type)
        
        # 기간 정보
        now = datetime.now()
        if period_type == 'weekly':
            period_info = f"{now.strftime('%Y년 %m월 %d일')} 기준 주간"
        else:
            period_info = f"{now.strftime('%Y년 %m월')} 월간"
        
        # GPT API를 사용해서 주요 기사 요약 생성
        main_summary = self.generate_summary_with_gpt(articles_df, section_name, period_type)
        
        # 비즈니스 인사이트 생성
        business_insights = self.generate_business_insights(articles_df, section_name)
        
        # HTML 헤더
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
            top: -10px;
            left: -20px;
            width: 100px;
            height: 3px;
            background-color: #FF6B35;
        }}
        
        .summary-box {{
            background-color: #1e3a8a;
            color: white;
            padding: 30px;
            margin: 30px 0;
            border-radius: 8px;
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
        
        .content-section {{
            margin: 30px 0;
        }}
        
        .section-title {{
            font-size: 18px;
            font-weight: bold;
            color: #333;
            margin-bottom: 15px;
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
        
        .article-list {{
            list-style: none;
            padding: 0;
            margin: 0;
        }}
        
        .article-item {{
            display: flex;
            align-items: flex-start;
            margin-bottom: 15px;
            padding: 15px;
            background-color: #f8f9fa;
            border-radius: 6px;
            transition: background-color 0.2s ease;
        }}
        
        .article-item:hover {{
            background-color: #e9ecef;
        }}
        
        .article-bullet {{
            width: 6px;
            height: 6px;
            background-color: #1e3a8a;
            border-radius: 50%;
            margin-right: 15px;
            margin-top: 8px;
            flex-shrink: 0;
        }}
        
        .article-content {{
            flex: 1;
            font-size: 14px;
            color: #666;
            line-height: 1.5;
        }}
        
        .next-step-container {{
            margin: 40px 0;
        }}
        
        .next-step-label {{
            font-size: 12px;
            color: #999;
            margin-bottom: 5px;
        }}
        
        .next-step-box {{
            background-color: #1e3a8a;
            color: white;
            padding: 20px;
            border-radius: 6px;
            font-weight: bold;
            font-size: 16px;
        }}
        
        .market-section {{
            margin: 30px 0;
        }}
        
        .market-item {{
            display: flex;
            align-items: flex-start;
            margin-bottom: 12px;
            padding: 10px 0;
        }}
        
        .market-bullet {{
            width: 6px;
            height: 6px;
            background-color: #1e3a8a;
            border-radius: 50%;
            margin-right: 15px;
            margin-top: 8px;
            flex-shrink: 0;
        }}
        
        .market-text {{
            flex: 1;
            font-size: 14px;
            color: #666;
            line-height: 1.5;
        }}
        
        .footer {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            width: 20px;
            height: 20px;
            background-color: #1e3a8a;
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
        
        .insights-content h3 {{
            color: #1e3a8a;
            font-size: 16px;
            font-weight: bold;
            margin: 15px 0 8px 0;
            padding-bottom: 5px;
            border-bottom: 2px solid #e5e7eb;
        }}
        
        .insights-content h3:first-child {{
            margin-top: 0;
        }}
        
        .insights-content p {{
            margin: 8px 0;
            padding-left: 10px;
        }}
        
        .insights-content ul {{
            margin: 8px 0;
            padding-left: 20px;
        }}
        
        .insights-content li {{
            margin: 5px 0;
        }}
        
        .insights-content strong {{
            color: #1e3a8a;
            font-weight: bold;
            font-size: 15px;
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
                {period_type} {section_name} ISSUE
            </div>
            
            <div class="summary-box">
                <div class="summary-title">주요 기사 요약</div>
                <div class="summary-content">{main_summary}</div>
            </div>
            
            <div class="content-section">
                <div class="section-title">
                    <div class="section-bullet"></div>
                    내용 정리
                </div>
                <ul class="article-list">
"""
        
        # 기사 목록 생성 (최대 8개)
        for idx, (_, article) in enumerate(articles_df.head(8).iterrows(), 1):
            title = article.get('title_ko', article.get('title_in', '제목 없음'))
            content = article.get('content', '')
            url = article.get('url', '')
            
            # 각 기사별로 GPT 요약 생성
            article_summary = self.generate_article_summary(content, section_name)
            
            html_content += f"""
                    <li class="article-item">
                        <div class="article-bullet"></div>
                        <div class="article-content">
                            <strong>{title}</strong><br>
                            {article_summary}
                        </div>
                    </li>
"""
        
        html_content += f"""
                </ul>
            </div>
            
            <div class="next-step-container">
                <div class="next-step-label">NEXT STEP</div>
                <div class="next-step-box">데이터 인사이트</div>
            </div>
            
            <div class="insights-section">
                <div class="section-title">
                    <div class="section-bullet"></div>
                </div>
                <div class="insights-content">
                    {business_insights}
                </div>
            </div>
            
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
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f8f9fa;
        }}
        
        .newsletter-container {{
            background-color: white;
            border-radius: 12px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        
        .newsletter-header {{
            background: linear-gradient(135deg, #FF6B35, #FF8C42);
            color: white;
            padding: 40px 30px;
            text-align: center;
        }}
        
        .newsletter-title {{
            font-size: 32px;
            font-weight: bold;
            margin-bottom: 10px;
        }}
        
        .newsletter-subtitle {{
            font-size: 18px;
            opacity: 0.9;
        }}
        
        .newsletter-period {{
            font-size: 16px;
            margin-top: 10px;
            opacity: 0.8;
        }}
        
        .empty-content {{
            padding: 60px 30px;
            text-align: center;
            color: #666;
        }}
        
        .empty-icon {{
            font-size: 48px;
            margin-bottom: 20px;
        }}
        
        .empty-message {{
            font-size: 18px;
            margin-bottom: 10px;
        }}
        
        .empty-submessage {{
            font-size: 14px;
            color: #999;
        }}
    </style>
</head>
<body>
    <div class="newsletter-container">
        <div class="newsletter-header">
            <div class="newsletter-title">{period_type} {section_name} 뉴스레터</div>
            <div class="newsletter-subtitle">전문적인 뉴스 분석과 인사이트</div>
            <div class="newsletter-period">{period_info}</div>
        </div>
        
        <div class="empty-content">
            <div class="empty-icon">📰</div>
            <div class="empty-message">해당 기간의 뉴스가 없습니다</div>
            <div class="empty-submessage">다른 기간을 선택해보세요</div>
        </div>
    </div>
</body>
</html>
"""
    
    def generate_newsletter(self, csv_path, section_number, section_name, period_type, output_dir="newsletters"):
        """뉴스레터 생성 및 HTML 파일 저장"""
        # 출력 디렉토리 생성
        os.makedirs(output_dir, exist_ok=True)
        
        # 데이터 로드
        articles_df = self.load_articles_data(csv_path)
        
        if articles_df.empty:
            print("데이터를 로드할 수 없습니다.")
            return None
        
        # 필터링
        filtered_articles = self.filter_articles_by_section_and_period(articles_df, section_number, period_type)
        
        # HTML 생성
        html_content = self.create_newsletter_html(filtered_articles, section_name, period_type)
        
        # 파일명 생성
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{section_name.replace('/', '_')}_{period_type}_{timestamp}.html"
        filepath = os.path.join(output_dir, filename)
        
        # HTML 파일 저장
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"뉴스레터가 생성되었습니다: {filepath}")
        print(f"필터링된 기사 수: {len(filtered_articles)}")
        
        return filepath

# 사용 예시
if __name__ == "__main__":
    generator = NewsletterHTMLGenerator()
    
    # CSV 파일 경로
    csv_path = "/Users/withyou/studywithyou/해커톤/embedding/final_articles.csv"
    
    # 각 섹션별 뉴스레터 생성
    sections = [
        (2, "정치/사회"),
        (4, "헬스케어/제약"), 
        (3, "경제/산업"),
        (5, "경쟁사/산업_동향")
    ]
    
    for section_number, section_name in sections:
        print(f"\n=== {section_name} 뉴스레터 생성 ===")
        
        # 주간 뉴스레터
        generator.generate_newsletter(csv_path, section_number, section_name, "weekly")
        
        # 월간 뉴스레터  
        generator.generate_newsletter(csv_path, section_number, section_name, "monthly")

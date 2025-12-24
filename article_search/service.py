import streamlit as st
import base64
import os
import pandas as pd
import sys

from api_list import load_data, get_summary, search_articles, get_recent_articles, get_articles_by_section, run_crew_for_question
from combined_business_insights import CombinedBusinessInsights
from newsletter_with_data_insights import NewsletterWithDataInsights


# 페이지 설정
st.set_page_config(
    page_title="서비스 선택",
    page_icon="📰",
    layout="wide"
)

# 세션 상태 초기화
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'main'

def load_css(file_path='styles.css'):
    with open(file_path, 'r', encoding='utf-8') as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

load_css('style.css')

df = load_data()

# ------------------------
# 페이지 렌더링
# ------------------------


# 메인 페이지
if st.session_state.current_page == 'main':
    st.markdown('<div class="home-main-container">', unsafe_allow_html=True)

    st.markdown('<h1 class="home-main-title">어떤 서비스를<br>이용하시겠어요?</h1>', unsafe_allow_html=True)

    # 서비스 1 박스
    st.markdown("""
    <div class="home-service-box-1">
        <div class="home-service-title-1">1초만에 만드는 한 달 뉴스레터</div>
        <div class="home-service-description">
            최근 한 달간의 뉴스 데이터를 요약한 뉴스레터를 제공해요.<br>
            웹으로 먼저 확인한 뒤, 버튼을 눌러 PDF를 다운로드할 수 있어요.
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("→ 뉴스레터 이동하기", key="service1"):
        st.session_state.current_page = 'service1'
        st.rerun()

    # 서비스 2 박스
    st.markdown("""
    <div class="home-service-box-2">
        <div class="home-service-title-2">RupaLens</div>
        <div class="home-service-description-2">
            섹션별 월간/주간 뉴스레터를 제공해요.<br>
            자유로운 검색과 개별 기사 요약을 제공해요.<br>
            궁금한 걸 직접 물어볼 수 있는 챗봇을 제공해요.
        </div>
    </div>
    """, unsafe_allow_html=True)

    if st.button("→ RupaLens 이동하기", key="service2"):
        st.session_state.current_page = 'service2'
        st.rerun()

# 뉴스레터 페이지
elif st.session_state.current_page == 'service1':
    st.markdown('<div class="news-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_to_main"):
        st.session_state.current_page = 'main'
        st.rerun()

    st.markdown('<h1 class="news-page-title">뉴스레터</h1>', unsafe_allow_html=True)

    st.markdown("""
    <div class="news-description-text">
        최근 한 달간의 뉴스 데이터를 요약한 뉴스레터를 제공해요.<br>
        웹으로 먼저 확인한 뒤, 버튼을 눌러 PDF를 다운로드할 수 있어요.
    </div>
    """, unsafe_allow_html=True)

    # 뉴스레터 HTML 생성 및 표시
    if 'newsletter_html' not in st.session_state:
        with st.spinner('뉴스레터를 생성하고 있습니다...'):
            try:
                # CombinedBusinessInsights 인스턴스 생성
                insights_generator = CombinedBusinessInsights()
                
                # 샘플 기사 데이터 가져오기
                articles = insights_generator.get_sample_articles()
                
                # HTML 생성
                newsletter_html = insights_generator.create_combined_html(articles)
                st.session_state.newsletter_html = newsletter_html
                
                # PDF 생성
                pdf_path = "newsletter.pdf"
                insights_generator.create_pdf_from_html(newsletter_html, pdf_path)
                st.session_state.pdf_path = pdf_path
                
            except Exception as e:
                st.error(f"뉴스레터 생성 중 오류가 발생했습니다: {str(e)}")
                st.session_state.newsletter_html = "<div>뉴스레터 생성 중 오류가 발생했습니다.</div>"
                st.session_state.pdf_path = None

    # HTML 표시
    if st.session_state.newsletter_html:
        st.components.v1.html(st.session_state.newsletter_html, height=800, scrolling=True)

    # PDF 다운로드 버튼
    if st.session_state.get('pdf_path') and os.path.exists(st.session_state.pdf_path):
        with open(st.session_state.pdf_path, "rb") as pdf_file:
            pdf_data = pdf_file.read()
            st.download_button(
                label="PDF로 다운로드하기",
                data=pdf_data,
                file_name="newsletter.pdf",
                mime="application/pdf",
                key="pdf_download"
            )
    else:
        st.markdown("""
        <button class="news-download-button" onclick="alert('PDF 생성 중 오류가 발생했습니다.')">
            PDF로 다운로드하기
        </button>
        """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

# 검색 1차 페이지
elif st.session_state.current_page == 'service2':
    st.markdown('<div class="search-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_to_main2"):
        st.session_state.current_page = 'main'
        st.rerun()

    st.markdown('<h1 class="search-page-title">RupaLens</h1>', unsafe_allow_html=True)
    st.markdown('<div class="search-description-text">자유로운 검색과 개별 기사 요약을 제공해요.</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([4, 1], gap="small")
    with col1:
        search_input = st.text_input("검색어", placeholder="검색어를 입력하세요...", label_visibility="collapsed")
    with col2:
        if st.button("검색", use_container_width=True):
            st.session_state.current_page = 'search-result'  

    st.markdown('<div class="search-newsletter-description">섹션별 월간/주간 뉴스레터를 제공해요.</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="search-headline-box">
        <div class="search-headline-text">이번 주 헤드라인</div>
    </div>
    """, unsafe_allow_html=True)
    
    # 이번 주 헤드라인 버튼
    if st.button("", key="btn_headline", help="이번 주 헤드라인"):
        st.session_state.current_page = 'headline_newsletter'
        st.rerun()

    st.markdown("""
    <div class="search-category-grid">
        <div class="search-category-box"><div class="search-category-number">1</div><div class="search-category-text">정치/사회</div></div>
        <div class="search-category-box"><div class="search-category-number">2</div><div class="search-category-text">헬스케어/제약</div></div>
        <div class="search-category-box"><div class="search-category-number">3</div><div class="search-category-text">경제/산업</div></div>
        <div class="search-category-box"><div class="search-category-number">4</div><div class="search-category-text">경쟁사/산업 동향</div></div>
    </div>
    """, unsafe_allow_html=True)
    
    # 작고 투명한 활성화 버튼들
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("", key="btn_politics", help="정치/사회 뉴스레터"):
            st.switch_page("pages/politics_society_newsletter.py")
    
    with col2:
        if st.button("", key="btn_healthcare", help="헬스케어/제약 뉴스레터"):
            st.switch_page("pages/healthcare_pharma_newsletter.py")
    
    with col3:
        if st.button("", key="btn_marketing", help="경제/산업 뉴스레터"):
            st.switch_page("pages/economy_industry_newsletter.py")
    
    with col4:
        if st.button("", key="btn_competitor", help="경쟁사/산업동향 뉴스레터"):
            st.switch_page("pages/competitor_industry_newsletter.py")

    if st.button("아송이에게 궁금한 거 물어보기", key="chatbot"):
        st.session_state.current_page = 'chatbot'
        st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)

    # 오른쪽 캐릭터와 말풍선
    def get_image_base64(image_path):
        with open(image_path, "rb") as image_file:
            return base64.b64encode(image_file.read()).decode()

    image_path = "asong.png"
    if os.path.exists(image_path):
        image_base64 = get_image_base64(image_path)
        st.markdown(f"""
        <div class="search-right-sidebar">
            <div class="search-speech-bubble">
                <div class="search-speech-text">우리에게 물어봐!</div>
            </div>
            <img src="data:image/png;base64,{image_base64}" class="search-character-image" alt="캐릭터">

        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown("""
        <div class="search-right-sidebar">
            <div class="search-speech-bubble">
                <div class="search-speech-text">우리에게 물어봐!</div>
            </div>
            <div style="width: 200px; height: 200px; background-color: #ccc; border-radius: 15px; display: flex; align-items: center; justify-content: center;">
                이미지 없음
            </div>
        </div>
        """, unsafe_allow_html=True)

elif st.session_state.current_page == 'chatbot':
    # 뒤로가기 버튼
    if st.button("←", key="chatbot_back_btn", help="뒤로가기"):
        st.session_state.current_page = 'service2'
        st.rerun()

    # 채팅 기록 초기화
    if 'chat_history' not in st.session_state:
        st.session_state.chat_history = []
    
    # 입력 상태 관리
    if 'chatbot_input_value' not in st.session_state:
        st.session_state.chatbot_input_value = ""

    # 챗봇 입력창 - 고정된 키 사용
    col1, col2 = st.columns([4, 1], gap="small")
    with col1:
        user_input = st.text_input(
            "메시지",
            key="chatbot_input_main",  # 고정된 키 사용
            value=st.session_state.chatbot_input_value,
            placeholder="메시지를 입력하세요...",
            label_visibility="collapsed"
        )
    with col2:
        if st.button("전송", key="chatbot_send_btn_main", use_container_width=True):
            if user_input.strip():  # 공백 제거 후 확인
                # 사용자 메시지 추가
                st.session_state.chat_history.append({"role": "user", "message": user_input.strip()})
                
                # 로딩 표시
                with st.spinner('답변을 생성하고 있습니다...'):
                    try:
                        # 함수 호출해서 답변 받기
                        bot_reply = run_crew_for_question(user_input.strip())
                        st.session_state.chat_history.append({"role": "bot", "message": bot_reply})
                    except Exception as e:
                        st.session_state.chat_history.append({"role": "bot", "message": f"오류가 발생했습니다: {str(e)}"})
                
                # 입력창 초기화
                st.session_state.chatbot_input_value = ""
                # 화면 새로고침
                st.rerun()
    
    # Enter 키로도 전송 가능하도록 (선택사항)
    if user_input != st.session_state.chatbot_input_value and user_input.strip():
        st.session_state.chatbot_input_value = user_input
    
    # 메시지 HTML 생성
    messages_html = ""
    for i, chat in enumerate(st.session_state.chat_history):
        if chat["role"] == "user":
            messages_html += f'<div class="message user-message">{chat["message"]}</div>'
        else:
            messages_html += f'<div class="message bot-message">{chat["message"]}</div>'
            if i < len(st.session_state.chat_history) - 1:  # 마지막이 아닌 경우만 구분선 추가
                messages_html += '<div class="message-divider"></div>'

    # 챗봇 UI (기존 style.css 적용)
    st.markdown(f"""
    <div class="chatbot-container">
        <div class="chatbot-title">아송이에게 물어봐!</div>
        <div class="chatbot-subtitle">
            자유롭게 궁금한 점을 물어봐주세요.<br>
            아르미와 송이가 내부 DB와 외부 웹사이트에서 검색 후 결과를 제공해요.
        </div>
        <div class="chat-messages">
            {messages_html}
        </div>
    </div>
    """, unsafe_allow_html=True)

# 검색 결과 페이지
elif st.session_state.current_page == 'search-result':
    st.markdown('<div class="search-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_to_service2"):
        st.session_state.current_page = 'service2'
        st.rerun()

    st.markdown('<h1 class="search-page-title">RupaLens</h1>', unsafe_allow_html=True)
    st.markdown('<div class="search-description-text">궁금한 키워드를 자유롭게 검색해보세요.</div>', unsafe_allow_html=True)

    col1, col2 = st.columns([4, 1], gap="small")
    with col1:
        search_input = st.text_input("검색어", value=st.session_state.get('search_query', ''), placeholder="검색어를 입력하세요...", label_visibility="collapsed")
    with col2:
        if st.button("검색", use_container_width=True):
            st.session_state.search_query = search_input
            st.session_state.current_page = 'search-result'
            st.rerun()

    # search_articles 호출
    if search_input:
        df_results = search_articles(search_input)
    else:
        df_results = pd.DataFrame()

    if df_results.empty:
        st.info("검색 결과가 없습니다.")
    else:
        for i, article in df_results.iterrows():
            col1, col2 = st.columns([9, 1])  # 9:1 비율로 컬럼 분할

            with col1:
                st.markdown(f"""
                <div class="search-article-box">
                    <div class="search-article-text">{article['title_ko']}</div>
                    <div class="search-article-text2">{article['publish_date']}</div>
                </div>
                """, unsafe_allow_html=True)

            with col2:
                st.write("")  # 상단 여백
                if st.button("", key=f"btn_{article['id']}", help="기사 상세보기"):
                    st.session_state.selected_article_id = article['id']
                    st.session_state.current_page = 'detail'
                    st.rerun()
                st.write("")  # 하단 여백

elif st.session_state.current_page == 'detail':
    # 선택된 기사 가져오기
    if 'selected_article_id' not in st.session_state or st.session_state.selected_article_id is None:
        st.error("선택된 기사가 없습니다.")
        st.stop()

    article = df[df['id'] == st.session_state.selected_article_id].iloc[0]

    # 뒤로가기 버튼
    if st.button("←", key="back_to_search"):
        st.session_state.current_page = 'search-result'
        st.rerun()
    
    # 제목
    st.markdown(f'<div class="detail-main-title">{article["title_ko"]}</div>', unsafe_allow_html=True)
    
    # 섹션 변환 (1~5 -> a~e)
    section_map = {1: 'TOP HEADLINE', 2: '정치/사회', 3: '경제/산업', 4: '헬스케어/제약', 5: '경쟁사/산업 동향', 6 :'마케팅', 7: '데이터 분석'}
    sections = [section_map.get(int(s), str(s)) for s in str(article['section']).split(',')]
    section_display = ", ".join(sections)
    st.markdown(f'<div class="detail-section-info">섹션 : {section_display}</div>', unsafe_allow_html=True)
    
    # 번역된 제목들
    st.markdown(f"""
    <div class="detail-translated-title-box">
        <div class="detail-translated-title">영어 제목 : {article['title_en']}</div>
        <div class="detail-translated-title">인도네시아어 제목: {article['title_in']}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # 주요 키워드
    summary = get_summary(article['content'])
    keywords_str = "".join([f'<button class="detail-keyword-button">{k}</button>' for k in summary['keywords']])
    
    st.markdown('<div class="detail-keywords-label">주요 키워드</div>', unsafe_allow_html=True)
    st.markdown(f"""
        <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
            {keywords_str}
        </div>
    """, unsafe_allow_html=True)
    
    st.markdown('<br>', unsafe_allow_html=True)
    
    # 원문 요약 (한글)
    st.markdown('<div class="detail-summary-title">원문 요약 (한글)</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="detail-summary-box">
        <div class="detail-summary-text">{summary['summary_ko']}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # 원문 요약 (영어)
    st.markdown('<div class="detail-summary-title">원문 요약 (영어)</div>', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="detail-summary-box">
        <div class="detail-summary-text">{summary['summary_en']}</div>
    </div>
    """, unsafe_allow_html=True)
    
    # 원문 보기 링크
    st.markdown(f"""
    <div class="detail-original-link">
        <a href="{article['url']}" class="detail-link-text">원문 보기: {article['url']}</a>
    </div>
    """, unsafe_allow_html=True)

# 이번 주 헤드라인 페이지
elif st.session_state.current_page == 'headline_newsletter':
    st.markdown('<div class="news-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_from_headline"):
        st.session_state.current_page = 'service2'
        st.rerun()

    st.markdown('<h1 class="news-page-title">이번 주 헤드라인</h1>', unsafe_allow_html=True)

    # 이번 주 헤드라인 HTML 생성 및 표시
    if 'headline_html' not in st.session_state:
        with st.spinner('이번 주 헤드라인을 생성하고 있습니다...'):
            try:
                # NewsletterWithDataInsights 인스턴스 생성
                generator = NewsletterWithDataInsights()
                
                # CSV 파일 읽기
                df = pd.read_csv('final_articles.csv')
                df['publish_date'] = pd.to_datetime(df['publish_date'])
                
                # 이번달 날짜 범위 계산
                from datetime import datetime, timedelta
                now = datetime.now()
                start_of_month = now.replace(day=1)
                end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                # 이번달 기사만 필터링
                this_month_df = df[(df['publish_date'] >= start_of_month) & (df['publish_date'] <= end_of_month)]
                
                # HTML 생성
                headline_html = generator.create_newsletter_html(this_month_df, '이번주 헤드라인', '주간')
                st.session_state.headline_html = headline_html
                
            except Exception as e:
                st.error(f"이번 주 헤드라인 생성 중 오류가 발생했습니다: {str(e)}")
                st.session_state.headline_html = "<div>이번 주 헤드라인 생성 중 오류가 발생했습니다.</div>"

    # HTML 표시
    if st.session_state.headline_html:
        st.components.v1.html(st.session_state.headline_html, height=800, scrolling=True)

    st.markdown('</div>', unsafe_allow_html=True)

# 정치/사회 뉴스레터 페이지
elif st.session_state.current_page == 'politics_newsletter':
    st.markdown('<div class="news-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_from_politics"):
        st.session_state.current_page = 'service2'
        st.rerun()

    st.markdown('<h1 class="news-page-title">정치/사회 뉴스레터</h1>', unsafe_allow_html=True)

    # 정치/사회 뉴스레터 HTML 생성 및 표시
    if 'politics_html' not in st.session_state:
        with st.spinner('정치/사회 뉴스레터를 생성하고 있습니다...'):
            try:
                # NewsletterWithDataInsights 인스턴스 생성
                generator = NewsletterWithDataInsights()
                
                # CSV 파일 읽기
                df = pd.read_csv('final_articles.csv')
                df['publish_date'] = pd.to_datetime(df['publish_date'])
                
                # 이번달 날짜 범위 계산
                from datetime import datetime, timedelta
                now = datetime.now()
                start_of_month = now.replace(day=1)
                end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                # 이번달 기사만 필터링
                this_month_df = df[(df['publish_date'] >= start_of_month) & (df['publish_date'] <= end_of_month)]
                
                # 정치/사회 섹션 필터링
                politics_df = this_month_df[this_month_df['section'].astype(str).str.contains('2', na=False)]
                
                # HTML 생성
                politics_html = generator.create_newsletter_html(politics_df, '정치/사회', '주간')
                st.session_state.politics_html = politics_html
                
            except Exception as e:
                st.error(f"정치/사회 뉴스레터 생성 중 오류가 발생했습니다: {str(e)}")
                st.session_state.politics_html = "<div>정치/사회 뉴스레터 생성 중 오류가 발생했습니다.</div>"

    # HTML 표시
    if st.session_state.politics_html:
        st.components.v1.html(st.session_state.politics_html, height=800, scrolling=True)

    st.markdown('</div>', unsafe_allow_html=True)

# 헬스케어/제약 뉴스레터 페이지
elif st.session_state.current_page == 'healthcare_newsletter':
    st.markdown('<div class="news-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_from_healthcare"):
        st.session_state.current_page = 'service2'
        st.rerun()

    st.markdown('<h1 class="news-page-title">헬스케어/제약 뉴스레터</h1>', unsafe_allow_html=True)

    # 헬스케어/제약 뉴스레터 HTML 생성 및 표시
    if 'healthcare_html' not in st.session_state:
        with st.spinner('헬스케어/제약 뉴스레터를 생성하고 있습니다...'):
            try:
                # NewsletterWithDataInsights 인스턴스 생성
                generator = NewsletterWithDataInsights()
                
                # CSV 파일 읽기
                df = pd.read_csv('final_articles.csv')
                df['publish_date'] = pd.to_datetime(df['publish_date'])
                
                # 이번달 날짜 범위 계산
                from datetime import datetime, timedelta
                now = datetime.now()
                start_of_month = now.replace(day=1)
                end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                # 이번달 기사만 필터링
                this_month_df = df[(df['publish_date'] >= start_of_month) & (df['publish_date'] <= end_of_month)]
                
                # 헬스케어/제약 섹션 필터링
                healthcare_df = this_month_df[this_month_df['section'].astype(str).str.contains('4', na=False)]
                
                # HTML 생성
                healthcare_html = generator.create_newsletter_html(healthcare_df, '헬스케어/제약', '주간')
                st.session_state.healthcare_html = healthcare_html
                
            except Exception as e:
                st.error(f"헬스케어/제약 뉴스레터 생성 중 오류가 발생했습니다: {str(e)}")
                st.session_state.healthcare_html = "<div>헬스케어/제약 뉴스레터 생성 중 오류가 발생했습니다.</div>"

    # HTML 표시
    if st.session_state.healthcare_html:
        st.components.v1.html(st.session_state.healthcare_html, height=800, scrolling=True)

    st.markdown('</div>', unsafe_allow_html=True)

# 경제/산업 뉴스레터 페이지
elif st.session_state.current_page == 'marketing_newsletter':
    st.markdown('<div class="news-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_from_marketing"):
        st.session_state.current_page = 'service2'
        st.rerun()

    st.markdown('<h1 class="news-page-title">경제/산업 뉴스레터</h1>', unsafe_allow_html=True)

    # 경제/산업 뉴스레터 HTML 생성 및 표시
    if 'marketing_html' not in st.session_state:
        with st.spinner('경제/산업 뉴스레터를 생성하고 있습니다...'):
            try:
                # NewsletterWithDataInsights 인스턴스 생성
                generator = NewsletterWithDataInsights()
                
                # CSV 파일 읽기
                df = pd.read_csv('final_articles.csv')
                df['publish_date'] = pd.to_datetime(df['publish_date'])
                
                # 이번달 날짜 범위 계산
                from datetime import datetime, timedelta
                now = datetime.now()
                start_of_month = now.replace(day=1)
                end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                # 이번달 기사만 필터링
                this_month_df = df[(df['publish_date'] >= start_of_month) & (df['publish_date'] <= end_of_month)]
                
                # 경제/산업 섹션 필터링 (경제/산업로 매핑)
                marketing_df = this_month_df[this_month_df['section'].astype(str).str.contains('3', na=False)]
                
                # HTML 생성
                marketing_html = generator.create_newsletter_html(marketing_df, '경제/산업', '주간')
                st.session_state.marketing_html = marketing_html
                
            except Exception as e:
                st.error(f"경제/산업 뉴스레터 생성 중 오류가 발생했습니다: {str(e)}")
                st.session_state.marketing_html = "<div>경제/산업 뉴스레터 생성 중 오류가 발생했습니다.</div>"

    # HTML 표시
    if st.session_state.marketing_html:
        st.components.v1.html(st.session_state.marketing_html, height=800, scrolling=True)

    st.markdown('</div>', unsafe_allow_html=True)

# 경쟁사/산업동향 뉴스레터 페이지
elif st.session_state.current_page == 'competitor_newsletter':
    st.markdown('<div class="news-main-container">', unsafe_allow_html=True)

    if st.button("←", key="back_from_competitor"):
        st.session_state.current_page = 'service2'
        st.rerun()

    st.markdown('<h1 class="news-page-title">경쟁사/산업동향 뉴스레터</h1>', unsafe_allow_html=True)

    # 경쟁사/산업동향 뉴스레터 HTML 생성 및 표시
    if 'competitor_html' not in st.session_state:
        with st.spinner('경쟁사/산업동향 뉴스레터를 생성하고 있습니다...'):
            try:
                # NewsletterWithDataInsights 인스턴스 생성
                generator = NewsletterWithDataInsights()
                
                # CSV 파일 읽기
                df = pd.read_csv('final_articles.csv')
                df['publish_date'] = pd.to_datetime(df['publish_date'])
                
                # 이번달 날짜 범위 계산
                from datetime import datetime, timedelta
                now = datetime.now()
                start_of_month = now.replace(day=1)
                end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                # 이번달 기사만 필터링
                this_month_df = df[(df['publish_date'] >= start_of_month) & (df['publish_date'] <= end_of_month)]
                
                # 경쟁사/산업동향 섹션 필터링
                competitor_df = this_month_df[this_month_df['section'].astype(str).str.contains('5', na=False)]
                
                # HTML 생성
                competitor_html = generator.create_newsletter_html(competitor_df, '경쟁사/산업동향', '주간')
                st.session_state.competitor_html = competitor_html
                
            except Exception as e:
                st.error(f"경쟁사/산업동향 뉴스레터 생성 중 오류가 발생했습니다: {str(e)}")
                st.session_state.competitor_html = "<div>경쟁사/산업동향 뉴스레터 생성 중 오류가 발생했습니다.</div>"

    # HTML 표시
    if st.session_state.competitor_html:
        st.components.v1.html(st.session_state.competitor_html, height=800, scrolling=True)

    st.markdown('</div>', unsafe_allow_html=True)

# 챗봇 페이지
elif st.session_state.current_page == 'chatbot':
    if st.button("←", key="back_from_chatbot"):
        st.session_state.current_page = 'main'
        st.rerun()
    
    st.markdown('<h1 class="chat-page-title">아송이에게 물어봐!</h1>', unsafe_allow_html=True)
    st.markdown('<p class="chat-description">자유롭게 궁금한 점을 물어봐주세요.<br>아르미와 송이가 내부 DB와 외부 웹사이트에서 검색 후 결과를 제공해요.</p>', unsafe_allow_html=True)
    
    # 질문 입력
    user_question = st.text_input("메시지를 입력하세요...", key="user_question")
    
    if st.button("전송", key="send_question"):
        if user_question:
            with st.spinner("답변을 생성하고 있습니다..."):
                try:
                    # CrewAI를 사용한 답변 생성
                    answer = run_crew_for_question(user_question, df)
                    st.success("답변:")
                    st.write(answer)
                except Exception as e:
                    st.error(f"오류가 발생했습니다: {str(e)}")
        else:
            st.warning("질문을 입력해주세요.")

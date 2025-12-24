import streamlit as st
import pandas as pd
from datetime import datetime, timedelta
import re
import json
from openai import OpenAI
import faiss
import numpy as np

# OpenAI 클라이언트 초기화
import os
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY', ''))

# 페이지 설정
st.set_page_config(
    page_title="기사 검색 서비스",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# CSS 스타일링
st.markdown("""
<style>
    .main-header {
        text-align: center;
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 2rem;
        padding: 1rem;
        background: linear-gradient(90deg, #1f77b4, #ff7f0e);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    .section-box {
        background: white;
        border: 2px solid #e0e0e0;
        border-radius: 15px;
        padding: 1.5rem;
        margin: 1rem;
        text-align: center;
        font-size: 1.2rem;
        font-weight: bold;
        color: #333;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        min-height: 80px;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    
    .section-box:hover {
        border-color: #1f77b4;
        background: #f8f9ff;
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0, 0, 0, 0.15);
    }
    
    .search-container {
        background: white;
        border-radius: 15px;
        padding: 2rem;
        margin: 2rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .article-preview {
        background: white;
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        cursor: pointer;
        transition: all 0.3s ease;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    .article-preview:hover {
        border-color: #1f77b4;
        background: #f8f9ff;
        transform: translateY(-1px);
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.15);
    }
    
    .article-title {
        font-size: 1.3rem;
        font-weight: bold;
        color: #333;
        margin-bottom: 0.5rem;
        line-height: 1.4;
    }
    
    .article-date {
        color: #666;
        font-size: 0.9rem;
        margin-bottom: 0.5rem;
    }
    
    .article-detail {
        background: white;
        border-radius: 15px;
        padding: 2rem;
        margin: 1rem 0;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .detail-section {
        margin: 1.5rem 0;
        padding: 1rem;
        border-left: 4px solid #1f77b4;
        background: #f8f9ff;
        border-radius: 0 10px 10px 0;
    }
    
    .detail-label {
        font-weight: bold;
        color: #1f77b4;
        margin-bottom: 0.5rem;
    }
    
    .detail-content {
        color: #333;
        line-height: 1.6;
    }
</style>
""", unsafe_allow_html=True)

# 데이터 로드 함수
@st.cache_data
def load_data():
    try:
        df = pd.read_csv('final_articles.csv')
        return df
    except FileNotFoundError:
        st.error("final_articles.csv 파일을 찾을 수 없습니다.")
        return None

def get_summary(content: str):
    """
    기사 내용을 한국어 요약 + 영어 요약으로 변환
    """
    prompt = f"""
다음 뉴스 기사 내용을 분석하여 아래 형식으로 응답해주세요:

기사 내용:
{content}

요청사항:
1. 이 기사의 주요 내용을 한국어로 3-4문장으로 요약해주세요
2. 위 요약 내용을 영어로 번역해주세요
3. 한국어 요약에서 중요한 키워드 3~5개를 추출해주세요
3. 모든 응답은 JSON 형식으로만 출력해주세요.

응답 형식 (JSON):
{{
    "summary_ko": "한국어 요약",
    "summary_en": "영어 요약",
    "keywords" : ["키워드1","키워드2","키워드3"]
}}
"""
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "당신은 뉴스 기사를 분석하고 번역하는 전문가입니다."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=600,
        temperature=0.2
    )
    return json.loads(response.choices[0].message.content.strip())

def search_articles(keyword: str, top_k: int = 20) -> pd.DataFrame:
    """키워드 제목 필터링 + 본문 유사도 검색 (최종 df 반환)"""
    # OpenAI API
    
    # 파일 존재 여부 확인
    import os
    required_files = ['final_articles.csv', 'chunked_data.index', 'chunked_articles.csv']
    for file in required_files:
        if not os.path.exists(file):
            st.error(f"필수 파일이 없습니다: {file}")
            return pd.DataFrame()
    
    # 데이터 로드
    try:
        final_articles = pd.read_csv('final_articles.csv')
        content_index = faiss.read_index("chunked_data.index")
        chunked_articles = pd.read_csv("chunked_articles.csv")
    except Exception as e:
        st.error(f"파일 로드 중 오류가 발생했습니다: {str(e)}")
        return pd.DataFrame()
    content_metadata = [
        {
            'chunk_id': chunk['id'],
            'chunk_sequence': chunk['chunk_id'],
            'chunk_text': chunk['chunk_text'],
            'article_id': chunk['id']
        }
        for _, chunk in chunked_articles.iterrows()
    ]
    
    # 1. 제목 필터링
    keyword_lower = keyword.lower()
    filtered_df = final_articles[
        final_articles['title_ko'].str.contains(keyword, case=False, na=False) |
        final_articles['title_en'].str.contains(keyword, case=False, na=False)
    ]
    if filtered_df.empty:
        return pd.DataFrame()  # 결과 없음

    filtered_ids = filtered_df['id'].tolist()

    # 2. 본문 임베딩 유사도
    def get_query_embedding(query: str) -> np.ndarray:
        response = client.embeddings.create(
            model="text-embedding-3-small",
            input=query
        )
        embedding = np.array(response.data[0].embedding, dtype=np.float32)
        if embedding.shape[0] != content_index.d:
            if embedding.shape[0] > content_index.d:
                embedding = embedding[:content_index.d]
            else:
                padding = np.zeros(content_index.d - embedding.shape[0], dtype=np.float32)
                embedding = np.concatenate([embedding, padding])
        return embedding.reshape(1, -1)

    query_embedding = get_query_embedding(keyword)

    article_max_scores = {}
    for i, chunk_meta in enumerate(content_metadata):
        if chunk_meta['article_id'] in filtered_ids:
            chunk_embedding = content_index.reconstruct(i).reshape(1, -1)
            similarity = np.dot(query_embedding, chunk_embedding.T)[0][0]
            normalized_similarity = max(0, (float(similarity)+1)/2)
            article_id = chunk_meta['article_id']
            article_max_scores[article_id] = max(article_max_scores.get(article_id, 0), normalized_similarity)

    # 기사별 최고 점수 기준 정렬
    sorted_articles = sorted(article_max_scores.items(), key=lambda x: x[1], reverse=True)
    top_articles_ids = [article_id for article_id, _ in sorted_articles[:top_k]]

    # 최종 DataFrame
    return filtered_df[filtered_df['id'].isin(top_articles_ids)]

def get_recent_articles(days=7, df=None):
    """최근 N일 이내 기사들 반환"""
    if df is None:
        return pd.DataFrame()
    
    # 현재 날짜에서 N일 전 계산
    cutoff_date = datetime.now() - timedelta(days=days)
    
    # publish_date를 datetime으로 변환
    df['publish_date_parsed'] = pd.to_datetime(df['publish_date'], errors='coerce')
    
    # 최근 N일 이내 기사 필터링
    recent_mask = df['publish_date_parsed'] >= cutoff_date
    return df[recent_mask].sort_values('publish_date_parsed', ascending=False)

def get_articles_by_section(section_num, df):
    """특정 섹션의 기사들 반환"""
    if df is None:
        return pd.DataFrame()
    
    # section 컬럼에서 해당 번호가 포함된 행들 찾기
    mask = df['section'].astype(str).str.contains(f'{section_num}', na=False)
    return df[mask]

# 메인 앱
def main():
    # 데이터 로드
    df = load_data()
    if df is None:
        return
    
    # 세션 상태 초기화
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 'home'
    if 'selected_article_id' not in st.session_state:
        st.session_state.selected_article_id = None
    if 'search_query' not in st.session_state:
        st.session_state.search_query = ''
    
    # 홈 화면
    if st.session_state.current_page == 'home':
        display_home_page()
    
    # TOP HEADLINES 페이지
    elif st.session_state.current_page == 'top_headlines':
        display_top_headlines_page(df)
    
    # 섹션별 페이지
    elif st.session_state.current_page.startswith('section_'):
        section_num = int(st.session_state.current_page.split('_')[1])
        display_section_page(section_num, df)
    
    # 검색 결과 페이지
    elif st.session_state.current_page == 'search':
        display_search_page(df)
    
    # 기사 상세 페이지
    elif st.session_state.current_page == 'article_detail':
        display_article_detail_page(df)

def display_home_page():
    st.markdown('<div class="main-header">📰 기사 검색 서비스</div>', unsafe_allow_html=True)
    
    # 검색 필드
    st.markdown('<div class="search-container">', unsafe_allow_html=True)
    search_query = st.text_input("🔍 기사를 검색하세요", placeholder="검색어를 입력하세요...")
    col1, col2, col3 = st.columns([1, 1, 4])
    
    with col1:
        if st.button("검색", type="primary", use_container_width=True):
            st.session_state.search_query = search_query
            st.session_state.current_page = 'search'
            st.rerun()
    
    with col2:
        if st.button("홈으로", use_container_width=True):
            st.session_state.current_page = 'home'
            st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 섹션 선택 박스들
    st.markdown("### 📑 섹션 선택")
    
    # TOP HEADLINES 박스
    col1, col2, col3 = st.columns([2, 2, 4])
    with col1:
        if st.button("🔥 TOP HEADLINES", use_container_width=True, key="top_headlines"):
            st.session_state.current_page = 'top_headlines'
            st.rerun()
    
    # 섹션 1-6 박스들
    st.markdown("#### 📂 카테고리별 기사")
    
    # 첫 번째 줄
    col1, col2 = st.columns(2)
    with col1:
        if st.button("📊 섹션 1", use_container_width=True, key="section_1"):
            st.session_state.current_page = 'section_1'
            st.rerun()
    with col2:
        if st.button("🏥 섹션 2", use_container_width=True, key="section_2"):
            st.session_state.current_page = 'section_2'
            st.rerun()
    
    # 두 번째 줄
    col1, col2 = st.columns(2)
    with col1:
        if st.button("💰 섹션 3", use_container_width=True, key="section_3"):
            st.session_state.current_page = 'section_3'
            st.rerun()
    with col2:
        if st.button("🌍 섹션 4", use_container_width=True, key="section_4"):
            st.session_state.current_page = 'section_4'
            st.rerun()
    
    # 세 번째 줄
    col1, col2 = st.columns(2)
    with col1:
        if st.button("⚖️ 섹션 5", use_container_width=True, key="section_5"):
            st.session_state.current_page = 'section_5'
            st.rerun()
    with col2:
        if st.button("🎯 섹션 6", use_container_width=True, key="section_6"):
            st.session_state.current_page = 'section_6'
            st.rerun()

def display_top_headlines_page(df):
    st.markdown('<div class="main-header">🔥 TOP HEADLINES</div>', unsafe_allow_html=True)
    
    # 홈으로 버튼만 표시
    col1, col2, col3 = st.columns([1, 1, 6])
    with col1:
        if st.button("홈으로", use_container_width=True, key="home_btn_top"):
            st.session_state.current_page = 'home'
            st.rerun()
    
    # 최근 7일 이내 기사들 표시
    st.markdown("### 📅 최근 7일 이내 주요 기사")
    recent_articles = get_recent_articles(7, df)
    
    if recent_articles.empty:
        st.info("최근 7일 이내에 발행된 기사가 없습니다.")
    else:
        for _, article in recent_articles.iterrows():
            display_article_preview(article, df)

def display_section_page(section_num, df):
    st.markdown(f'<div class="main-header">📂 섹션 {section_num}</div>', unsafe_allow_html=True)
    
    # 홈으로 버튼만 표시
    col1, col2, col3 = st.columns([1, 1, 6])
    with col1:
        if st.button("홈으로", use_container_width=True, key=f"home_btn_section_{section_num}"):
            st.session_state.current_page = 'home'
            st.rerun()
    
    # 해당 섹션의 기사들 표시
    st.markdown(f"### 📰 섹션 {section_num} 기사 목록")
    section_articles = get_articles_by_section(section_num, df)
    
    if section_articles.empty:
        st.info(f"섹션 {section_num}에 해당하는 기사가 없습니다.")
    else:
        for _, article in section_articles.iterrows():
            display_article_preview(article, df)

def display_search_page(df):
    st.markdown('<div class="main-header">🔍 검색 결과</div>', unsafe_allow_html=True)
    
    # 검색 필드
    st.markdown('<div class="search-container">', unsafe_allow_html=True)
    search_query = st.text_input("🔍 기사를 검색하세요", value=st.session_state.search_query, placeholder="검색어를 입력하세요...", key="search_results")
    col1, col2, col3 = st.columns([1, 1, 4])
    
    with col1:
        if st.button("검색", type="primary", use_container_width=True, key="search_btn_results"):
            st.session_state.search_query = search_query
            st.rerun()
    
    with col2:
        if st.button("홈으로", use_container_width=True, key="home_btn_results"):
            st.session_state.current_page = 'home'
            st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 검색 결과 표시
    st.markdown(f"### 🔍 '{st.session_state.search_query}' 검색 결과")
    search_results = search_articles(st.session_state.search_query)
    
    if search_results.empty:
        st.info("검색 결과가 없습니다.")
    else:
        st.info(f"총 {len(search_results)}개의 기사를 찾았습니다.")
        for _, article in search_results.iterrows():
            display_article_preview(article, df)

def display_article_preview(article, df):
    """기사 미리보기 표시"""
    with st.container():
        # 기사 미리보기 박스를 클릭 가능한 버튼으로 만들기
        if st.button(
            f'{article["title_ko"]}\n\n📅 {article["publish_date"]}', 
            key=f"article_{article['id']}", 
            use_container_width=True,
            help="클릭하여 상세보기"
        ):
            st.session_state.selected_article_id = article['id']
            st.session_state.current_page = 'article_detail'
            st.rerun()

def display_article_detail_page(df):
    if st.session_state.selected_article_id is None:
        st.error("선택된 기사가 없습니다.")
        return
    
    # 해당 기사 찾기
    article = df[df['id'] == st.session_state.selected_article_id]
    if article.empty:
        st.error("기사를 찾을 수 없습니다.")
        return
    
    article = article.iloc[0]
    
    st.markdown('<div class="main-header">📰 기사 상세</div>', unsafe_allow_html=True)
    
    # 뒤로가기 버튼
    col1, col2, col3 = st.columns([1, 1, 6])
    with col1:
        if st.button("← 뒤로가기", use_container_width=True):
            st.session_state.current_page = 'home'
            st.session_state.selected_article_id = None
            st.rerun()
    
    with col2:
        if st.button("홈으로", use_container_width=True):
            st.session_state.current_page = 'home'
            st.session_state.selected_article_id = None
            st.rerun()
    
    # 기사 상세 정보
    st.markdown('<div class="article-detail">', unsafe_allow_html=True)
    
    # 섹션명
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">📂 섹션명</div>
        <div class="detail-content">{article['section']}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 헤드라인들
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">🇰🇷 헤드라인 (한국어)</div>
        <div class="detail-content">{article['title_ko']}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">🇺🇸 헤드라인 (영어)</div>
        <div class="detail-content">{article['title_en']}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">🇮🇩 헤드라인 (인니어)</div>
        <div class="detail-content">{article['title_in']}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 키워드
    summary = get_summary(article['content'])

    keywords_str = ", ".join(summary["keywords"])

    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">🏷️ 키워드</div>
        <div class="detail-content">{keywords_str}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 작성일자
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">📅 작성일자</div>
        <div class="detail-content">{article['publish_date']}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 수집 사이트
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">🌐 수집 사이트</div>
        <div class="detail-content">{article['pagename']}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 내용 요약    
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">📝 내용 요약 (한국어)</div>
        <div class="detail-content">{summary["summary_ko"]}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">📝 내용 요약 (영어)</div>
        <div class="detail-content">{summary["summary_en"]}</div>
    </div>
    ''', unsafe_allow_html=True)
    
    # 미디어 링크
    st.markdown(f'''
    <div class="detail-section">
        <div class="detail-label">🔗 미디어 링크</div>
        <div class="detail-content"><a href="{article['url']}" target="_blank">{article['url']}</a></div>
    </div>
    ''', unsafe_allow_html=True)
    
    st.markdown('</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()

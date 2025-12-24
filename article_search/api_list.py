import pandas as pd
import numpy as np
import json
from datetime import datetime, timedelta
from openai import OpenAI
import faiss
import os
import streamlit as st
from crewai import Agent, Task, Crew, Process
from crewai.tools import BaseTool
from typing import Type, Dict, Any
from crewai import LLM

# OpenAI 클라이언트 초기화
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY', ''))

@st.cache_data
def load_data(file_path='final_articles.csv'):
    try:
        df = pd.read_csv(file_path)
        return df
    except FileNotFoundError:
        st.error(f"{file_path} 파일을 찾을 수 없습니다.")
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



def get_recent_articles(days=7, df=None):
    if df is None:
        return pd.DataFrame()
    cutoff_date = datetime.now() - timedelta(days=days)
    df['publish_date_parsed'] = pd.to_datetime(df['publish_date'], errors='coerce')
    return df[df['publish_date_parsed'] >= cutoff_date].sort_values('publish_date_parsed', ascending=False)

def get_articles_by_section(section_num, df=None):
    if df is None:
        return pd.DataFrame()
    mask = df['section'].astype(str).str.contains(f'{section_num}', na=False)
    return df[mask]

def search_articles(keyword: str, top_k: int = 20) -> pd.DataFrame:
    """키워드 검색 + 유사도 기반 상위 결과 반환"""
    required_files = ['final_articles.csv', 'chunked_data.index', 'chunked_articles.csv']
    for file in required_files:
        if not os.path.exists(file):
            st.error(f"필수 파일이 없습니다: {file}")
            return pd.DataFrame()
    
    try:
        final_articles = pd.read_csv('final_articles.csv')
        content_index = faiss.read_index("chunked_data.index")
        chunked_articles = pd.read_csv("chunked_articles.csv")
    except Exception as e:
        st.error(f"파일 로드 중 오류: {str(e)}")
        return pd.DataFrame()
    
    filtered_df = final_articles[
        final_articles['title_ko'].str.contains(keyword, case=False, na=False) |
        final_articles['title_en'].str.contains(keyword, case=False, na=False)
    ]
    if filtered_df.empty:
        return pd.DataFrame()
    
    # 본문 임베딩 유사도 계산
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
    content_metadata = [
        {
            'chunk_id': chunk['id'],
            'chunk_sequence': chunk['chunk_id'],
            'chunk_text': chunk['chunk_text'],
            'article_id': chunk['id']
        } for _, chunk in chunked_articles.iterrows()
    ]
    
    article_max_scores = {}
    for i, chunk_meta in enumerate(content_metadata):
        if chunk_meta['article_id'] in filtered_df['id'].tolist():
            chunk_embedding = content_index.reconstruct(i).reshape(1, -1)
            similarity = np.dot(query_embedding, chunk_embedding.T)[0][0]
            normalized_similarity = max(0, (float(similarity)+1)/2)
            article_id = chunk_meta['article_id']
            article_max_scores[article_id] = max(article_max_scores.get(article_id, 0), normalized_similarity)
    
    sorted_articles = sorted(article_max_scores.items(), key=lambda x: x[1], reverse=True)
    top_articles_ids = [article_id for article_id, _ in sorted_articles[:top_k]]
    
    return filtered_df[filtered_df['id'].isin(top_articles_ids)]





# 환경 변수
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
INDEX_PATH = 'vector_db_faiss.index'
CSV_PATH = 'data/merged_articles_translated.csv'

# 환경변수 강제 설정
os.environ['OPENAI_API_KEY'] = OPENAI_API_KEY

# CrewAI용 LLM 설정
llm = LLM(
    model="gpt-4o",
    api_key=OPENAI_API_KEY
)

# 도구 1: RAG 검색 도구 (URL 포함)
class RAGSearchTool(BaseTool):
    name: str = "rag_search"
    description: str = "문서에서 질문에 대한 답변을 검색합니다. 시간 필터링과 하이브리드 검색을 지원하며, 근거 문서의 URL을 포함합니다."
    
    def _run(self, question: str) -> str:
        import rag_chat
        import pandas as pd
        
        # RAG 검색 수행
        answer, verdict = rag_chat.answer_with_verification(
            INDEX_PATH, CSV_PATH, question, text_col='content_k', k=8
        )
        
        # 근거 문서 URL 추출
        df = pd.read_csv(CSV_PATH)
        # 검색된 상위 문서들의 URL 수집 (간단히 상위 3개)
        try:
            # rag_chat의 search_hybrid 함수를 직접 호출하여 검색된 문서 ID 가져오기
            import faiss
            from rag_chat import search_hybrid
            
            index = faiss.read_index(INDEX_PATH)
            _, doc_ids = search_hybrid(index, df, question, k=3)
            
            urls = []
            for doc_id in doc_ids:
                if 0 <= doc_id < len(df):
                    url = df.iloc[doc_id].get('url', '')
                    title = df.iloc[doc_id].get('title_k', '')
                    if url:
                        urls.append(f"- {title}: {url}")
            
            url_info = "\n근거 문서:\n" + "\n".join(urls) if urls else "\n근거 문서: URL 정보 없음"
        except Exception as e:
            url_info = f"\n근거 문서: URL 추출 중 오류 ({str(e)})"
        
        return f"답변: {answer}\n검증: {verdict}{url_info}"

# 도구 2: 키워드 집계 도구
class KeywordAggregationTool(BaseTool):
    name: str = "keyword_aggregation"
    description: str = "2025년 데이터에서 상위 키워드와 토픽을 분석합니다."
    
    def _run(self, top_n: int = 20) -> str:
        import subprocess
        import sys
        try:
            subprocess.run([sys.executable, 'aggregate_2025_keywords.py'], check=True)
            df = pd.read_csv('keywords_2025_top.csv')
            top_keywords = df.head(top_n)
            return f"2025년 상위 키워드:\n{top_keywords.to_string(index=False)}"
        except Exception as e:
            return f"집계 실행 중 오류: {str(e)}"

# 에이전트 정의
rag_agent = Agent(
    role='RAG 검색 전문가',
    goal='사용자 질문에 대해 문서에서 정확한 답변을 찾아 제공합니다',
    backstory='문서 검색과 정보 추출에 특화된 AI 에이전트입니다. 시간 필터링과 하이브리드 검색을 활용해 정확한 답변을 제공합니다.',
    tools=[RAGSearchTool()],
    llm=llm,
    verbose=True
)

analysis_agent = Agent(
    role='데이터 분석가',
    goal='2025년 데이터의 키워드와 토픽을 분석해 인사이트를 제공합니다',
    backstory='텍스트 마이닝과 통계 분석에 전문성을 가진 AI 에이전트입니다. TF-IDF 기반 키워드 분석을 수행합니다.',
    tools=[KeywordAggregationTool()],
    llm=llm,
    verbose=True
)

verification_agent = Agent(
    role='검증 전문가',
    goal='다른 에이전트의 답변을 검증하고 신뢰성을 평가합니다',
    backstory='답변의 정확성과 일관성을 검증하는 전문가입니다. 근거 문서와 답변의 일치성을 확인합니다.',
    llm=llm,
    verbose=True
)

# 태스크 정의
def create_rag_task(question: str) -> Task:
    return Task(
        description=f"다음 질문에 대해 문서에서 답변을 찾아주세요: {question}",
        agent=rag_agent,
        expected_output="질문에 대한 정확한 답변과 근거 문서 정보"
    )

def create_analysis_task() -> Task:
    return Task(
        description="2025년 데이터에서 가장 많이 언급된 키워드와 토픽을 분석해주세요",
        agent=analysis_agent,
        expected_output="2025년 상위 키워드 목록과 분석 결과"
    )

def create_verification_task(rag_result: str) -> Task:
    return Task(
        description=f"다음 RAG 검색 결과를 검증해주세요: {rag_result}",
        agent=verification_agent,
        expected_output="검증 결과와 신뢰도 평가"
    )

# 크루 생성 및 실행
def run_crew_for_question(question: str, df=None) -> str:
    if any(keyword in question.lower() for keyword in ['가장 많이', '제일 많이', '상위', '키워드', '토픽']):
        # 집계 질문
        analysis_task = create_analysis_task()
        crew = Crew(
            agents=[analysis_agent],
            tasks=[analysis_task],
            process=Process.sequential,
            verbose=True
        )
        result = crew.kickoff()
    else:
        # 일반 RAG 질문
        rag_task = create_rag_task(question)
        crew = Crew(
            agents=[rag_agent],
            tasks=[rag_task],
            process=Process.sequential,
            verbose=True
        )
        result = crew.kickoff()

    # Final Answer만 추출
    if isinstance(result, dict) and "Final Answer" in result:
        return result["Final Answer"]
    else:
        return str(result)

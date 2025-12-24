# RupaRupa - 인도네시아 제약 산업 뉴스 분석 및 뉴스레터 생성 시스템

인도네시아 제약 산업 뉴스 및 허가 정보를 자동으로 수집, 번역, 분석하고 AI 기반 뉴스레터를 생성하는 시스템입니다.

> **2025 AI 해커톤** - "AI for Sustainable Healthcare Innovation" (지속가능한 헬스케어 혁신을 위한 AI)  
> Track 2: Text AI - 인도네시아 제약 산업 뉴스, 허가 정보 자동 수집 시스템  
> 주최: 숙명여자대학교 AI센터 | 후원: (재)대웅재단

## 🚀 주요 기능

### 1. 뉴스 기사 크롤링
- CNN Indonesia, Detik 등 주요 인도네시아 뉴스 사이트 크롤링
- 키워드 기반 기사 검색 및 수집
- 자동화된 크롤링 스케줄링

### 2. 다국어 번역 및 분석
- 인도네시아어 → 한국어, 영어 자동 번역
- 기사 요약 및 키워드 추출
- 섹션별 분류 (정치/사회, 경제/산업, 헬스케어/제약, 경쟁사/산업 동향)

### 3. 벡터 검색 시스템
- FAISS 기반 유사도 검색
- 하이브리드 검색 (제목 필터링 + 본문 유사도)
- 임베딩 기반 의미 검색

### 4. 뉴스레터 생성
- 섹션별 주간/월간 뉴스레터 자동 생성
- HTML/PDF 형식 지원
- 비즈니스 인사이트 포함

### 5. RAG 기반 챗봇
- CrewAI 기반 지능형 챗봇
- 내부 DB 및 외부 웹사이트 검색
- 검증된 답변 제공

### 6. Streamlit 웹 애플리케이션
- 직관적인 웹 인터페이스
- 실시간 검색 및 필터링
- 기사 상세 보기 및 요약




## 🎯 사용 방법

### 메인 애플리케이션 실행

```bash
cd article_search
streamlit run service.py
```

웹 브라우저에서 `http://localhost:8501`로 접속하면 됩니다.

### 데이터 파이프라인 실행

크롤러 실행:
```bash
cd data_pipeline/crawlers
python cnn_indonesia_crawler_v2.py
```

데이터 전처리:
```bash
cd data_pipeline/scripts
python translate_articles.py
```

### 기사 검색 애플리케이션 실행

```bash
cd article_search
streamlit run app.py
```

## 📁 프로젝트 구조

```
.
├── article_search/                    # 🎯 메인 애플리케이션
│   ├── service.py                    # 메인 서비스 페이지 (Streamlit 앱 진입점)
│   ├── app.py                        # 기사 검색 애플리케이션
│   ├── api_list.py                   # API 함수 모음 (검색, 요약 등)
│   ├── rag_chat.py                   # RAG 챗봇 모듈
│   ├── combined_business_insights.py # 비즈니스 인사이트 생성 모듈
│   ├── newsletter_with_data_insights.py  # 데이터 인사이트 뉴스레터 생성
│   ├── newsletter_html_generator.py  # HTML 뉴스레터 생성기
│   ├── pages/                        # Streamlit 페이지들
│   │   ├── politics_society_newsletter.py
│   │   ├── healthcare_pharma_newsletter.py
│   │   ├── economy_industry_newsletter.py
│   │   └── competitor_industry_newsletter.py
│   ├── style.css                     # 스타일시트
│   ├── final_articles.csv            # 최종 기사 데이터 (실행 시 필요)
│   ├── chunked_articles.csv          # 청크화된 기사 데이터
│   ├── chunked_data.index            # FAISS 벡터 인덱스
│   └── data/                         # 추가 데이터
│
├── data_pipeline/                    # 📥 데이터 수집 및 전처리 파이프라인
│   ├── crawlers/                     # 웹 크롤러 스크립트
│   │   ├── cnn_indonesia_crawler_v2.py
│   │   ├── crawler_template.py
│   │   ├── bpom.py
│   │   ├── cnbn.py
│   │   ├── cnn.py
│   │   ├── detik.py
│   │   └── kemkes.py
│   ├── scripts/                      # 데이터 전처리 스크립트
│   │   ├── translate_articles.py    # 번역 스크립트
│   │   └── cnn_multi_page_crawler.py
│   ├── data/                         # 수집 및 처리된 데이터
│   └── README.md                     # 파이프라인 사용 가이드
│
├── requirements.txt                  # Python 의존성 패키지
├── .gitignore                       # Git 제외 파일 목록
└── README.md                        # 프로젝트 문서
```

### 📌 중요 참고사항

- **메인 애플리케이션**: `article_search/` 폴더가 실제 실행되는 Streamlit 웹 애플리케이션입니다.
- **데이터 파이프라인**: `data_pipeline/` 폴더는 데이터 수집(크롤링) 및 전처리(번역, 임베딩) 과정의 코드와 데이터를 포함합니다.
- **실행에 필요한 파일**: `article_search/` 폴더 내의 CSV 및 인덱스 파일들이 있어야 정상 동작합니다.

## 🔍 주요 기능 상세 설명

### 1. 기사 검색
- 키워드 기반 제목 필터링
- 본문 유사도 검색 (FAISS 벡터 검색)
- 섹션별 필터링
- 최근 N일 이내 기사 필터링

### 2. 뉴스레터 생성
- 섹션별 자동 뉴스레터 생성
- 주간/월간 주기 지원
- HTML 및 PDF 형식 출력
- 비즈니스 인사이트 자동 생성

### 3. 챗봇 기능
- CrewAI 기반 멀티 에이전트 시스템
- 내부 벡터 DB 검색
- 외부 웹 검색 지원
- 답변 검증 및 근거 제시

## 🛠️ 기술 스택

- **프론트엔드**: Streamlit
- **백엔드**: Python
- **AI/ML**: OpenAI API, CrewAI, FAISS
- **데이터 처리**: Pandas, NumPy
- **웹 크롤링**: BeautifulSoup, Requests
- **PDF 생성**: ReportLab

---

**참고**: 이 프로젝트는 AI 해커톤 프로젝트로 개발되었습니다.


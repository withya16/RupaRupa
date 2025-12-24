# Data Pipeline

인도네시아 제약 산업 뉴스 데이터 수집 및 전처리 파이프라인입니다.

## 폴더 구조

```
data_pipeline/
├── crawlers/          # 웹 크롤러 스크립트
├── scripts/           # 데이터 전처리 스크립트 (번역, 임베딩 등)
└── data/              # 수집 및 처리된 데이터 파일
```

## 사용 방법

### 크롤러 실행

```bash
cd crawlers
python cnn_indonesia_crawler_v2.py
```

### 데이터 전처리

```bash
cd scripts
python translate_articles.py
```

## 데이터 흐름

1. **크롤링** → 원본 뉴스 기사 수집
2. **번역** → 인도네시아어 → 한국어/영어 번역
3. **임베딩** → 벡터 임베딩 생성
4. **인덱싱** → FAISS 벡터 인덱스 생성

생성된 최종 데이터는 `article_search/` 폴더에서 사용됩니다.


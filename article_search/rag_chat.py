import os
import json
import time
from typing import List, Tuple, Dict
import numpy as np
import pandas as pd
import faiss
from openai import OpenAI
from rank_bm25 import BM25Okapi

EMBED_MODEL = os.getenv('EMBED_MODEL', 'text-embedding-3-large')
ANSWER_MODEL = os.getenv('ANSWER_MODEL', 'gpt-4o')
JUDGE_MODEL = os.getenv('JUDGE_MODEL', 'gpt-4o')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

client = OpenAI(api_key=OPENAI_API_KEY)


def load_index(index_path: str) -> faiss.Index:
    return faiss.read_index(index_path)


def embed_texts(texts: List[str]) -> np.ndarray:
    res = client.embeddings.create(model=EMBED_MODEL, input=texts)
    arr = np.array([d.embedding for d in res.data], dtype='float32')
    faiss.normalize_L2(arr)
    return arr


def _tokenize(text: str) -> List[str]:
    import re
    text = str(text).lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return [w for w in text.split() if w]

def bm25_corpus_from_df(df: pd.DataFrame, title_col: str = 'title_k', content_col: str = 'content_k') -> BM25Okapi:
    docs: List[List[str]] = []
    for _, row in df.iterrows():
        concat = f"{row.get(title_col, '')}\n\n{row.get(content_col, '')}"
        docs.append(_tokenize(concat))
    return BM25Okapi(docs)

def reciprocal_rank_fusion(ranked_lists: List[List[int]], k: int = 60) -> List[int]:
    from collections import defaultdict
    scores: Dict[int, float] = defaultdict(float)
    for lst in ranked_lists:
        for rank, doc_id in enumerate(lst):
            scores[doc_id] += 1.0 / (k + rank + 1)
    return [doc for doc, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)]

def search_hybrid(index: faiss.Index, df: pd.DataFrame, query: str, k: int = 8) -> Tuple[np.ndarray, List[int]]:
    qv = embed_texts([query])
    # 넓게 검색 후 결합
    _, ids = index.search(qv, max(20, k * 3))
    faiss_ids = ids[0].tolist()

    bm25 = bm25_corpus_from_df(df)
    bm25_scores = bm25.get_scores(_tokenize(query))
    bm25_ranked = list(np.argsort(-bm25_scores))[:max(20, k * 3)]

    fused = reciprocal_rank_fusion([faiss_ids, bm25_ranked])
    fused = fused[:max(20, k * 3)]

    return qv[0], fused[:k]

def parse_time_filter(question: str) -> Dict:
    import re
    from datetime import datetime, timedelta
    now = datetime.now()
    q = question.lower()
    # 1) 명시적 월 범위: 2025년 3월부터 6월까지 / 2025.03~06 / 2025-03~06 / 2025.03-2025.06
    from calendar import monthrange
    mrange = re.search(r"(20\d{2})\s*년\s*(0?[1-9]|1[0-2])\s*월\s*(?:부터|~|-)\s*(?:(20\d{2})\s*년\s*)?(0?[1-9]|1[0-2])\s*월", q)
    if mrange:
        y1 = int(mrange.group(1)); m1 = int(mrange.group(2))
        y2 = int(mrange.group(3)) if mrange.group(3) else y1
        m2 = int(mrange.group(4))
        start = datetime(y1, m1, 1).date()
        end = datetime(y2, m2, monthrange(y2, m2)[1]).date()
        return { 'start': start, 'end': end }
    mrange2 = re.search(r"(20\d{2})[./-](0?[1-9]|1[0-2])\s*(?:~|-)\s*(?:(20\d{2})[./-])?(0?[1-9]|1[0-2])", q)
    if mrange2:
        y1 = int(mrange2.group(1)); m1 = int(mrange2.group(2))
        y2 = int(mrange2.group(3)) if mrange2.group(3) else y1
        m2 = int(mrange2.group(4))
        start = datetime(y1, m1, 1).date()
        end = datetime(y2, m2, monthrange(y2, m2)[1]).date()
        return { 'start': start, 'end': end }

    # 2) 연도 생략 월 범위: "1월부터 6월까지", "3~6월"
    mrange3 = re.search(r"(0?[1-9]|1[0-2])\s*월\s*(?:부터|~|-)\s*(0?[1-9]|1[0-2])\s*월", q)
    if mrange3:
        y = now.year
        m1 = int(mrange3.group(1)); m2 = int(mrange3.group(2))
        start = datetime(y, m1, 1).date()
        end = datetime(y, m2, monthrange(y, m2)[1]).date()
        return { 'start': start, 'end': end }
    mrange4 = re.search(r"(0?[1-9]|1[0-2])\s*(?:~|-)\s*(0?[1-9]|1[0-2])\s*월", q)
    if mrange4:
        y = now.year
        m1 = int(mrange4.group(1)); m2 = int(mrange4.group(2))
        start = datetime(y, m1, 1).date()
        end = datetime(y, m2, monthrange(y, m2)[1]).date()
        return { 'start': start, 'end': end }
    # 단순 규칙 기반: 최근/올해/지난해/특정연도
    if '최근' in q or '요즘' in q or 'latest' in q or 'recent' in q:
        return { 'start': (now - timedelta(days=90)).date(), 'end': now.date() }
    if '올해' in q or 'this year' in q:
        return { 'start': datetime(now.year, 1, 1).date(), 'end': now.date() }
    if '지난해' in q or '작년' in q or 'last year' in q:
        y = now.year - 1
        return { 'start': datetime(y, 1, 1).date(), 'end': datetime(y, 12, 31).date() }
    m = re.search(r'(20\d{2})\s*년', q)
    if m:
        y = int(m.group(1))
        return { 'start': datetime(y, 1, 1).date(), 'end': datetime(y, 12, 31).date() }
    m2 = re.search(r'(20\d{2})-(0[1-9]|1[0-2])', q)
    if m2:
        y = int(m2.group(1)); mon = int(m2.group(2))
        from calendar import monthrange
        last_day = monthrange(y, mon)[1]
        return { 'start': datetime(y, mon, 1).date(), 'end': datetime(y, mon, last_day).date() }
    return {}

def apply_time_filter(df: pd.DataFrame, time_filter: Dict) -> pd.DataFrame:
    if not time_filter:
        return df
    if 'publish_date' not in df.columns:
        return df
    s = pd.to_datetime(df['publish_date'], errors='coerce')
    mask = (s.dt.date >= time_filter.get('start', s.min())) & (s.dt.date <= time_filter.get('end', s.max()))
    return df[mask].reset_index(drop=True)


def build_context(df: pd.DataFrame, hits: List[int], text_col: str = 'content_k', max_chars: int = 2800) -> str:
    chunks: List[str] = []
    for i in hits:
        if 0 <= i < len(df):
            row = df.iloc[i]
            title = str(row.get('title_k', ''))
            date = str(row.get('publish_date', ''))
            body = str(row.get(text_col, ''))
            header = f"[제목] {title}\n[날짜] {date}"
            chunks.append(f"{header}\n\n{body}")
    ctx = "\n\n-----\n\n".join(chunks)
    if len(ctx) > max_chars:
        ctx = ctx[:max_chars]
    return ctx


def ask_llm(system: str, user: str, model: str) -> str:
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role":"system","content":system},{"role":"user","content":user}],
        temperature=0.2,
    )
    return resp.choices[0].message.content.strip()

def extract_numeric_facts(context: str) -> str:
    # 규칙 기반 보조 추출기: OBA/제품/건/개/수 단서 주변의 숫자를 추출해 요약
    import re
    window = 80
    findings = []
    for m in re.finditer(r"(\d{1,4})\s*(개|건|종|제품)", context):
        n = m.group(1)
        unit = m.group(2)
        start = max(0, m.start() - window)
        end = min(len(context), m.end() + window)
        snippet = context[start:end]
        # OBA/BKO 키워드 주변 우선
        if re.search(r"\b(oba|bko|bpom|공개|발표|적발|조치)\b", snippet, re.IGNORECASE):
            findings.append((int(n), unit, snippet.strip()))
    if not findings:
        return ""
    # 숫자 내림차순 상위 몇 개만 요약
    findings.sort(key=lambda x: x[0], reverse=True)
    top = findings[:3]
    lines = [f"추출: {n}{unit} — {snip}" for n, unit, snip in top]
    return "\n".join(lines)


def answer_with_verification(index_path: str, csv_path: str, question: str, text_col: str = 'content_k', k: int = 8) -> Tuple[str, str]:
    index = load_index(index_path)
    df_all = pd.read_csv(csv_path)
    # 시간 필터 적용(있으면 우선 BM25로 필터 내 검색)
    tf = parse_time_filter(question)
    df = apply_time_filter(df_all, tf)
    if len(df) == 0:
        df = df_all

    if tf:
        # 시간 필터가 있으면 우선 BM25 사용
        bm25 = bm25_corpus_from_df(df)
        scores = bm25.get_scores(_tokenize(question))
        if float(np.max(scores)) > 0:
            ids = list(np.argsort(-scores))[:k]
        else:
            # BM25로 매칭이 전무하면 하이브리드로 폴백
            _qv, ids = search_hybrid(index, df, question, k)
    else:
        _qv, ids = search_hybrid(index, df, question, k)

    ctx = build_context(df, ids, text_col)

    system_answer = (
        "너는 데이터 근거로만 답하는 분석가다. 반드시 다음 지시를 따를 것:\n"
        "1) 질문이 수량/개수라면 숫자만 우선적으로 명시하고, 단위와 근거를 한 줄로 요약.\n"
        "2) 문맥에 여러 숫자가 있으면 질문과 직접적으로 대응되는 항목만 선택. 불명확하면 항목별로 개수 나열.\n"
        "3) 문맥에 전혀 없을 때만 '문서에서 확인 불가'라고 답함.\n"
        "4) 답변은 최대 2문장 내로 간결하게."
    )
    extracted = extract_numeric_facts(ctx)
    extra_hint = f"\n\n[규칙기반_추출_힌트]\n{extracted}" if extracted else ""
    user_answer = f"문맥:\n\n{ctx}{extra_hint}\n\n질문: {question}"
    answer = ask_llm(system_answer, user_answer, ANSWER_MODEL)

    system_judge = (
        "너는 검증자다. 주어진 문맥과 답변을 비교해, 답이 문맥에 의해 지지되는지 판단하라. "
        "결과는 JSON으로만 반환하라. {valid: boolean, reason: string}."
    )
    user_judge = json.dumps({
        "context": ctx,
        "question": question,
        "answer": answer,
    }, ensure_ascii=False)
    verdict = ask_llm(system_judge, user_judge, JUDGE_MODEL)
    return answer, verdict


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--index', default='vector_db_faiss.index')
    p.add_argument('--csv', default='data/merged_articles_translated.csv')
    p.add_argument('--question', required=False)
    args = p.parse_args()

    if not args.question:
        args.question = input('질문을 입력하세요: ').strip()

    ans, ver = answer_with_verification(args.index, args.csv, args.question)
    print('\n[Answer]\n' + ans)
    print('\n[Verdict]\n' + ver)
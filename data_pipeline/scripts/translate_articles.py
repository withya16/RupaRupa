import pandas as pd
import torch
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import time
from tqdm import tqdm
import openai
import os

# NLLB-200 distilled 600M 모델 설정 (content 번역용)
MODEL = "facebook/nllb-200-distilled-600M"
SRC = "ind_Latn"  # 인도네시아어
TGT_KO = "kor_Hang"  # 한국어
TGT_EN = "eng_Latn"  # 영어

# OpenAI API 설정
def setup_openai():
    """OpenAI API 키 설정"""
    # 환경 변수에서 API 키를 가져옵니다
    import os
    api_key = os.getenv('OPENAI_API_KEY', '')
    
    if api_key and api_key != "":
        openai.api_key = api_key
        print("OpenAI API 키가 설정되었습니다. OpenAI를 사용하여 제목을 번역합니다.")
        return True
    else:
        print("OpenAI API 키가 설정되지 않았습니다.")
        print("NLLB 모델을 사용하여 제목을 번역합니다.")
        return False

print("모델 로딩 중...")
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSeq2SeqLM.from_pretrained(
    MODEL,
    dtype=(torch.float16 if torch.cuda.is_available() or torch.backends.mps.is_available() else torch.float32)
).to("cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu"))

# 언어 ID 해결 함수
def resolve_lang_id(tokenizer, code: str) -> int:
    if hasattr(tokenizer, "lang_code_to_id") and code in tokenizer.lang_code_to_id:
        return tokenizer.lang_code_to_id[code]
    if hasattr(tokenizer, "get_lang_id"):
        try:
            return tokenizer.get_lang_id(code)
        except Exception:
            pass
    for cand in (code, f"<<{code}>>", f"__{code}__"):
        tid = tokenizer.convert_tokens_to_ids(cand)
        if tid is not None and tid != tokenizer.unk_token_id:
            return tid
    raise ValueError(f"언어 코드 토큰을 못 찾았습니다: {code}")

def translate_title_with_openai(title, target_language):
    """OpenAI LLM을 사용한 제목 번역 (고유명사 보존)"""
    try:
        if target_language == "korean":
            system_prompt = """당신은 전문 번역가입니다. 인도네시아어 제목을 한국어로 번역하되, 다음 규칙을 반드시 지켜주세요:
1. 고유명사(BPOM, MBG, Indofood, Blackmores, Taiwan, Australia, AS, RI, Jabar, Klaten, Belitung, Surabaya, Komdigi, TNI, Bill Gates, Ramadan, Prop 65, Kratom, Latiao, Reza Gladys, Salmonella, Indonesia, Jakarta, Bandung, Medan, Semarang, Makassar, Palembang, Tangerang, Depok, Bekasi, Bogor, Malang, Yogyakarta, Solo, Surakarta, Balikpapan, Samarinda, Pontianak, Manado, Mataram, Kupang, Jayapura, Ambon, Palu, Kendari, Gorontalo, Mamuju, Palangka Raya, Banjarmasin, Denpasar, Singaraja, Gianyar, Tabanan, Klungkung, Bangli, Karangasem, Jembrana, Buleleng, Badung 등)는 반드시 원래 형태 그대로 유지
2. 자연스러운 한국어로 번역
3. 제목만 번역하고 다른 설명은 추가하지 마세요"""
        else:  # english
            system_prompt = """You are a professional translator. Translate the Indonesian title to English while following these rules:
1. Proper nouns (BPOM, MBG, Indofood, Blackmores, Taiwan, Australia, AS, RI, Jabar, Klaten, Belitung, Surabaya, Komdigi, TNI, Bill Gates, Ramadan, Prop 65, Kratom, Latiao, Reza Gladys, Salmonella, Indonesia, Jakarta, Bandung, Medan, Semarang, Makassar, Palembang, Tangerang, Depok, Bekasi, Bogor, Malang, Yogyakarta, Solo, Surakarta, Balikpapan, Samarinda, Pontianak, Manado, Mataram, Kupang, Jayapura, Ambon, Palu, Kendari, Gorontalo, Mamuju, Palangka Raya, Banjarmasin, Denpasar, Singaraja, Gianyar, Tabanan, Klungkung, Bangli, Karangasem, Jembrana, Buleleng, Badung, etc.) must be kept in their original form
2. Translate to natural English
3. Only translate the title, do not add any other explanations"""
        
        client = openai.OpenAI(api_key=openai.api_key)
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": title}
            ],
            max_tokens=200,
            temperature=0.3
        )
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        print(f"OpenAI 번역 오류: {e}")
        return title  # 오류 시 원문 반환

def translate_nllb(texts, target_lang, max_new_tokens=256, batch_size=4):
    """NLLB 모델을 사용한 번역 함수 (고유명사 보존)"""
    out = []
    if hasattr(tok, "src_lang"):
        tok.src_lang = SRC
    
    # 타겟 언어에 따른 BOS 토큰 설정
    forced_bos_id = resolve_lang_id(tok, target_lang)
    model.config.forced_bos_token_id = forced_bos_id
    
    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i:i+batch_size]
        # 빈 텍스트나 None 처리
        batch_texts = [text if text and str(text).strip() else " " for text in batch_texts]
        
        batch = tok(batch_texts, return_tensors="pt", padding=True, truncation=True, max_length=512).to(model.device)
        
        with torch.inference_mode():
            gen = model.generate(
                **batch,
                max_new_tokens=max_new_tokens,
                num_beams=1,
                do_sample=False,
                use_cache=True,
                early_stopping=True,
                forced_bos_token_id=forced_bos_id,
            )
        translated_batch = tok.batch_decode(gen, skip_special_tokens=True)
        
        # 고유명사 보존 처리 (번역 후 교체)
        for j, (original, translated) in enumerate(zip(batch_texts, translated_batch)):
            # 주요 고유명사들 보존
            proper_nouns = ['BPOM', 'MBG', 'Indofood', 'Blackmores', 'Taiwan', 'Australia', 'AS', 'RI', 'Jabar', 'Klaten', 'Belitung', 'Surabaya', 'Komdigi', 'TNI', 'Bill Gates', 'Ramadan', 'Prop 65', 'Kratom', 'Latiao', 'Reza Gladys', 'Salmonella', 'Indonesia', 'Jakarta', 'Bandung', 'Medan', 'Semarang', 'Makassar', 'Palembang', 'Tangerang', 'Depok', 'Bekasi', 'Bogor', 'Malang', 'Yogyakarta', 'Solo', 'Surakarta', 'Balikpapan', 'Samarinda', 'Pontianak', 'Manado', 'Mataram', 'Kupang', 'Jayapura', 'Ambon', 'Palu', 'Kendari', 'Gorontalo', 'Mamuju', 'Palangka Raya', 'Banjarmasin', 'Denpasar', 'Singaraja', 'Gianyar', 'Tabanan', 'Klungkung', 'Bangli', 'Karangasem', 'Jembrana', 'Buleleng', 'Badung']
            
            for noun in proper_nouns:
                if noun in original:
                    # 원문에 있는 고유명사가 번역문에서 다른 형태로 나타나면 원래 형태로 교체
                    translated = translated.replace(noun.lower(), noun)
                    translated = translated.replace(noun.upper(), noun)
                    translated = translated.replace(noun.title(), noun)
                    translated = translated.replace(noun.capitalize(), noun)
            
            # 특별히 BPOM의 경우 한국어 번역에서도 보존
            if 'BPOM' in original:
                translated = translated.replace('방탄소년단', 'BPOM')
                translated = translated.replace('방탄', 'BPOM')
                translated = translated.replace('BTS', 'BPOM')
                translated = translated.replace('bts', 'BPOM')
                translated = translated.replace('Bts', 'BPOM')
                translated = translated.replace('방탄소년단이', 'BPOM이')
                translated = translated.replace('방탄소년단은', 'BPOM은')
                translated = translated.replace('방탄소년단의', 'BPOM의')
                translated = translated.replace('방탄소년단에', 'BPOM에')
                translated = translated.replace('방탄소년단을', 'BPOM을')
                translated = translated.replace('방탄소년단가', 'BPOM가')
                translated = translated.replace('방탄소년단와', 'BPOM와')
                translated = translated.replace('방탄소년단과', 'BPOM과')
                translated = translated.replace('방탄소년단에서', 'BPOM에서')
                translated = translated.replace('방탄소년단에게', 'BPOM에게')
                translated = translated.replace('방탄소년단에게서', 'BPOM에게서')
                translated = translated.replace('방탄소년단으로', 'BPOM으로')
                translated = translated.replace('방탄소년단로', 'BPOM로')
                translated = translated.replace('방탄소년단까지', 'BPOM까지')
                translated = translated.replace('방탄소년단부터', 'BPOM부터')
                translated = translated.replace('방탄소년단만', 'BPOM만')
                translated = translated.replace('방탄소년단도', 'BPOM도')
                translated = translated.replace('방탄소년단는', 'BPOM는')
            
            translated_batch[j] = translated
        
        out += translated_batch
    return out

def translate_articles():
    """CSV 파일의 title과 content를 번역하여 새로운 컬럼 구조로 저장"""
    
    print("CSV 파일 읽는 중...")
    # 최신 크롤링 파일 사용
    df = pd.read_csv('/Users/withyou/studywithyou/해커톤/cnbc_bpom.cleaned2.csv')
    
    print(f"총 {len(df)}개의 기사를 번역합니다.")
    
    # 1. title을 title_in으로 컬럼명 변경
    df = df.rename(columns={'title': 'title_in'})
    
    # 2. OpenAI API 설정
    use_openai = setup_openai()
    
    # 3. title_in을 한국어로 번역 (title_ko) - OpenAI 사용
    print("\n제목(title_in) 한국어 번역 중...")
    titles = df['title_in'].fillna('').astype(str).tolist()
    title_ko_translations = []
    
    if use_openai:
        for i, title in enumerate(tqdm(titles, desc="제목 한국어 번역 (OpenAI)")):
            translated = translate_title_with_openai(title, "korean")
            title_ko_translations.append(translated)
            time.sleep(0.5)  # API 제한 방지
    else:
        # OpenAI가 없으면 NLLB 사용
        for i in tqdm(range(0, len(titles), 4), desc="제목 한국어 번역 (NLLB)"):
            batch = titles[i:i+4]
            translated_batch = translate_nllb(batch, TGT_KO)
            title_ko_translations.extend(translated_batch)
            time.sleep(0.1)
    
    # 4. title_in을 영어로 번역 (title_en) - OpenAI 사용
    print("\n제목(title_in) 영어 번역 중...")
    title_en_translations = []
    
    if use_openai:
        for i, title in enumerate(tqdm(titles, desc="제목 영어 번역 (OpenAI)")):
            translated = translate_title_with_openai(title, "english")
            title_en_translations.append(translated)
            time.sleep(0.5)  # API 제한 방지
    else:
        # OpenAI가 없으면 NLLB 사용
        for i in tqdm(range(0, len(titles), 4), desc="제목 영어 번역 (NLLB)"):
            batch = titles[i:i+4]
            translated_batch = translate_nllb(batch, TGT_EN)
            title_en_translations.extend(translated_batch)
            time.sleep(0.1)
    
    # 5. content를 영어로 번역 - NLLB 사용
    print("\n내용(content) 영어 번역 중...")
    contents = df['content'].fillna('').astype(str).tolist()
    content_en_translations = []
    
    for i in tqdm(range(0, len(contents), 2), desc="내용 영어 번역 (NLLB)"):
        batch = contents[i:i+2]
        translated_batch = translate_nllb(batch, TGT_EN, max_new_tokens=512)
        content_en_translations.extend(translated_batch)
        time.sleep(0.2)
    
    # 6. 새로운 컬럼들 추가
    df['title_ko'] = title_ko_translations
    df['title_en'] = title_en_translations
    df['content'] = content_en_translations  # content를 영어 번역으로 교체
    
    # 7. 컬럼 순서 재정렬: title_in, title_ko, title_en, content, url, publish_date
    df = df[['title_in', 'title_ko', 'title_en', 'content', 'url', 'publish_date']]
    
    # 8. 결과 저장
    output_path = '/Users/withyou/studywithyou/해커톤/cnbn_bpom_translated.csv'
    df.to_csv(output_path, index=False, encoding='utf-8-sig')
    
    print(f"\n번역 완료!")
    print(f"결과 파일: {output_path}")
    print(f"컬럼 순서: title_in, title_ko, title_en, content, url, publish_date")
    
    # 샘플 결과 출력
    print("\n=== 번역 샘플 ===")
    for i in range(min(3, len(df))):
        print(f"\n기사 {i+1}:")
        print(f"원문 제목: {df.iloc[i]['title_in'][:100]}...")
        print(f"한국어 제목: {df.iloc[i]['title_ko'][:100]}...")
        print(f"영어 제목: {df.iloc[i]['title_en'][:100]}...")
        print(f"게시일: {df.iloc[i]['publish_date']}")
    
    return df

if __name__ == "__main__":
    result = translate_articles()

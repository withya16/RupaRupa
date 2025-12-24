from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import pandas as pd
import time
import re
from urllib.parse import urljoin, urlparse, quote
import requests
from bs4 import BeautifulSoup

class CNNMultiPageCrawler:
    def __init__(self):
        self.base_url = "https://www.cnnindonesia.com"
        self.driver = None
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        })
        
    def setup_driver(self):
        """Chrome 드라이버 설정"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')  # 브라우저 창을 띄우지 않음
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        try:
            self.driver = webdriver.Chrome(options=chrome_options)
            return True
        except Exception as e:
            print(f"Chrome 드라이버 설정 실패: {e}")
            print("Chrome 드라이버가 설치되어 있는지 확인해주세요.")
            return False
    
    def get_search_results_multi_page(self, keyword, max_pages=5, max_articles=50):
        """여러 페이지에서 검색 결과를 가져옵니다."""
        if not self.setup_driver():
            return []
        
        all_article_urls = []
        
        try:
            for page in range(1, max_pages + 1):
                print(f"\n=== 페이지 {page} 처리 중 ===")
                
                # CNN Indonesia 검색 페이지로 이동
                search_url = f"{self.base_url}/search?query={quote(keyword)}&page={page}"
                print(f"검색 URL: {search_url}")
                
                self.driver.get(search_url)
                
                # 페이지 로딩 대기
                time.sleep(5)
                
                # 검색 결과가 로드될 때까지 대기
                try:
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.TAG_NAME, "body"))
                    )
                except TimeoutException:
                    print(f"페이지 {page} 로딩 시간 초과")
                    continue
                
                # 페이지 소스 가져오기
                page_source = self.driver.page_source
                soup = BeautifulSoup(page_source, 'html.parser')
                
                # 검색 결과에서 기사 링크 찾기
                links = soup.find_all('a', href=True)
                page_article_urls = []
                
                for link in links:
                    href = link.get('href')
                    text = link.get_text(strip=True)
                    
                    # 기사 URL 패턴 확인 및 비디오 제외
                    if (href and 
                        re.search(r'/\d{8,14}', href) and
                        'cnnindonesia.com' in href and
                        not any(skip in href for skip in ['/tv/', '/video/', '/foto/']) and  # 비디오, 사진 제외
                        not any(skip in text.lower() for skip in ['video:', 'foto:', 'galeri:', 'infografis:'])):  # 제목에서도 제외
                        
                        if href not in all_article_urls:
                            all_article_urls.append(href)
                            page_article_urls.append(href)
                            print(f"  발견: {href}")
                            print(f"  제목: {text[:50]}...")
                            
                            if len(all_article_urls) >= max_articles:
                                break
                
                print(f"페이지 {page}에서 {len(page_article_urls)}개 기사 발견")
                
                # 더 이상 기사가 없으면 중단
                if not page_article_urls:
                    print(f"페이지 {page}에서 더 이상 기사가 없습니다.")
                    break
                
                # 목표 기사 수에 도달하면 중단
                if len(all_article_urls) >= max_articles:
                    print(f"목표 기사 수 {max_articles}개에 도달했습니다.")
                    break
                
                # 페이지 간 지연
                time.sleep(3)
            
            print(f"\n총 {len(all_article_urls)}개의 기사 URL을 찾았습니다.")
            
        except Exception as e:
            print(f"검색 결과 가져오기 중 오류: {e}")
        finally:
            if self.driver:
                self.driver.quit()
        
        return all_article_urls[:max_articles]  # 최대 개수만큼만 반환
    
    def extract_article_content(self, url):
        """개별 기사에서 내용을 추출합니다."""
        try:
            print(f"기사 처리 중: {url}")
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # 제목 추출
            title = "제목 없음"
            title_selectors = [
                'h1.detail__title',
                'h1.title',
                'h1[class*="title"]',
                'h1',
                '.title',
                '.detail__title'
            ]
            
            for selector in title_selectors:
                title_element = soup.select_one(selector)
                if title_element:
                    title = title_element.get_text(strip=True)
                    if title and len(title) > 5:
                        break
            
            # 본문 추출
            content = "본문 없음"
            content_selectors = [
                'div.detail__body-text',
                'div.detail-text',
                'div.content',
                'div.article-content',
                'div[class*="content"]',
                'div[class*="body"]',
                '.detail__body-text p',
                '.content p'
            ]
            
            content_parts = []
            for selector in content_selectors:
                content_elements = soup.select(selector)
                if content_elements:
                    for element in content_elements:
                        if element.name == 'p':
                            text = element.get_text(strip=True)
                        else:
                            paragraphs = element.find_all('p')
                            if paragraphs:
                                text = ' '.join([p.get_text(strip=True) for p in paragraphs])
                            else:
                                text = element.get_text(strip=True)
                        
                        if text and len(text) > 20:
                            content_parts.append(text)
                    
                    if content_parts:
                        break
            
            if content_parts:
                content = ' '.join(content_parts)
            
            # 게시일 추출 - URL에서 추출
            publish_date = "날짜 없음"
            url_date_match = re.search(r'/(\d{8,14})', url)
            if url_date_match:
                date_str = url_date_match.group(1)
                if len(date_str) >= 8:
                    date_part = date_str[:8]
                    publish_date = f"{date_part[:4]}-{date_part[4:6]}-{date_part[6:8]}"
                    print(f"  URL에서 날짜 추출: {publish_date}")
            
            return {
                'url': url,
                'title': title,
                'content': content,
                'publish_date': publish_date
            }
            
        except Exception as e:
            print(f"기사 추출 중 오류 ({url}): {e}")
            return {
                'url': url,
                'title': "오류",
                'content': "오류",
                'publish_date': "오류"
            }
    
    def crawl_articles(self, keyword, max_pages=5, max_articles=50):
        """여러 페이지에서 키워드로 검색하여 기사들을 크롤링합니다."""
        print(f"'{keyword}' 키워드로 CNN Indonesia {max_pages}페이지 검색 시작...")
        
        # 1. 여러 페이지에서 검색하여 기사 URL 목록 가져오기
        article_urls = self.get_search_results_multi_page(keyword, max_pages, max_articles)
        
        if not article_urls:
            print("검색된 기사가 없습니다.")
            return pd.DataFrame()
        
        # 2. 각 기사 내용 추출
        articles_data = []
        
        print(f"\n총 {len(article_urls)}개 기사 크롤링 시작...")
        
        for i, url in enumerate(article_urls):
            print(f"\n기사 {i+1}/{len(article_urls)} 처리 중...")
            
            article_data = self.extract_article_content(url)
            articles_data.append(article_data)
            
            time.sleep(3)  # 요청 간격 (서버 부하 방지)
        
        # 3. DataFrame 생성
        df = pd.DataFrame(articles_data)
        
        # 4. 결과 저장
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_filename = f"cnn_multipage_{keyword}_{len(df)}articles_{timestamp}.csv"
        df.to_csv(output_filename, index=False, encoding='utf-8-sig')
        
        print(f"\n크롤링 완료!")
        print(f"총 {len(df)}개 기사 수집")
        print(f"결과 파일: {output_filename}")
        
        return df

def main():
    crawler = CNNMultiPageCrawler()
    
    # 키워드 설정
    keyword = "bpom"
    
    print("CNN Indonesia 다중 페이지 크롤러 시작")
    print(f"검색 키워드: {keyword}")
    print("-" * 50)
    
    # 크롤링 실행
    df = crawler.crawl_articles(
        keyword=keyword,
        max_pages=5,        # 검색할 페이지 수
        max_articles=50     # 최대 기사 수
    )
    
    # 결과 미리보기
    if not df.empty:
        print("\n=== 크롤링 결과 미리보기 ===")
        for i, row in df.head(10).iterrows():
            print(f"\n기사 {i+1}:")
            print(f"제목: {row['title'][:100]}...")
            print(f"URL: {row['url']}")
            print(f"게시일: {row['publish_date']}")
            print(f"본문 길이: {len(row['content'])}자")
            print("-" * 50)
    else:
        print("크롤링된 기사가 없습니다.")

if __name__ == "__main__":
    main()

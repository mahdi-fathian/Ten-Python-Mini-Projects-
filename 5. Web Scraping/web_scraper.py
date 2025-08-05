import os
import time
import random
import logging
import re
import sys
from typing import List, Dict, Optional, Union, Any
from dataclasses import dataclass, asdict
from datetime import datetime

import requests
from bs4 import BeautifulSoup
import pandas as pd
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Fix encoding for Windows console
if sys.platform.startswith('win'):
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())

# Set up logging with UTF-8 encoding
class UTF8FileHandler(logging.FileHandler):
    def __init__(self, filename, mode='a', encoding='utf-8', delay=False):
        super().__init__(filename, mode, encoding, delay)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        UTF8FileHandler('web_scraper.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class Article:
    """Data class to store article information."""
    title: str
    description: str
    url: str = ""
    publish_date: str = ""
    author: str = ""
    category: str = "AI"
    tags: List[str] = None
    image_url: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert article to dictionary."""
        return asdict(self)


class DigiatoScraper:
   
    
    def __init__(
        self,
        base_url: str = "https://digiato.com/topic/tech/artificial-intelligence",
        user_agent: str = None,
        timeout: int = 15,
        max_retries: int = 3,
        delay: Union[float, tuple] = (2, 4)
    ):
      
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.delay = delay
        
        # Set default user agent if not provided
        self.user_agent = user_agent or (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        
        # Configure session with retries
        self.session = self._create_session(max_retries)
        
        # Create output directory
        if not os.path.exists('output'):
            os.makedirs('output')
    
    def _create_session(self, max_retries: int = 3) -> requests.Session:
        """Create a requests session with retry strategy."""
        session = requests.Session()
        
        # Configure retry strategy
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )
        
        # Mount the retry strategy to the session
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        # Set default headers
        session.headers.update({
            'User-Agent': self.user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'fa,en-US;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Referer': 'https://www.google.com/',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'cross-site'
        })
        
        return session
    
    def _get_random_delay(self) -> float:
        """Get a random delay between requests."""
        if isinstance(self.delay, (tuple, list)) and len(self.delay) == 2:
            return random.uniform(*self.delay)
        return float(self.delay)
    
    def _make_request(self, url: str, params: dict = None) -> Optional[BeautifulSoup]:
      
        try:
            # Add random delay between requests
            time.sleep(self._get_random_delay())
            
            print(f"🔍 درحال بارگیری: {url}")
            response = self.session.get(
                url,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            return BeautifulSoup(response.content, 'html.parser')
            
        except requests.exceptions.RequestException as e:
            print(f"❌ خطا در بارگیری {url}: {str(e)}")
            return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text."""
        if not text:
            return ""
        
        # Remove extra whitespace and newlines
        text = re.sub(r'\s+', ' ', text.strip())
        # Remove unwanted characters
        text = re.sub(r'[\r\n\t]', ' ', text)
        return text.strip()
    
    def _is_ai_related(self, url: str, title: str) -> bool:
        """Check if article is AI-related."""
        # Check URL patterns
        ai_url_patterns = [
            '/artificial-intelligence/',
            '/ai-',
            '/ai/',
            '/machine-learning/',
            '/deep-learning/',
            '/chatgpt',
            '/openai',
            '/gemini',
            '/claude'
        ]
        
        if any(pattern in url.lower() for pattern in ai_url_patterns):
            return True
        
        # Check title for AI keywords
        ai_keywords = [
            'هوش مصنوعی', 'AI', 'هوش', 'مصنوعی', 'چت بات', 'ChatGPT', 
            'OpenAI', 'گوگل', 'Gemini', 'Claude', 'ربات', 'یادگیری ماشین',
            'machine learning', 'deep learning', 'neural network',
            'ترامپ', 'تراشه', 'پردازش', 'الگوریتم', 'دیپ', 'مدل'
        ]
        
        return any(keyword.lower() in title.lower() for keyword in ai_keywords)
    
    def _extract_articles_from_page(self, soup: BeautifulSoup) -> List[Article]:
        """Extract articles from a page using multiple methods."""
        articles = []
        
        # Method 1: Look for article links
        links = soup.find_all('a', href=True)
        
        for link in links:
            try:
                url = link.get('href', '')
                if not url:
                    continue
                
                # Make URL absolute
                if url.startswith('/'):
                    url = f"https://digiato.com{url}"
                elif not url.startswith(('http://', 'https://')):
                    continue
                
                # Skip non-article links
                skip_patterns = [
                    '/topic/', '/tag/', '/category/', '/page/', '/search/',
                    '/about', '/contact', '/privacy', '/terms', 'copy-rights',
                    'javascript:', 'mailto:', '#', '/author/'
                ]
                
                if any(pattern in url.lower() for pattern in skip_patterns):
                    continue
                
                # Get title
                title = self._clean_text(link.get_text())
                if not title or len(title) < 15:
                    continue
                
                # Check if AI-related
                if not self._is_ai_related(url, title):
                    continue
                
                # Avoid duplicates
                if any(article.url == url for article in articles):
                    continue
                
                print(f"✅ مقاله یافت شد: {title[:60]}...")
                
                # Get description (simple method to avoid too many requests)
                description = self._get_simple_description(link)
                
                article = Article(
                    title=title,
                    description=description,
                    url=url,
                    publish_date=datetime.now().strftime('%Y-%m-%d'),
                    category="هوش مصنوعی"
                )
                
                articles.append(article)
                
            except Exception as e:
                continue
        
        return articles
    
    def _get_simple_description(self, link_element) -> str:
        """Get description from nearby elements without making additional requests."""
        try:
            # Look for description in parent or sibling elements
            parent = link_element.find_parent()
            if parent:
                # Look for paragraph or description elements
                desc_elem = parent.find('p')
                if desc_elem:
                    desc = self._clean_text(desc_elem.get_text())
                    if desc and len(desc) > 20:
                        return desc[:200] + '...' if len(desc) > 200 else desc
                
                # Look for any text content in parent
                parent_text = self._clean_text(parent.get_text())
                if parent_text and len(parent_text) > 50:
                    # Extract meaningful part
                    sentences = parent_text.split('.')
                    for sentence in sentences:
                        if len(sentence.strip()) > 30:
                            return sentence.strip()[:200] + '...'
            
            return ""
            
        except Exception:
            return ""
    
    def scrape_ai_news(self, max_pages: int = 2, max_articles: int = 25) -> List[Article]:
      
        articles = []
        current_page = 1
        
        print(f"🚀 شروع استخراج اخبار هوش مصنوعی (حداکثر {max_articles} مقاله از {max_pages} صفحه)")
        
        while current_page <= max_pages and len(articles) < max_articles:
            # Build URL with pagination
            if current_page == 1:
                url = self.base_url
            else:
                # Try different pagination formats
                url = f"{self.base_url}?page={current_page}"
            
            print(f"\n📄 در حال بررسی صفحه {current_page}...")
            
            # Make the request
            soup = self._make_request(url)
            if not soup:
                print(f"❌ خطا در بارگیری صفحه {current_page}")
                break
            
            # Extract articles from current page
            page_articles = self._extract_articles_from_page(soup)
            
            if not page_articles:
                print(f"⚠️ هیچ مقاله جدیدی در صفحه {current_page} یافت نشد")
                break
            
            # Add unique articles
            for article in page_articles:
                if len(articles) >= max_articles:
                    break
                
                # Check for duplicates
                if not any(existing.url == article.url for existing in articles):
                    articles.append(article)
            
            print(f"✅ {len(page_articles)} مقاله از صفحه {current_page} استخراج شد (مجموع: {len(articles)})")
            
            current_page += 1
        
        print(f"\n🎉 استخراج تکمیل شد! مجموع {len(articles)} مقاله یافت شد.")
        return articles[:max_articles]
    
    @staticmethod
    def save_to_excel(articles: List[Article], filename: str = None) -> bool:
       
        try:
            if not filename:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"output/digiato_ai_news_{timestamp}.xlsx"
            
            # Convert articles to list of dictionaries
            data = []
            for i, article in enumerate(articles, 1):
                data.append({
                    'شماره': i,
                    'عنوان': article.title,
                    'توضیحات': article.description or 'توضیحات در دسترس نیست',
                    'لینک': article.url,
                    'تاریخ استخراج': article.publish_date,
                    'نویسنده': article.author or 'نامشخص',
                    'دسته‌بندی': article.category
                })
            
            # Create DataFrame and save to Excel
            df = pd.DataFrame(data)
            
            # Create Excel writer with formatting
            with pd.ExcelWriter(filename, engine='openpyxl') as writer:
                df.to_excel(writer, index=False, sheet_name='اخبار هوش مصنوعی')
                
                # Get the workbook and worksheet
                workbook = writer.book
                worksheet = writer.sheets['اخبار هوش مصنوعی']
                
                # Adjust column widths
                column_widths = {
                    'A': 8,   # شماره
                    'B': 60,  # عنوان
                    'C': 80,  # توضیحات
                    'D': 50,  # لینک
                    'E': 15,  # تاریخ
                    'F': 20,  # نویسنده
                    'G': 15   # دسته‌بندی
                }
                
                for column, width in column_widths.items():
                    worksheet.column_dimensions[column].width = width
                
                # Set text wrapping for description and title columns
                from openpyxl.styles import Alignment
                for row in range(2, len(data) + 2):
                    worksheet[f'B{row}'].alignment = Alignment(wrap_text=True, vertical='top')
                    worksheet[f'C{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            
            print(f"📊 فایل اکسل ذخیره شد: {filename}")
            return True
            
        except Exception as e:
            print(f"❌ خطا در ذخیره فایل اکسل: {str(e)}")
            return False
    
    @staticmethod
    def save_to_text(articles: List[Article], filename: str = None) -> bool:
       
        try:
            if not filename:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"output/digiato_ai_news_{timestamp}.txt"
            
            with open(filename, 'w', encoding='utf-8') as f:
                f.write("🤖 اخبار هوش مصنوعی از دیجیاتو\n")
                f.write("=" * 80 + "\n")
                f.write(f"تاریخ استخراج: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"تعداد اخبار: {len(articles)}\n")
                f.write("=" * 80 + "\n\n")
                
                for i, article in enumerate(articles, 1):
                    f.write(f"{i}. {article.title}\n")
                    f.write("-" * 70 + "\n")
                    
                    if article.url:
                        f.write(f"🔗 لینک: {article.url}\n")
                    
                    if article.publish_date:
                        f.write(f"📅 تاریخ: {article.publish_date}\n")
                    
                    if article.author:
                        f.write(f"✍️ نویسنده: {article.author}\n")
                    
                    f.write("\n")
                    
                    if article.description:
                        f.write(f"📄 توضیحات:\n{article.description}\n")
                    else:
                        f.write("📄 توضیحات: در دسترس نیست\n")
                    
                    if article.tags:
                        f.write(f"🏷️ برچسب‌ها: {', '.join(article.tags)}\n")
                    
                    f.write("\n" + "=" * 80 + "\n\n")
            
            print(f"📝 فایل متنی ذخیره شد: {filename}")
            return True
            
        except Exception as e:
            print(f"❌ خطا در ذخیره فایل متنی: {str(e)}")
            return False


def main():
   
    print("🤖 دیجیاتو اسکرپر هوش مصنوعی")
    print("=" * 60)
    
    # Create a scraper instance
    scraper = DigiatoScraper()
    
    # Scrape AI news
    articles = scraper.scrape_ai_news(max_pages=2, max_articles=20)
    
    if not articles:
        print("❌ هیچ خبری یافت نشد!")
        return
    
    print(f"\n🎉 {len(articles)} خبر با موفقیت استخراج شد!")
    
    # Save to Excel
    if scraper.save_to_excel(articles):
        print("✅ فایل اکسل با موفقیت ذخیره شد")
    
    # Save to text file
    if scraper.save_to_text(articles):
        print("✅ فایل متنی با موفقیت ذخیره شد")
    
    # Display sample articles
    print("\n📋 نمونه اخبار:")
    print("-" * 60)
    for i, article in enumerate(articles[:5], 1):
        print(f"{i}. {article.title}")
        if article.description:
            desc = article.description[:100] + "..." if len(article.description) > 100 else article.description
            print(f"   💬 {desc}")
        print(f"   🔗 {article.url}")
        print()
    
    print("\n✨ تمام فایل‌ها در پوشه 'output' ذخیره شدند")


if __name__ == "__main__":
    main()




































































































































































































# import os
# import time
# import random
# import logging
# import re
# from typing import List, Dict, Optional, Union, Any
# from dataclasses import dataclass, asdict

# import requests
# from bs4 import BeautifulSoup
# import pandas as pd
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # Set up logging
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     handlers=[
#         logging.FileHandler('web_scraper.log'),
#         logging.StreamHandler()
#     ]
# )
# logger = logging.getLogger(__name__)

# @dataclass
# class Article:
#     """Data class to store article information."""
#     title: str
#     description: str
#     url: str = ""
#     publish_date: str = ""
#     author: str = ""
#     category: str = "AI"
#     tags: List[str] = None
#     image_url: str = ""
    
#     def to_dict(self) -> Dict[str, Any]:
#         """Convert article to dictionary."""
#         return asdict(self)


# class DigiatoScraper:
#     """
#     A web scraper for Digiato's AI news section.
    
#     This class provides methods to scrape AI-related news articles from Digiato,
#     with support for pagination and data export.
#     """
    
#     def __init__(
#         self,
#         base_url: str = "https://digiato.com/topic/tech/artificial-intelligence",
#         user_agent: str = None,
#         timeout: int = 15,
#         max_retries: int = 3,
#         delay: Union[float, tuple] = (2, 4)
#     ):
#         """
#         Initialize the scraper.
        
#         Args:
#             base_url: Base URL of the Digiato AI section
#             user_agent: User agent string for requests
#             timeout: Request timeout in seconds
#             max_retries: Maximum number of retries for failed requests
#             delay: Delay between requests in seconds (can be a range for random delay)
#         """
#         self.base_url = base_url.rstrip('/')
#         self.timeout = timeout
#         self.delay = delay
        
#         # Set default user agent if not provided
#         self.user_agent = user_agent or (
#             "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
#             "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
#         )
        
#         # Configure session with retries
#         self.session = self._create_session(max_retries)
    
#     def _create_session(self, max_retries: int = 3) -> requests.Session:
#         """Create a requests session with retry strategy."""
#         session = requests.Session()
        
#         # Configure retry strategy
#         retry_strategy = Retry(
#             total=max_retries,
#             backoff_factor=1,
#             status_forcelist=[429, 500, 502, 503, 504],
#             allowed_methods=["GET", "POST"]
#         )
        
#         # Mount the retry strategy to the session
#         adapter = HTTPAdapter(max_retries=retry_strategy)
#         session.mount("http://", adapter)
#         session.mount("https://", adapter)
        
#         # Set default headers
#         session.headers.update({
#             'User-Agent': self.user_agent,
#             'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
#             'Accept-Language': 'fa,en-US;q=0.9,en;q=0.8',
#             'Accept-Encoding': 'gzip, deflate, br',
#             'Referer': 'https://www.google.com/',
#             'DNT': '1',
#             'Connection': 'keep-alive',
#             'Upgrade-Insecure-Requests': '1',
#             'Sec-Fetch-Dest': 'document',
#             'Sec-Fetch-Mode': 'navigate',
#             'Sec-Fetch-Site': 'cross-site'
#         })
        
#         return session
    
#     def _get_random_delay(self) -> float:
#         """Get a random delay between requests."""
#         if isinstance(self.delay, (tuple, list)) and len(self.delay) == 2:
#             return random.uniform(*self.delay)
#         return float(self.delay)
    
#     def _make_request(self, url: str, params: dict = None) -> Optional[BeautifulSoup]:
#         """
#         Make an HTTP request and return a BeautifulSoup object.
        
#         Args:
#             url: URL to request
#             params: Query parameters
            
#         Returns:
#             BeautifulSoup object or None if request fails
#         """
#         try:
#             # Add random delay between requests
#             time.sleep(self._get_random_delay())
            
#             logger.info(f"Fetching URL: {url}")
#             response = self.session.get(
#                 url,
#                 params=params,
#                 timeout=self.timeout
#             )
#             response.raise_for_status()
            
#             return BeautifulSoup(response.content, 'html.parser')
            
#         except requests.exceptions.RequestException as e:
#             logger.error(f"Request failed for {url}: {str(e)}")
#             return None
    
#     def _clean_text(self, text: str) -> str:
#         """Clean and normalize text."""
#         if not text:
#             return ""
        
#         # Remove extra whitespace and newlines
#         text = re.sub(r'\s+', ' ', text.strip())
#         # Remove unwanted characters
#         text = re.sub(r'[\r\n\t]', ' ', text)
#         return text.strip()
    
#     def _parse_article_link(self, link_tag) -> Optional[Article]:
#         """
#         Parse an article link and extract relevant information.
        
#         Args:
#             link_tag: BeautifulSoup tag containing article link
            
#         Returns:
#             Article object or None if parsing fails
#         """
#         try:
#             # Get the URL
#             url = link_tag.get('href', '')
#             if not url:
#                 return None
            
#             # Make sure URL is absolute
#             if url.startswith('/'):
#                 url = f"https://digiato.com{url}"
#             elif not url.startswith(('http://', 'https://')):
#                 url = f"https://digiato.com/{url}"
            
#             # Get the title (link text)
#             title = self._clean_text(link_tag.get_text())
#             if not title or len(title) < 10:  # Skip very short titles
#                 return None
            
#             # Skip category links and other non-article links
#             if '/topic/' in url or '/tag/' in url or '/category/' in url:
#                 return None
            
#             # Only include AI-related articles
#             if not any(keyword in url.lower() for keyword in ['artificial-intelligence', 'ai-', '/ai/', 'machine-learning', 'deep-learning']):
#                 return None
            
#             logger.info(f"Found article: {title[:50]}...")
            
#             # Try to get description by visiting the article page
#             description = self._get_article_description(url)
            
#             article = Article(
#                 title=title,
#                 description=description,
#                 url=url
#             )
            
#             return article
            
#         except Exception as e:
#             logger.error(f"Error parsing article link: {str(e)}")
#             return None
    
#     def _get_article_description(self, url: str) -> str:
#         """Get article description from the article page."""
#         try:
#             soup = self._make_request(url)
#             if not soup:
#                 return ""
            
#             # Try different selectors for description/excerpt
#             description_selectors = [
#                 'meta[property="og:description"]',
#                 'meta[name="description"]',
#                 '.post-excerpt',
#                 '.entry-content p:first-child',
#                 '.content p:first-child',
#                 'article p:first-child'
#             ]
            
#             for selector in description_selectors:
#                 desc_elem = soup.select_one(selector)
#                 if desc_elem:
#                     if desc_elem.name == 'meta':
#                         desc = desc_elem.get('content', '')
#                     else:
#                         desc = desc_elem.get_text()
                    
#                     desc = self._clean_text(desc)
#                     if desc and len(desc) > 20:
#                         return desc[:300] + '...' if len(desc) > 300 else desc
            
#             return ""
            
#         except Exception as e:
#             logger.error(f"Error getting description for {url}: {str(e)}")
#             return ""
    
#     def scrape_ai_news(self, max_pages: int = 3, max_articles: int = 50) -> List[Article]:
#         """
#         Scrape AI news articles from Digiato.
        
#         Args:
#             max_pages: Maximum number of pages to scrape
#             max_articles: Maximum number of articles to collect
            
#         Returns:
#             List of Article objects
#         """
#         articles = []
#         current_page = 1
        
#         while current_page <= max_pages and len(articles) < max_articles:
#             # Build URL with pagination
#             if current_page == 1:
#                 url = self.base_url
#             else:
#                 url = f"{self.base_url}/page/{current_page}"
            
#             # Make the request
#             soup = self._make_request(url)
#             if not soup:
#                 logger.warning(f"Failed to fetch page {current_page}")
#                 break
            
#             # Find all article links
#             # Look for links that point to articles
#             article_links = soup.find_all('a', href=True)
            
#             if not article_links:
#                 logger.warning(f"No links found on page {current_page}")
#                 break
            
#             logger.info(f"Found {len(article_links)} links on page {current_page}")
            
#             # Parse each link to see if it's an article
#             page_articles = []
#             for link_tag in article_links:
#                 if len(articles) >= max_articles:
#                     break
                    
#                 article = self._parse_article_link(link_tag)
#                 if article:
#                     # Check for duplicates
#                     if not any(existing.url == article.url for existing in articles + page_articles):
#                         page_articles.append(article)
            
#             if not page_articles:
#                 logger.warning(f"No valid articles found on page {current_page}")
#                 # Try alternative scraping method
#                 page_articles = self._alternative_scraping(soup)
            
#             articles.extend(page_articles)
#             logger.info(f"Collected {len(page_articles)} articles from page {current_page} (Total: {len(articles)})")
            
#             current_page += 1
        
#         return articles[:max_articles]  # Ensure we don't exceed max_articles
    
#     def _alternative_scraping(self, soup) -> List[Article]:
#         """Alternative method to scrape articles from the page content."""
#         articles = []
        
#         try:
#             # Look for text patterns that indicate article titles
#             text_content = soup.get_text()
            
#             # Find lines that look like article titles (contain Persian text and are long enough)
#             lines = text_content.split('\n')
            
#             for i, line in enumerate(lines):
#                 line = self._clean_text(line)
                
#                 # Skip short lines or lines that look like navigation/menu items
#                 if len(line) < 20 or len(line) > 200:
#                     continue
                
#                 # Look for AI-related keywords in Persian
#                 ai_keywords = ['هوش مصنوعی', 'AI', 'چت بات', 'ChatGPT', 'گوگل', 'هوش', 'مصنوعی', 'ربات', 'یادگیری ماشین']
                
#                 if any(keyword in line for keyword in ai_keywords):
#                     # Try to find a description in the next few lines
#                     description = ""
#                     for j in range(i+1, min(i+4, len(lines))):
#                         next_line = self._clean_text(lines[j])
#                         if len(next_line) > 30 and len(next_line) < 300:
#                             description = next_line
#                             break
                    
#                     article = Article(
#                         title=line,
#                         description=description,
#                         url=self.base_url  # Default URL since we can't extract specific URLs
#                     )
                    
#                     articles.append(article)
                    
#                     if len(articles) >= 10:  # Limit for alternative method
#                         break
            
#         except Exception as e:
#             logger.error(f"Error in alternative scraping: {str(e)}")
        
#         return articles
    
#     @staticmethod
#     def save_to_excel(articles: List[Article], filename: str) -> bool:
#         """
#         Save articles to an Excel file.
        
#         Args:
#             articles: List of Article objects
#             filename: Output Excel filename
            
#         Returns:
#             True if successful, False otherwise
#         """
#         try:
#             # Convert articles to list of dictionaries
#             data = []
#             for i, article in enumerate(articles, 1):
#                 article_dict = article.to_dict()
#                 article_dict['شماره'] = i
#                 # Reorder columns for better display
#                 ordered_dict = {
#                     'شماره': article_dict['شماره'],
#                     'عنوان': article_dict['title'],
#                     'توضیحات': article_dict['description'],
#                     'لینک': article_dict['url'],
#                     'تاریخ انتشار': article_dict['publish_date'],
#                     'نویسنده': article_dict['author'],
#                     'دسته‌بندی': article_dict['category']
#                 }
#                 data.append(ordered_dict)
            
#             # Create DataFrame and save to Excel
#             df = pd.DataFrame(data)
            
#             # Create Excel writer with formatting
#             with pd.ExcelWriter(filename, engine='openpyxl') as writer:
#                 df.to_excel(writer, index=False, sheet_name='اخبار هوش مصنوعی')
                
#                 # Get the workbook and worksheet
#                 workbook = writer.book
#                 worksheet = writer.sheets['اخبار هوش مصنوعی']
                
#                 # Adjust column widths
#                 column_widths = {
#                     'A': 8,   # شماره
#                     'B': 50,  # عنوان
#                     'C': 80,  # توضیحات
#                     'D': 40,  # لینک
#                     'E': 15,  # تاریخ انتشار
#                     'F': 20,  # نویسنده
#                     'G': 15   # دسته‌بندی
#                 }
                
#                 for column, width in column_widths.items():
#                     worksheet.column_dimensions[column].width = width
                
#                 # Set text wrapping for description column
#                 from openpyxl.styles import Alignment
#                 for row in range(2, len(data) + 2):
#                     worksheet[f'C{row}'].alignment = Alignment(wrap_text=True, vertical='top')
            
#             logger.info(f"Saved {len(articles)} articles to {filename}")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error saving to Excel: {str(e)}")
#             return False
    
#     @staticmethod
#     def save_to_text(articles: List[Article], filename: str) -> bool:
#         """
#         Save articles to a text file.
        
#         Args:
#             articles: List of Article objects
#             filename: Output text filename
            
#         Returns:
#             True if successful, False otherwise
#         """
#         try:
#             with open(filename, 'w', encoding='utf-8') as f:
#                 f.write("اخبار هوش مصنوعی از دیجیاتو\n")
#                 f.write("=" * 80 + "\n\n")
                
#                 for i, article in enumerate(articles, 1):
#                     f.write(f"{i}. {article.title}\n")
#                     f.write("-" * 60 + "\n")
                    
#                     if article.url and article.url != "":
#                         f.write(f"لینک: {article.url}\n")
                    
#                     if article.publish_date:
#                         f.write(f"تاریخ انتشار: {article.publish_date}\n")
#                     if article.author:
#                         f.write(f"نویسنده: {article.author}\n")
                    
#                     f.write("\n")
                    
#                     if article.description:
#                         f.write(f"توضیحات:\n{article.description}\n")
                    
#                     if article.tags:
#                         f.write(f"برچسب‌ها: {', '.join(article.tags)}\n")
                    
#                     f.write("\n" + "=" * 80 + "\n\n")
            
#             logger.info(f"Saved {len(articles)} articles to {filename}")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error saving to text file: {str(e)}")
#             return False


# def main():
#     """Example usage of the DigiatoScraper class."""
#     print("🤖 دیجیاتو اسکرپر هوش مصنوعی")
#     print("=" * 50)
    
#     # Create a scraper instance
#     scraper = DigiatoScraper()
    
#     # Scrape AI news
#     print("در حال استخراج اخبار هوش مصنوعی از دیجیاتو...")
#     articles = scraper.scrape_ai_news(max_pages=3, max_articles=20)
    
#     if not articles:
#         print("❌ هیچ خبری یافت نشد!")
#         return
    
#     print(f"✅ {len(articles)} خبر با موفقیت استخراج شد!")
    
#     # Save to Excel
#     excel_file = "digiato_ai_news.xlsx"
#     if scraper.save_to_excel(articles, excel_file):
#         print(f"📊 اخبار در فایل {excel_file} ذخیره شد")
    
#     # Save to text file
#     text_file = "digiato_ai_news.txt"
#     if scraper.save_to_text(articles, text_file):
#         print(f"📝 اخبار در فایل {text_file} ذخیره شد")
    
#     # Display sample articles
#     print("\n🔍 نمونه اخبار:")
#     print("-" * 50)
#     for i, article in enumerate(articles[:3], 1):
#         print(f"{i}. {article.title}")
#         if article.description:
#             desc = article.description[:100] + "..." if len(article.description) > 100 else article.description
#             print(f"   📄 {desc}")
#         if article.url:
#             print(f"   🔗 {article.url}")
#         print()


# if __name__ == "__main__":
#     main()



































































































































# import os
# import time
# import random
# import logging
# from typing import List, Dict, Optional, Union, Any
# from dataclasses import dataclass, asdict

# import requests
# from bs4 import BeautifulSoup
# import pandas as pd
# from requests.adapters import HTTPAdapter
# from urllib3.util.retry import Retry

# # Set up logging
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(levelname)s - %(message)s',
#     handlers=[
#         logging.FileHandler('web_scraper.log'),
#         logging.StreamHandler()
#     ]
# )
# logger = logging.getLogger(__name__)

# @dataclass
# class Article:
#     """Data class to store article information."""
#     title: str
#     description: str
#     url: str = ""
#     publish_date: str = ""
#     author: str = ""
#     category: str = "AI"
#     tags: List[str] = None
#     image_url: str = ""
    
#     def to_dict(self) -> Dict[str, Any]:
#         """Convert article to dictionary."""
#         return asdict(self)


# class DigiatoScraper:
#     """
#     A web scraper for Digiato's AI news section.
    
#     This class provides methods to scrape AI-related news articles from Digiato,
#     with support for pagination and data export.
#     """
    
#     def __init__(
#         self,
#         base_url: str = "https://digiato.com/topic/tech/artificial-intelligence",
#         user_agent: str = None,
#         timeout: int = 10,
#         max_retries: int = 3,
#         delay: Union[float, tuple] = (1, 3)
#     ):
#         """
#         Initialize the scraper.
        
#         Args:
#             base_url: Base URL of the Digiato AI section
#             user_agent: User agent string for requests
#             timeout: Request timeout in seconds
#             max_retries: Maximum number of retries for failed requests
#             delay: Delay between requests in seconds (can be a range for random delay)
#         """
#         self.base_url = base_url.rstrip('/')
#         self.timeout = timeout
#         self.delay = delay
        
#         # Set default user agent if not provided
#         self.user_agent = user_agent or (
#             "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
#             "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
#         )
        
#         # Configure session with retries
#         self.session = self._create_session(max_retries)
    
#     def _create_session(self, max_retries: int = 3) -> requests.Session:
#         """Create a requests session with retry strategy."""
#         session = requests.Session()
        
#         # Configure retry strategy
#         retry_strategy = Retry(
#             total=max_retries,
#             backoff_factor=1,
#             status_forcelist=[429, 500, 502, 503, 504],
#             allowed_methods=["GET", "POST"]
#         )
        
#         # Mount the retry strategy to the session
#         adapter = HTTPAdapter(max_retries=retry_strategy)
#         session.mount("http://", adapter)
#         session.mount("https://", adapter)
        
#         # Set default headers
#         session.headers.update({
#             'User-Agent': self.user_agent,
#             'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
#             'Accept-Language': 'en-US,en;q=0.5',
#             'Referer': 'https://www.google.com/',
#             'DNT': '1',
#             'Connection': 'keep-alive',
#             'Upgrade-Insecure-Requests': '1'
#         })
        
#         return session
    
#     def _get_random_delay(self) -> float:
#         """Get a random delay between requests."""
#         if isinstance(self.delay, (tuple, list)) and len(self.delay) == 2:
#             return random.uniform(*self.delay)
#         return float(self.delay)
    
#     def _make_request(self, url: str, params: dict = None) -> Optional[BeautifulSoup]:
#         """
#         Make an HTTP request and return a BeautifulSoup object.
        
#         Args:
#             url: URL to request
#             params: Query parameters
            
#         Returns:
#             BeautifulSoup object or None if request fails
#         """
#         try:
#             # Add random delay between requests
#             time.sleep(self._get_random_delay())
            
#             logger.info(f"Fetching URL: {url}")
#             response = self.session.get(
#                 url,
#                 params=params,
#                 timeout=self.timeout
#             )
#             response.raise_for_status()
            
#             return BeautifulSoup(response.text, 'lxml')
            
#         except requests.exceptions.RequestException as e:
#             logger.error(f"Request failed for {url}: {str(e)}")
#             return None
    
#     def _parse_article(self, article_tag) -> Optional[Article]:
#         """
#         Parse an article tag and extract relevant information.
        
#         Args:
#             article_tag: BeautifulSoup tag containing article data
            
#         Returns:
#             Article object or None if parsing fails
#         """
#         try:
#             # Try different selectors for title
#             title_elem = article_tag.find(['h2', 'h3', 'h4', 'a'], class_=True)
#             if not title_elem:
#                 title_elem = article_tag.find(['h2', 'h3', 'h4', 'a'])
            
#             if not title_elem:
#                 logger.warning("Could not find title element in article")
#                 return None
            
#             title = title_elem.get_text(strip=True)
            
#             # Get article URL
#             link = title_elem.get('href')
#             if link and not link.startswith(('http://', 'https://')):
#                 link = f"https://digiato.com{link}" if link.startswith('/') else f"{self.base_url}/{link}"
            
#             # Get description
#             desc_elem = article_tag.find('p') or article_tag.find('div', class_='excerpt')
#             description = desc_elem.get_text(strip=True) if desc_elem else ""
            
#             # Get image URL if available
#             img_elem = article_tag.find('img')
#             image_url = img_elem.get('src') if img_elem and img_elem.has_attr('src') else ""
            
#             # Create article object
#             article = Article(
#                 title=title,
#                 description=description,
#                 url=link,
#                 image_url=image_url
#             )
            
#             # Try to get additional metadata
#             meta_elem = article_tag.find('div', class_='meta')
#             if meta_elem:
#                 # Try to extract author and date
#                 author_elem = meta_elem.find('a', class_='author')
#                 date_elem = meta_elem.find('time')
                
#                 if author_elem:
#                     article.author = author_elem.get_text(strip=True)
#                 if date_elem and date_elem.has_attr('datetime'):
#                     article.publish_date = date_elem['datetime']
            
#             return article
            
#         except Exception as e:
#             logger.error(f"Error parsing article: {str(e)}")
#             return None
    
#     def scrape_ai_news(self, page: int = 1, max_pages: int = 1) -> List[Article]:
#         """
#         Scrape AI news articles from Digiato.
        
#         Args:
#             page: Starting page number
#             max_pages: Maximum number of pages to scrape
            
#         Returns:
#             List of Article objects
#         """
#         articles = []
#         current_page = page
        
#         while current_page < page + max_pages:
#             # Build URL with pagination
#             url = f"{self.base_url}/page/{current_page}" if current_page > 1 else self.base_url
            
#             # Make the request
#             soup = self._make_request(url)
#             if not soup:
#                 logger.warning(f"Failed to fetch page {current_page}")
#                 break
            
#             # Find all article elements
#             article_tags = soup.find_all('article') or soup.find_all('div', class_='article')
#             if not article_tags:
#                 logger.warning(f"No articles found on page {current_page}")
#                 break
            
#             logger.info(f"Found {len(article_tags)} articles on page {current_page}")
            
#             # Parse each article
#             page_articles = []
#             for tag in article_tags:
#                 article = self._parse_article(tag)
#                 if article:
#                     page_articles.append(article)
            
#             articles.extend(page_articles)
#             logger.info(f"Parsed {len(page_articles)} articles from page {current_page}")
            
#             # Check if there's a next page
#             next_page = soup.find('a', class_='next')
#             if not next_page or current_page >= page + max_pages - 1:
#                 break
                
#             current_page += 1
        
#         return articles
    
#     @staticmethod
#     def save_to_excel(articles: List[Article], filename: str) -> bool:
#         """
#         Save articles to an Excel file.
        
#         Args:
#             articles: List of Article objects
#             filename: Output Excel filename
            
#         Returns:
#             True if successful, False otherwise
#         """
#         try:
#             # Convert articles to list of dictionaries
#             data = [article.to_dict() for article in articles]
            
#             # Create DataFrame and save to Excel
#             df = pd.DataFrame(data)
#             df.to_excel(filename, index=False, engine='openpyxl')
            
#             logger.info(f"Saved {len(articles)} articles to {filename}")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error saving to Excel: {str(e)}")
#             return False
    
#     @staticmethod
#     def save_to_text(articles: List[Article], filename: str) -> bool:
#         """
#         Save articles to a text file.
        
#         Args:
#             articles: List of Article objects
#             filename: Output text filename
            
#         Returns:
#             True if successful, False otherwise
#         """
#         try:
#             with open(filename, 'w', encoding='utf-8') as f:
#                 for i, article in enumerate(articles, 1):
#                     f.write(f"Article {i}: {article.title}\n")
#                     f.write(f"=" * 80 + "\n")
#                     f.write(f"URL: {article.url}\n")
                    
#                     if article.publish_date:
#                         f.write(f"Published: {article.publish_date}\n")
#                     if article.author:
#                         f.write(f"Author: {article.author}\n")
                    
#                     f.write("\n")
#                     f.write(f"{article.description}\n\n")
                    
#                     if article.tags:
#                         f.write(f"Tags: {', '.join(article.tags)}\n")
                    
#                     f.write("\n\n")
            
#             logger.info(f"Saved {len(articles)} articles to {filename}")
#             return True
            
#         except Exception as e:
#             logger.error(f"Error saving to text file: {str(e)}")
#             return False


# def main():
#     """Example usage of the DigiatoScraper class."""
#     # Create a scraper instance
#     scraper = DigiatoScraper()
    
#     # Scrape the first 2 pages of AI news
#     print("Scraping AI news from Digiato...")
#     articles = scraper.scrape_ai_news(page=1, max_pages=2)
    
#     if not articles:
#         print("No articles found!")
#         return
    
#     print(f"\nSuccessfully scraped {len(articles)} articles!")
    
#     # Save to Excel
#     excel_file = "digiato_ai_news.xlsx"
#     if scraper.save_to_excel(articles, excel_file):
#         print(f"\nArticles saved to {excel_file}")
    
#     # Save to text file
#     text_file = "digiato_ai_news.txt"
#     if scraper.save_to_text(articles, text_file):
#         print(f"Articles saved to {text_file}")
    
#     # Display a sample article
#     if articles:
#         print("\nSample Article:")
#         print("=" * 80)
#         print(f"Title: {articles[0].title}")
#         print(f"URL: {articles[0].url}")
#         if articles[0].publish_date:
#             print(f"Published: {articles[0].publish_date}")
#         if articles[0].author:
#             print(f"Author: {articles[0].author}")
#         print(f"\n{articles[0].description}")


# if __name__ == "__main__":
#     main()

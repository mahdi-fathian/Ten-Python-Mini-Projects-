"""
News API Analyzer
Module for fetching and analyzing news using NewsAPI
"""

import os
import json
import time
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Union, Any, Tuple
from dataclasses import dataclass, asdict, field
from pathlib import Path

import requests
import pandas as pd
from dotenv import load_dotenv
from textblob import TextBlob
from wordcloud import WordCloud

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler('news_analyzer.log', encoding='utf-8'), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

BASE_URL = "https://newsapi.org/v2/"
DEFAULT_CACHE_EXPIRY = 3600

@dataclass
class Article:
    source: str
    author: str
    title: str
    description: str
    url: str
    url_to_image: str
    published_at: str
    content: str
    sentiment: Optional[float] = None
    sentiment_label: Optional[str] = None
    keywords: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class NewsAnalyzer:
    def __init__(self, api_key: Optional[str] = None, cache_expiry: int = DEFAULT_CACHE_EXPIRY):
        self.api_key = api_key or os.getenv('NEWS_API_KEY')
        if not self.api_key:
            raise ValueError("API key not found. Please set NEWS_API_KEY in .env file.")
        self.cache_expiry = cache_expiry
        self.cache: Dict[str, Tuple[float, Any]] = {}
        self.session = requests.Session()
        self.session.headers.update({'User-Agent': 'NewsAPIAnalyzer/1.0', 'X-Api-Key': self.api_key})

    def _make_request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{BASE_URL}{endpoint}"
        cache_key = f"{endpoint}?{'&'.join(f'{k}={v}' for k, v in sorted(params.items()))}"
        current_time = time.time()
        if cache_key in self.cache:
            timestamp, data = self.cache[cache_key]
            if current_time - timestamp < self.cache_expiry:
                logger.debug(f"Cache hit for {cache_key}")
                return data
        try:
            logger.info(f"Requesting {endpoint} with params: {params}")
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            self.cache[cache_key] = (current_time, data)
            return data
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            if hasattr(e, 'response') and e.response is not None:
                logger.error(f"Response: {e.response.text}")
            raise

    def get_top_headlines(self, query: Optional[str] = None, category: Optional[str] = None,
                         country: str = 'us', page_size: int = 10, page: int = 1) -> List[Article]:
        params = {'country': country, 'pageSize': min(max(1, page_size), 100), 'page': max(1, page)}
        if query:
            params['q'] = query
        if category:
            params['category'] = category.lower()
        try:
            data = self._make_request('top-headlines', params)
            return [self._parse_article(article) for article in data.get('articles', [])]
        except Exception as e:
            logger.error(f"Failed to fetch top headlines: {str(e)}")
            return []

    def search_news(self, query: str, from_date: Optional[Union[str, datetime]] = None,
                    to_date: Optional[Union[str, datetime]] = None, language: str = 'en',
                    sort_by: str = 'publishedAt', page_size: int = 10, page: int = 1,
                    domains: Optional[List[str]] = None, exclude_domains: Optional[List[str]] = None) -> List[Article]:
        params = {'q': query, 'language': language, 'sortBy': sort_by,
                  'pageSize': min(max(1, page_size), 100), 'page': max(1, page)}
        if from_date:
            if isinstance(from_date, datetime):
                from_date = from_date.strftime('%Y-%m-%d')
            params['from'] = from_date
        if to_date:
            if isinstance(to_date, datetime):
                to_date = to_date.strftime('%Y-%m-%d')
            params['to'] = to_date
        if domains:
            params['domains'] = ','.join(domains)
        if exclude_domains:
            params['excludeDomains'] = ','.join(exclude_domains)
        try:
            data = self._make_request('everything', params)
            return [self._parse_article(article) for article in data.get('articles', [])]
        except Exception as e:
            logger.error(f"Failed to search news: {str(e)}")
            return []

    def _parse_article(self, article_data: Dict[str, Any]) -> Article:
        return Article(
            source=article_data.get('source', {}).get('name', 'Unknown'),
            author=article_data.get('author', 'Unknown'),
            title=article_data.get('title', ''),
            description=article_data.get('description', ''),
            url=article_data.get('url', ''),
            url_to_image=article_data.get('urlToImage', ''),
            published_at=article_data.get('publishedAt', ''),
            content=article_data.get('content', '')
        )

    def analyze_sentiment(self, text: str) -> Tuple[float, str]:
        if not text or not text.strip():
            return 0.0, 'neutral'
        blob = TextBlob(text)
        polarity = blob.sentiment.polarity
        if polarity > 0.1:
            label = 'positive'
        elif polarity < -0.1:
            label = 'negative'
        else:
            label = 'neutral'
        return polarity, label

    def analyze_articles(self, articles: List[Article]) -> List[Article]:
        for article in articles:
            title_polarity, title_label = self.analyze_sentiment(article.title)
            desc_polarity, desc_label = self.analyze_sentiment(article.description)
            avg_polarity = (title_polarity + desc_polarity) / 2
            article.sentiment = avg_polarity
            article.sentiment_label = 'positive' if avg_polarity > 0.05 else 'negative' if avg_polarity < -0.05 else 'neutral'
            text = f"{article.title} {article.description}".lower()
            words = [word for word in text.split() if len(word) > 3]
            word_counts = {}
            for word in words:
                if word not in {'this', 'that', 'with', 'from', 'your', 'have', 'they', 'their', 'what', 'when'}:
                    word_counts[word] = word_counts.get(word, 0) + 1
            article.keywords = sorted(word_counts, key=word_counts.get, reverse=True)[:5]
        return articles

    def generate_wordcloud(self, articles: List[Article], output_path: str, width: int = 800,
                          height: int = 600, background_color: str = 'white', max_words: int = 200) -> bool:
        try:
            text = ' '.join(f"{article.title} {article.description}" for article in articles
                            if article.title and article.description)
            if not text.strip():
                logger.warning("No text available to generate word cloud")
                return False
            wordcloud = WordCloud(width=width, height=height, background_color=background_color,
                                  max_words=max_words, contour_width=3, contour_color='steelblue').generate(text)
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            wordcloud.to_file(str(output_path))
            logger.info(f"Word cloud saved to {output_path}")
            return True
        except Exception as e:
            logger.error(f"Failed to generate word cloud: {str(e)}")
            return False

    def save_to_csv(self, articles: List[Article], filepath: str) -> bool:
        try:
            data = [article.to_dict() for article in articles]
            df = pd.DataFrame(data)
            if 'source' in df.columns:
                df['source_name'] = df['source'].apply(lambda x: x.get('name', '') if isinstance(x, dict) else '')
                df.drop('source', axis=1, inplace=True)
            filepath = Path(filepath)
            filepath.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(filepath, index=False, encoding='utf-8-sig')
            logger.info(f"Saved {len(articles)} articles to {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save to CSV: {str(e)}")
            return False

    def save_to_json(self, articles: List[Article], filepath: str) -> bool:
        try:
            data = [article.to_dict() for article in articles]
            filepath = Path(filepath)
            filepath.parent.mkdir(parents=True, exist_ok=True)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"Saved {len(articles)} articles to {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to save to JSON: {str(e)}")
            return False

def get_sentiment_emoji(sentiment_label: str) -> str:
    return {'positive': '😊', 'negative': '😞', 'neutral': '😐'}.get(sentiment_label, '')































































































# import os
# import json
# import time
# import logging
# from datetime import datetime, timezone, timedelta
# from typing import Dict, List, Optional, Union, Any, Tuple
# from dataclasses import dataclass, asdict, field
# from pathlib import Path

# import requests
# import pandas as pd
# from dotenv import load_dotenv
# from textblob import TextBlob
# from wordcloud import WordCloud

# # تنظیم لاگ
# logging.basicConfig(
#     level=logging.INFO,
#     format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
#     handlers=[logging.FileHandler('news_analyzer.log'), logging.StreamHandler()]
# )
# logger = logging.getLogger(__name__)

# BASE_URL = "https://newsapi.org/v2/"
# DEFAULT_CACHE_EXPIRY = 3600

# @dataclass
# class Article:
#     source: str
#     author: str
#     title: str
#     description: str
#     url: str
#     url_to_image: str
#     published_at: str
#     content: str
#     sentiment: Optional[float] = None
#     sentiment_label: Optional[str] = None
#     keywords: List[str] = field(default_factory=list)

#     def to_dict(self) -> Dict[str, Any]:
#         return asdict(self)

# class NewsAnalyzer:
#     def __init__(self, api_key: Optional[str] = None, cache_expiry: int = DEFAULT_CACHE_EXPIRY):
#         self.api_key = api_key or os.getenv('NEWS_API_KEY')
#         if not self.api_key:
#             raise ValueError("کلید API پیدا نشد. لطفاً NEWS_API_KEY را در فایل .env تنظیم کنید.")
#         self.cache_expiry = cache_expiry
#         self.cache: Dict[str, Tuple[float, Any]] = {}
#         self.session = requests.Session()
#         self.session.headers.update({'User-Agent': 'NewsAPIAnalyzer/1.0', 'X-Api-Key': self.api_key})

#     def _make_request(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
#         url = f"{BASE_URL}{endpoint}"
#         cache_key = f"{endpoint}?{'&'.join(f'{k}={v}' for k, v in sorted(params.items()))}"
#         current_time = time.time()
#         if cache_key in self.cache:
#             timestamp, data = self.cache[cache_key]
#             if current_time - timestamp < self.cache_expiry:
#                 logger.debug(f"کش برای {cache_key} پیدا شد")
#                 return data
#         try:
#             logger.info(f"درخواست به {endpoint} با پارامترها: {params}")
#             response = self.session.get(url, params=params, timeout=10)
#             response.raise_for_status()
#             data = response.json()
#             self.cache[cache_key] = (current_time, data)
#             return data
#         except requests.exceptions.RequestException as e:
#             logger.error(f"خطا در درخواست: {str(e)}")
#             if hasattr(e, 'response') and e.response is not None:
#                 logger.error(f"پاسخ: {e.response.text}")
#             raise

#     def get_top_headlines(self, query: Optional[str] = None, category: Optional[str] = None,
#                          country: str = 'us', page_size: int = 10, page: int = 1) -> List[Article]:
#         params = {'country': country, 'pageSize': min(max(1, page_size), 100), 'page': max(1, page)}
#         if query:
#             params['q'] = query
#         if category:
#             params['category'] = category.lower()
#         try:
#             data = self._make_request('top-headlines', params)
#             return [self._parse_article(article) for article in data.get('articles', [])]
#         except Exception as e:
#             logger.error(f"خطا در دریافت سرخط اخبار: {str(e)}")
#             return []

#     def search_news(self, query: str, from_date: Optional[Union[str, datetime]] = None,
#                     to_date: Optional[Union[str, datetime]] = None, language: str = 'en',
#                     sort_by: str = 'publishedAt', page_size: int = 10, page: int = 1,
#                     domains: Optional[List[str]] = None, exclude_domains: Optional[List[str]] = None) -> List[Article]:
#         params = {'q': query, 'language': language, 'sortBy': sort_by,
#                   'pageSize': min(max(1, page_size), 100), 'page': max(1, page)}
#         if from_date:
#             if isinstance(from_date, datetime):
#                 from_date = from_date.strftime('%Y-%m-%d')
#             params['from'] = from_date
#         if to_date:
#             if isinstance(to_date, datetime):
#                 to_date = to_date.strftime('%Y-%m-%d')
#             params['to'] = to_date
#         if domains:
#             params['domains'] = ','.join(domains)
#         if exclude_domains:
#             params['excludeDomains'] = ','.join(exclude_domains)
#         try:
#             data = self._make_request('everything', params)
#             return [self._parse_article(article) for article in data.get('articles', [])]
#         except Exception as e:
#             logger.error(f"خطا در جستجوی اخبار: {str(e)}")
#             return []

#     def _parse_article(self, article_data: Dict[str, Any]) -> Article:
#         return Article(
#             source=article_data.get('source', {}).get('name', 'Unknown'),
#             author=article_data.get('author', 'Unknown'),
#             title=article_data.get('title', ''),
#             description=article_data.get('description', ''),
#             url=article_data.get('url', ''),
#             url_to_image=article_data.get('urlToImage', ''),
#             published_at=article_data.get('publishedAt', ''),
#             content=article_data.get('content', '')
#         )

#     def analyze_sentiment(self, text: str) -> Tuple[float, str]:
#         if not text or not text.strip():
#             return 0.0, 'neutral'
#         blob = TextBlob(text)
#         polarity = blob.sentiment.polarity
#         if polarity > 0.1:
#             label = 'positive'
#         elif polarity < -0.1:
#             label = 'negative'
#         else:
#             label = 'neutral'
#         return polarity, label

#     def analyze_articles(self, articles: List[Article]) -> List[Article]:
#         for article in articles:
#             title_polarity, title_label = self.analyze_sentiment(article.title)
#             desc_polarity, desc_label = self.analyze_sentiment(article.description)
#             avg_polarity = (title_polarity + desc_polarity) / 2
#             article.sentiment = avg_polarity
#             article.sentiment_label = 'positive' if avg_polarity > 0.05 else 'negative' if avg_polarity < -0.05 else 'neutral'
#             text = f"{article.title} {article.description}".lower()
#             words = [word for word in text.split() if len(word) > 3]
#             word_counts = {}
#             for word in words:
#                 if word not in {'this', 'that', 'with', 'from', 'your', 'have', 'they', 'their', 'what', 'when'}:
#                     word_counts[word] = word_counts.get(word, 0) + 1
#             article.keywords = sorted(word_counts, key=word_counts.get, reverse=True)[:5]
#         return articles

#     def generate_wordcloud(self, articles: List[Article], output_path: str, width: int = 800,
#                           height: int = 600, background_color: str = 'white', max_words: int = 200) -> bool:
#         try:
#             text = ' '.join(f"{article.title} {article.description}" for article in articles
#                             if article.title and article.description)
#             if not text.strip():
#                 logger.warning("هیچ متنی برای تولید Word Cloud وجود ندارد")
#                 return False
#             wordcloud = WordCloud(width=width, height=height, background_color=background_color,
#                                   max_words=max_words, contour_width=3, contour_color='steelblue').generate(text)
#             output_path = Path(output_path)
#             output_path.parent.mkdir(parents=True, exist_ok=True)
#             wordcloud.to_file(str(output_path))
#             logger.info(f"Word Cloud در {output_path} ذخیره شد")
#             return True
#         except Exception as e:
#             logger.error(f"خطا در تولید Word Cloud: {str(e)}")
#             return False

#     def save_to_csv(self, articles: List[Article], filepath: str) -> bool:
#         try:
#             data = [article.to_dict() for article in articles]
#             df = pd.DataFrame(data)
#             if 'source' in df.columns:
#                 df['source_name'] = df['source'].apply(lambda x: x.get('name', '') if isinstance(x, dict) else '')
#                 df.drop('source', axis=1, inplace=True)
#             filepath = Path(filepath)
#             filepath.parent.mkdir(parents=True, exist_ok=True)
#             df.to_csv(filepath, index=False, encoding='utf-8-sig')
#             logger.info(f"{len(articles)} مقاله در {filepath} ذخیره شد")
#             return True
#         except Exception as e:
#             logger.error(f"خطا در ذخیره CSV: {str(e)}")
#             return False

#     def save_to_json(self, articles: List[Article], filepath: str) -> bool:
#         try:
#             data = [article.to_dict() for article in articles]
#             filepath = Path(filepath)
#             filepath.parent.mkdir(parents=True, exist_ok=True)
#             with open(filepath, 'w', encoding='utf-8') as f:
#                 json.dump(data, f, ensure_ascii=False, indent=2)
#             logger.info(f"{len(articles)} مقاله در {filepath} ذخیره شد")
#             return True
#         except Exception as e:
#             logger.error(f"خطا در ذخیره JSON: {str(e)}")
#             return False

# def get_sentiment_emoji(sentiment_label: str) -> str:
#     return {'positive': '😊', 'negative': '😞', 'neutral': '😐'}.get(sentiment_label, '')

































































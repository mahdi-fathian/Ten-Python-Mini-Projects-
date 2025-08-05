
import os
import sys
import argparse
from datetime import datetime, timezone, timedelta
from typing import List, Optional
from pathlib import Path

from dotenv import load_dotenv
from news_analyzer import NewsAnalyzer, Article, get_sentiment_emoji

# تنظیم رمزگذاری کنسول به UTF-8
if os.name == 'nt':  # برای ویندوز
    import sys
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='دریافت و تحلیل اخبار با NewsAPI')
    search_group = parser.add_argument_group('پارامترهای جستجو')
    search_group.add_argument('--query', '-q', type=str, default='artificial intelligence',
                              help='کلمات کلیدی برای جستجو')
    search_group.add_argument('--category', '-c', type=str,
                              choices=['business', 'entertainment', 'general', 'health', 'science', 'sports', 'technology'],
                              help='دسته‌بندی اخبار')
    search_group.add_argument('--country', type=str, default='us', help='کد کشور (مثل us, gb)')
    search_group.add_argument('--language', '-l', type=str, default='en', help='کد زبان (مثل en, fa)')
    search_group.add_argument('--from-date', type=str, default=(datetime.now(timezone.utc) - timedelta(days=30)).strftime('%Y-%m-%d'),
                              help='تاریخ شروع (YYYY-MM-DD)')
    search_group.add_argument('--to-date', type=str, default=datetime.now(timezone.utc).strftime('%Y-%m-%d'),
                              help='تاریخ پایان (YYYY-MM-DD)')
    search_group.add_argument('--page-size', type=int, choices=range(1, 101), default=10,
                              help='تعداد نتایج (1-100)')
    output_group = parser.add_argument_group('گزینه‌های خروجی')
    output_group.add_argument('--output', '-o', type=str, default='news_articles.csv',
                              help='مسیر فایل خروجی (CSV یا JSON)')
    output_group.add_argument('--wordcloud', type=str, help='ذخیره Word Cloud در فایل PNG/JPG')
    output_group.add_argument('--no-analyze', action='store_true', help='عدم انجام تحلیل احساسات')
    output_group.add_argument('--verbose', '-v', action='count', default=0, help='افزایش سطح لاگ')
    display_group = parser.add_argument_group('گزینه‌های نمایش')
    display_group.add_argument('--show-urls', action='store_true', help='نمایش URL مقالات')
    display_group.add_argument('--limit', type=int, default=10, help='حداکثر تعداد مقالات نمایش‌داده‌شده')
    return parser.parse_args()

def setup_logging(verbosity: int) -> None:
    import logging
    log_level = logging.WARNING
    if verbosity == 1:
        log_level = logging.INFO
    elif verbosity >= 2:
        log_level = logging.DEBUG
    logging.basicConfig(level=log_level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                        handlers=[logging.FileHandler('news_cli.log', encoding='utf-8'), logging.StreamHandler()])

def print_article(article: Article, index: int, show_url: bool = False) -> None:
    try:
        pub_date = datetime.strptime(article.published_at, '%Y-%m-%dT%H:%M:%SZ')
        date_str = pub_date.strftime('%Y-%m-%d %H:%M')
    except (ValueError, AttributeError):
        date_str = 'نامشخص'
    print(f"\n{'='*80}")
    print(f"{index+1}. {article.title}")
    print(f"{'-'*80}")
    print(f"منبع: {article.source}")
    print(f"نویسنده: {article.author or 'نامشخص'}")
    print(f"تاریخ: {date_str}")
    if hasattr(article, 'sentiment_label') and article.sentiment_label:
        emoji = get_sentiment_emoji(article.sentiment_label)
        print(f"احساسات: {article.sentiment_label.capitalize()} {emoji} ({article.sentiment:.2f})")
    if article.description:
        print(f"\n{article.description}")
    if show_url and article.url:
        print(f"\nURL: {article.url}")
    if hasattr(article, 'keywords') and article.keywords:
        print(f"\nکلمات کلیدی: {', '.join(article.keywords)}")

def display_summary(articles: List[Article]) -> None:
    if not articles:
        print("\nهیچ مقاله‌ای پیدا نشد!")
        return
    sources = {}
    sentiments = {'positive': 0, 'neutral': 0, 'negative': 0}
    for article in articles:
        source = article.source
        sources[source] = sources.get(source, 0) + 1
        if hasattr(article, 'sentiment_label') and article.sentiment_label:
            sentiments[article.sentiment_label] += 1
    print("\n" + "="*50)
    print(f"تعداد مقالات دریافت‌شده: {len(articles)} از {len(sources)} منبع")
    if any(sentiments.values()):
        print("\nتحلیل احساسات:")
        for sentiment, count in sentiments.items():
            if count > 0:
                emoji = get_sentiment_emoji(sentiment)
                print(f"- {sentiment.capitalize()}: {count} {emoji}")
    print("\nمنابع برتر:")
    for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True)[:5]:
        print(f"- {source}: {count} مقاله")
    print("="*50 + "\n")

def main() -> None:
    args = parse_arguments()
    setup_logging(args.verbose)
    api_key = os.getenv('NEWS_API_KEY')
    if not api_key:
        print("خطا: کلید API تنظیم نشده است. لطفاً NEWS_API_KEY را در فایل .env وارد کنید.")
        sys.exit(1)
    analyzer = NewsAnalyzer(api_key=api_key)
    try:
        from_date = None
        to_date = None
        if args.from_date and args.to_date and not args.category:
            try:
                from_date = datetime.strptime(args.from_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                to_date = datetime.strptime(args.to_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
                if from_date > to_date:
                    print("خطا: تاریخ شروع نمی‌تواند بعد از تاریخ پایان باشد")
                    sys.exit(1)
                current_date = datetime.now(timezone.utc)
                if to_date > current_date:
                    to_date = current_date
            except ValueError:
                print("خطا: فرمت تاریخ باید YYYY-MM-DD باشد")
                sys.exit(1)
        print("\nFetching news articles...")
        if args.category:
            articles = analyzer.get_top_headlines(
                query=args.query, category=args.category, country=args.country, page_size=args.page_size)
        else:
            articles = analyzer.search_news(
                query=args.query, from_date=from_date, to_date=to_date,
                language=args.language, page_size=args.page_size)
        if not articles:
            print("No articles found matching your criteria.")
            sys.exit(0)
        if not args.no_analyze:
            print("Analyzing articles...")
            analyzer.analyze_articles(articles)
        print(f"\nFound {len(articles)} articles:")
        for i, article in enumerate(articles[:args.limit]):
            print_article(article, i, args.show_urls)
        display_summary(articles)
        if args.output:
            output_path = Path(args.output)
            if output_path.suffix.lower() == '.json':
                analyzer.save_to_json(articles, str(output_path))
            else:
                analyzer.save_to_csv(articles, str(output_path))
            print(f"Results saved in '{args.output}'")
        if args.wordcloud and not args.no_analyze:
            print(f"Generating word cloud to {args.wordcloud}...")
            if analyzer.generate_wordcloud(articles, args.wordcloud):
                print(f"Word cloud saved to {args.wordcloud}")
            else:
                print("Failed to generate word cloud")
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nError: {str(e)}", file=sys.stderr)
        if args.verbose > 0:
            import traceback
            traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()










































































































































# import os
# import sys
# import argparse
# from datetime import datetime, timezone, timedelta
# from typing import List, Optional
# from pathlib import Path

# from dotenv import load_dotenv
# from news_analyzer import NewsAnalyzer, Article, get_sentiment_emoji

# load_dotenv()

# def parse_arguments() -> argparse.Namespace:
#     parser = argparse.ArgumentParser(description='دریافت و تحلیل اخبار با NewsAPI')
#     search_group = parser.add_argument_group('پارامترهای جستجو')
#     search_group.add_argument('--query', '-q', type=str, default='artificial intelligence',
#                               help='کلمات کلیدی برای جستجو')
#     search_group.add_argument('--category', '-c', type=str,
#                               choices=['business', 'entertainment', 'general', 'health', 'science', 'sports', 'technology'],
#                               default='technology', help='دسته‌بندی اخبار')
#     search_group.add_argument('--country', type=str, default='us', help='کد کشور (مثل us, gb)')
#     search_group.add_argument('--language', '-l', type=str, default='en', help='کد زبان (مثل en, fa)')
#     search_group.add_argument('--from-date', type=str, help='تاریخ شروع (YYYY-MM-DD)')
#     search_group.add_argument('--to-date', type=str, help='تاریخ پایان (YYYY-MM-DD)')
#     search_group.add_argument('--page-size', type=int, choices=range(1, 101), default=10,
#                               help='تعداد نتایج (1-100)')
#     output_group = parser.add_argument_group('گزینه‌های خروجی')
#     output_group.add_argument('--output', '-o', type=str, default='news_articles.csv',
#                               help='مسیر فایل خروجی (CSV یا JSON)')
#     output_group.add_argument('--wordcloud', type=str, help='ذخیره Word Cloud در فایل PNG/JPG')
#     output_group.add_argument('--no-analyze', action='store_true', help='عدم انجام تحلیل احساسات')
#     output_group.add_argument('--verbose', '-v', action='count', default=0, help='افزایش سطح لا Genie')
#     display_group = parser.add_argument_group('گزینه‌های نمایش')
#     display_group.add_argument('--show-urls', action='store_true', help='نمایش URL مقالات')
#     display_group.add_argument('--limit', type=int, default=10, help='حداکثر تعداد مقالات نمایش‌داده‌شده')
#     return parser.parse_args()

# def setup_logging(verbosity: int) -> None:
#     import logging
#     log_level = logging.WARNING
#     if verbosity == 1:
#         log_level = logging.INFO
#     elif verbosity >= 2:
#         log_level = logging.DEBUG
#     logging.basicConfig(level=log_level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
#                         handlers=[logging.FileHandler('news_cli.log'), logging.StreamHandler()])

# def print_article(article: Article, index: int, show_url: bool = False) -> None:
#     try:
#         pub_date = datetime.strptime(article.published_at, '%Y-%m-%dT%H:%M:%SZ')
#         date_str = pub_date.strftime('%Y-%m-%d %H:%M')
#     except (ValueError, AttributeError):
#         date_str = 'نامشخص'
#     print(f"\n{'='*80}")
#     print(f"{index+1}. {article.title}")
#     print(f"{'-'*80}")
#     print(f"منبع: {article.source}")
#     print(f"نویسنده: {article.author or 'نامشخص'}")
#     print(f"تاریخ: {date_str}")
#     if hasattr(article, 'sentiment_label') and article.sentiment_label:
#         emoji = get_sentiment_emoji(article.sentiment_label)
#         print(f"احساسات: {article.sentiment_label.capitalize()} {emoji} ({article.sentiment:.2f})")
#     if article.description:
#         print(f"\n{article.description}")
#     if show_url and article.url:
#         print(f"\nURL: {article.url}")
#     if hasattr(article, 'keywords') and article.keywords:
#         print(f"\nکلمات کلیدی: {', '.join(article.keywords)}")

# def display_summary(articles: List[Article]) -> None:
#     if not articles:
#         print("\nهیچ مقاله‌ای پیدا نشد!")
#         return
#     sources = {}
#     sentiments = {'positive': 0, 'neutral': 0, 'negative': 0}
#     for article in articles:
#         source = article.source
#         sources[source] = sources.get(source, 0) + 1
#         if hasattr(article, 'sentiment_label') and article.sentiment_label:
#             sentiments[article.sentiment_label] += 1
#     print("\n" + "="*50)
#     print(f"تعداد مقالات دریافت‌شده: {len(articles)} از {len(sources)} منبع")
#     if any(sentiments.values()):
#         print("\nتحلیل احساسات:")
#         for sentiment, count in sentiments.items():
#             if count > 0:
#                 emoji = get_sentiment_emoji(sentiment)
#                 print(f"- {sentiment.capitalize()}: {count} {emoji}")
#     print("\nمنابع برتر:")
#     for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True)[:5]:
#         print(f"- {source}: {count} مقاله")
#     print("="*50 + "\n")

# def main() -> None:
#     args = parse_arguments()
#     setup_logging(args.verbose)
#     api_key = os.getenv('NEWS_API_KEY')
#     if not api_key:
#         print("خطا: کلید API تنظیم نشده است. لطفاً NEWS_API_KEY را در فایل .env وارد کنید.")
#         sys.exit(1)
#     analyzer = NewsAnalyzer(api_key=api_key)
#     try:
#         from_date = None
#         to_date = None
#         if args.from_date and args.to_date and not args.category:  # فقط برای endpoint everything
#             try:
#                 from_date = datetime.strptime(args.from_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
#                 to_date = datetime.strptime(args.to_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
#                 if from_date > to_date:
#                     print("خطا: تاریخ شروع نمی‌تواند بعد از تاریخ پایان باشد")
#                     sys.exit(1)
#                 current_date = datetime.now(timezone.utc)
#                 if to_date > current_date:
#                     to_date = current_date
#             except ValueError:
#                 print("خطا: فرمت تاریخ باید YYYY-MM-DD باشد")
#                 sys.exit(1)
#         print("\nدر حال دریافت اخبار...")
#         if args.category:
#             articles = analyzer.get_top_headlines(
#                 query=args.query, category=args.category, country=args.country, page_size=args.page_size)
#         else:
#             articles = analyzer.search_news(
#                 query=args.query, from_date=from_date, to_date=to_date,
#                 language=args.language, page_size=args.page_size)
#         if not articles:
#             print("هیچ مقاله‌ای با معیارهای شما پیدا نشد.")
#             sys.exit(0)
#         if not args.no_analyze:
#             print("در حال تحلیل مقالات...")
#             analyzer.analyze_articles(articles)
#         print(f"\nتعداد مقالات پیدا‌شده: {len(articles)}")
#         for i, article in enumerate(articles[:args.limit]):
#             print_article(article, i, args.show_urls)
#         display_summary(articles)
#         if args.output:
#             output_path = Path(args.output)
#             if output_path.suffix.lower() == '.json':
#                 analyzer.save_to_json(articles, str(output_path))
#             else:
#                 analyzer.save_to_csv(articles, str(output_path))
#             print(f"نتایج در '{args.output}' ذخیره شد")
#         if args.wordcloud and not args.no_analyze:
#             print(f"در حال تولید Word Cloud در {args.wordcloud}...")
#             if analyzer.generate_wordcloud(articles, args.wordcloud):
#                print(f"Word Cloud در {args.wordcloud} ذخیره شد")
#             else:
#                 print("خطا در تولید Word Cloud")
#     except KeyboardInterrupt:
#         print("\nعملیات توسط کاربر لغو شد.")
#         sys.exit(0)
#     except Exception as e:
#         print(f"\nخطا: {str(e)}", file=sys.stderr)
#         if args.verbose > 0:
#             import traceback
#             traceback.print_exc()
#         sys.exit(1)

# if __name__ == "__main__":
#     main()














































































# import os
# import sys
# import json
# import argparse
# from datetime import datetime, timezone, timedelta
# from typing import List, Optional
# from pathlib import Path

# from dotenv import load_dotenv
# from news_analyzer import NewsAnalyzer, Article, get_sentiment_emoji

# # Load environment variables
# load_dotenv()

# def parse_arguments() -> argparse.Namespace:
#     """Parse command line arguments."""
#     parser = argparse.ArgumentParser(
#         description='Fetch and analyze news articles using NewsAPI',
#         formatter_class=argparse.ArgumentDefaultsHelpFormatter
#     )
    
#     # Search parameters
#     search_group = parser.add_argument_group('Search Parameters')
#     search_group.add_argument(
#         '--query', '-q',
#         type=str,
#         help='Keywords or phrases to search for in the article title and content',
#         default='artificial intelligence'
#     )
#     search_group.add_argument(
#         '--category', '-c',
#         type=str,
#         choices=['business', 'entertainment', 'general', 'health', 'science', 'sports', 'technology'],
#         help='News category to fetch',
#         default='technology'
#     )
#     search_group.add_argument(
#         '--country',
#         type=str,
#         default='us',
#         help='ISO 3166-1 alpha-2 country code (e.g., us, gb, ca)'
#     )
#     search_group.add_argument(
#         '--language', '-l',
#         type=str,
#         default='en',
#         help='ISO 639-1 language code (e.g., en, es, fr)'
#     )
#     search_group.add_argument(
#         '--from-date',
#         type=str,
#         default='2024-01-01',
#         help='Start date for articles (YYYY-MM-DD)'
#     )
#     search_group.add_argument(
#         '--to-date',
#         type=str,
#         default='2024-10-01',
#         help='End date for articles (YYYY-MM-DD)'
#     )
#     search_group.add_argument(
#         '--page-size',
#         type=int,
#         choices=range(1, 101),
#         default=10,
#         help='Number of results to return (1-100)'
#     )
    
#     # Output options
#     output_group = parser.add_argument_group('Output Options')
#     output_group.add_argument(
#         '--output', '-o',
#         type=str,
#         default='news_articles.csv',
#         help='Output file path (CSV or JSON)'
#     )
#     output_group.add_argument(
#         '--wordcloud',
#         type=str,
#         help='Generate a word cloud and save to the specified file (PNG/JPG)'
#     )
#     output_group.add_argument(
#         '--no-analyze',
#         action='store_true',
#         help='Skip sentiment analysis (faster)'
#     )
#     output_group.add_argument(
#         '--verbose', '-v',
#         action='count',
#         default=0,
#         help='Increase verbosity (use -vv for debug)'
#     )
    
#     # Display options
#     display_group = parser.add_argument_group('Display Options')
#     display_group.add_argument(
#         '--show-urls',
#         action='store_true',
#         help='Show article URLs in the output'
#     )
#     display_group.add_argument(
#         '--limit',
#         type=int,
#         default=10,
#         help='Maximum number of articles to display'
#     )
    
#     return parser.parse_args()

# def setup_logging(verbosity: int) -> None:
#     """Configure logging based on verbosity level."""
#     import logging
    
#     log_level = logging.WARNING
#     if verbosity == 1:
#         log_level = logging.INFO
#     elif verbosity >= 2:
#         log_level = logging.DEBUG
    
#     logging.basicConfig(
#         level=log_level,
#         format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
#         handlers=[
#             logging.FileHandler('news_cli.log'),
#             logging.StreamHandler()
#         ]
#     )

# def print_article(article: Article, index: int, show_url: bool = False) -> None:
#     """Print article information in a formatted way."""
#     # Format publication date
#     try:
#         pub_date = datetime.strptime(article.published_at, '%Y-%m-%dT%H:%M:%SZ')
#         date_str = pub_date.strftime('%Y-%m-%d %H:%M')
#     except (ValueError, AttributeError):
#         date_str = 'Unknown date'
    
#     # Print article header
#     print(f"\n{'='*80}")
#     print(f"{index+1}. {article.title}")
#     print(f"{'-'*80}")
#     print(f"Source: {article.source}")
#     print(f"Author: {article.author or 'Unknown'}")
#     print(f"Date: {date_str}")
    
#     # Print sentiment if available
#     if hasattr(article, 'sentiment_label') and article.sentiment_label:
#         emoji = get_sentiment_emoji(article.sentiment_label)
#         print(f"Sentiment: {article.sentiment_label.capitalize()} {emoji} ({article.sentiment:.2f})")
    
#     # Print description
#     if article.description:
#         print(f"\n{article.description}")
    
#     # Print URL if requested
#     if show_url and article.url:
#         print(f"\nURL: {article.url}")
    
#     # Print keywords if available
#     if hasattr(article, 'keywords') and article.keywords:
#         print(f"\nKeywords: {', '.join(article.keywords)}")

# def display_summary(articles: List[Article]) -> None:
#     """Display a summary of the fetched articles."""
#     if not articles:
#         print("\nNo articles found!")
#         return
    
#     # Count articles by source
#     sources = {}
#     sentiments = {'positive': 0, 'neutral': 0, 'negative': 0}
    
#     for article in articles:
#         # Count by source
#         source = article.source
#         sources[source] = sources.get(source, 0) + 1
        
#         # Count by sentiment
#         if hasattr(article, 'sentiment_label') and article.sentiment_label:
#             sentiments[article.sentiment_label] += 1
    
#     # Print summary
#     print("\n" + "="*50)
#     print(f"Fetched {len(articles)} articles from {len(sources)} sources")
    
#     if any(sentiments.values()):
#         print("\nSentiment Analysis:")
#         for sentiment, count in sentiments.items():
#             if count > 0:
#                 emoji = get_sentiment_emoji(sentiment)
#                 print(f"- {sentiment.capitalize()}: {count} {emoji}")
    
#     print("\nTop Sources:")
#     for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True)[:5]:
#         print(f"- {source}: {count} articles")
    
#     print("="*50 + "\n")

# def main() -> None:
#     """Main function to run the CLI."""
#     args = parse_arguments()
#     setup_logging(args.verbose)
    
#     # Validate API key
#     api_key = os.getenv('NEWS_API_KEY')
#     if not api_key:
#         print("Error: NEWS_API_KEY environment variable not set")
#         print("Please set your NewsAPI key in a .env file or environment variable.")
#         sys.exit(1)
    
#     # Initialize the analyzer
#     analyzer = NewsAnalyzer(api_key=api_key)
    
#     try:
#         # Parse date range
#         try:
#             from_date = datetime.strptime(args.from_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
#             to_date = datetime.strptime(args.to_date, '%Y-%m-%d').replace(tzinfo=timezone.utc)
#         except ValueError:
#             print("Error: Dates must be in YYYY-MM-DD format")
#             sys.exit(1)
        
#         # Validate date range
#         if from_date > to_date:
#             print("Error: from_date cannot be later than to_date")
#             sys.exit(1)
        
#         # Ensure to_date is not in the future
#         current_date = datetime.now(timezone.utc)
#         if to_date > current_date:
#             to_date = current_date
        
#         # Fetch articles
#         print(f"\nFetching news articles...")
#         if args.category:
#             # Use top headlines for category-based search
#             articles = analyzer.get_top_headlines(
#                 query=args.query,
#                 category=args.category,
#                 country=args.country,
#                 page_size=args.page_size
#             )
#         else:
#             # Use everything endpoint for custom queries
#             articles = analyzer.search_news(
#                 query=args.query,
#                 from_date=from_date,
#                 to_date=to_date,
#                 language=args.language,
#                 page_size=args.page_size
#             )
        
#         if not articles:
#             print("No articles found matching your criteria.")
#             sys.exit(0)
        
#         # Perform sentiment analysis if not disabled
#         if not args.no_analyze:
#             print("Analyzing articles...")
#             analyzer.analyze_articles(articles)
        
#         # Display articles
#         print(f"\nFound {len(articles)} articles:")
#         for i, article in enumerate(articles[:args.limit]):
#             print_article(article, i, args.show_urls)
        
#         # Display summary
#         display_summary(articles)
        
#         # Save to file if requested
#         if args.output:
#             output_path = Path(args.output)
#             if output_path.suffix.lower() == '.json':
#                 analyzer.save_to_json(articles, str(output_path))
#             else:
#                 analyzer.save_to_csv(articles, str(output_path))
        
#         # Generate word cloud if requested
#         if args.wordcloud and not args.no_analyze:
#             print(f"Generating word cloud to {args.wordcloud}...")
#             if analyzer.generate_wordcloud(articles, args.wordcloud):
#                 print(f"Word cloud saved to {args.wordcloud}")
#             else:
#                 print("Failed to generate word cloud")
    
#     except KeyboardInterrupt:
#         print("\nOperation cancelled by user.")
#         sys.exit(0)
#     except Exception as e:
#         print(f"\nError: {str(e)}", file=sys.stderr)
#         if args.verbose > 0:
#             import traceback
#             traceback.print_exc()
#         sys.exit(1)

# if __name__ == "__main__":
#     main()



















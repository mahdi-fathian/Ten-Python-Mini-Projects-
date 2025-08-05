import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import sqlite3
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
import threading
import re
from urllib.parse import urljoin
import time
import pandas as pd

class NewsDatabase:
    """Class for managing the news database"""
    
    def __init__(self, db_name="news_database.db"):
        self.db_name = db_name
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS news (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    content TEXT,
                    summary TEXT,
                    url TEXT UNIQUE,
                    date_published TEXT,
                    category TEXT,
                    tags TEXT,
                    source TEXT,
                    scraped_date TEXT DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS search_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    query TEXT,
                    category TEXT,
                    start_date TEXT,
                    end_date TEXT,
                    search_date TEXT DEFAULT CURRENT_TIMESTAMP,
                    results_count INTEGER
                )
            ''')
    
    def insert_news(self, news_data):
        """Insert new news article into the database"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO news 
                    (title, content, summary, url, date_published, category, tags, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', news_data)
                conn.commit()
                return True
            except Exception as e:
                print(f"Error inserting data: {e}")
                return False
    
    def search_news(self, query, category=None, start_date=None, end_date=None, limit=50):
        """Search news articles with filters"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            search_query = f"%{query}%"
            sql = '''
                SELECT id, title, summary, content, url, date_published, category, source
                FROM news 
                WHERE (title LIKE ? OR content LIKE ? OR summary LIKE ? OR tags LIKE ?)
            '''
            params = [search_query, search_query, search_query, search_query]
            
            if category:
                sql += ' AND category = ?'
                params.append(category)
            
            if start_date and end_date:
                sql += ' AND date_published BETWEEN ? AND ?'
                params.extend([start_date, end_date])
            
            sql += ' ORDER BY date_published DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(sql, params)
            results = cursor.fetchall()
            
            cursor.execute('''
                INSERT INTO search_history (query, category, start_date, end_date, results_count)
                VALUES (?, ?, ?, ?, ?)
            ''', (query, category, start_date, end_date, len(results)))
            conn.commit()
            
            return results
    
    def get_all_news(self, limit=100):
        """Retrieve all news articles"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT id, title, summary, date_published, category, source
                FROM news 
                ORDER BY date_published DESC
                LIMIT ?
            ''', (limit,))
            return cursor.fetchall()
    
    def get_stats(self):
        """Retrieve database statistics"""
        with sqlite3.connect(self.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT COUNT(*) FROM news')
            news_count = cursor.fetchone()[0]
            cursor.execute('SELECT COUNT(*) FROM search_history')
            search_count = cursor.fetchone()[0]
            cursor.execute('SELECT category, COUNT(*) FROM news GROUP BY category')
            category_counts = cursor.fetchall()
            return {
                'total_news': news_count,
                'total_searches': search_count,
                'category_counts': {cat: count for cat, count in category_counts}
            }

class NewsScraper:
    """Class for scraping news from various websites"""
    
    def __init__(self, database):
        self.database = database
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        # Replace with your News API key
        self.newsapi_key = "YOUR_NEWSAPI_KEY"  # Get from https://newsapi.org
    
    def scrape_digikala_mag(self, pages=2):
        """Scrape news from Digikala Magazine"""
        base_url = "https://www.digikala.com/mag/category/technology/"
        scraped_count = 0
        
        for page in range(1, pages + 1):
            try:
                url = f"{base_url}?pageno={page}"
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                articles = soup.find_all('article', class_='c-post-item')
                
                for article in articles:
                    try:
                        title_elem = article.find('h2', class_='c-post-item__title')
                        if not title_elem:
                            continue
                        
                        title = title_elem.get_text(strip=True)
                        link_elem = title_elem.find('a')
                        if not link_elem:
                            continue
                        
                        article_url = urljoin(base_url, link_elem.get('href'))
                        summary_elem = article.find('div', class_='c-post-item__excerpt')
                        summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
                        date_elem = article.find('time', class_='c-post-item__date')
                        date_published = date_elem.get('datetime') if date_elem else datetime.now().isoformat()
                        
                        content = self.get_article_content(article_url)
                        
                        news_data = (
                            title,
                            content,
                            summary,
                            article_url,
                            date_published,
                            'تکنولوژی',
                            'دیجی‌کالا، تکنولوژی',
                            'Digikala'
                        )
                        
                        if self.database.insert_news(news_data):
                            scraped_count += 1
                        
                        time.sleep(1)
                        
                    except Exception as e:
                        print(f"Error processing Digikala article: {e}")
                        continue
                
            except Exception as e:
                print(f"Error on Digikala page {page}: {e}")
                continue
        
        return scraped_count
    
    def scrape_zoomit(self, pages=2):
        """Scrape news from Zoomit"""
        base_url = "https://www.zoomit.ir/technology/"
        scraped_count = 0
        
        for page in range(1, pages + 1):
            try:
                url = f"{base_url}?page={page}"
                response = self.session.get(url, timeout=10)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                articles = soup.find_all('article', class_='c-list-item')
                
                for article in articles:
                    try:
                        title_elem = article.find('h3', class_='c-list-item__title')
                        if not title_elem:
                            continue
                        
                        title_link = title_elem.find('a')
                        if not title_link:
                            continue
                        
                        title = title_link.get_text(strip=True)
                        article_url = urljoin(base_url, title_link.get('href'))
                        summary_elem = article.find('p', class_='c-list-item__excerpt')
                        summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
                        content = self.get_article_content(article_url)
                        
                        news_data = (
                            title,
                            content,
                            summary,
                            article_url,
                            datetime.now().isoformat(),
                            'اخبار تکنولوژی',
                            'زومیت، تکنولوژی، اخبار',
                            'Zoomit'
                        )
                        
                        if self.database.insert_news(news_data):
                            scraped_count += 1
                        
                        time.sleep(1)
                        
                    except Exception as e:
                        print(f"Error processing Zoomit article: {e}")
                        continue
                
            except Exception as e:
                print(f"Error on Zoomit page {page}: {e}")
                continue
        
        return scraped_count
    
    def scrape_newsapi(self, keyword, category, start_date, end_date):
        """Fetch news from News API"""
        url = "https://newsapi.org/v2/everything"
        params = {
            'q': keyword,
            'apiKey': self.newsapi_key,
            'language': 'en',
            'sortBy': 'publishedAt',
            'from': start_date,
            'to': end_date
        }
        if category:
            params['category'] = category
        
        scraped_count = 0
        try:
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('status') != 'ok':
                print(f"News API error: {data.get('message')}")
                return scraped_count
            
            for article in data.get('articles', []):
                try:
                    title = article.get('title', 'No Title')
                    content = article.get('content', '') or article.get('description', '')[:2000]
                    summary = article.get('description', title[:200])
                    article_url = article.get('url', '')
                    date_published = article.get('publishedAt', datetime.now().isoformat())
                    source = article.get('source', {}).get('name', 'NewsAPI')
                    
                    news_data = (
                        title,
                        content,
                        summary,
                        article_url,
                        date_published,
                        category or 'عمومی',
                        f"{keyword}, {category or 'اخبار'}",
                        source
                    )
                    
                    if self.database.insert_news(news_data):
                        scraped_count += 1
                
                except Exception as e:
                    print(f"Error processing NewsAPI article: {e}")
                    continue
            
            time.sleep(1)
        
        except Exception as e:
            print(f"Error fetching from NewsAPI: {e}")
        
        return scraped_count
    
    def get_article_content(self, url):
        """Extract full article content"""
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            content_selectors = [
                'div.c-content',
                'div.c-post-content',
                'div.entry-content',
                'article',
                'div.article-body'
            ]
            
            for selector in content_selectors:
                content_elem = soup.select_one(selector)
                if content_elem:
                    for unwanted in content_elem.find_all(['script', 'style', 'nav', 'footer']):
                        unwanted.decompose()
                    content = content_elem.get_text(strip=True, separator=' ')
                    return content[:2000]
            
            return ""
        
        except Exception as e:
            print(f"Error extracting content from {url}: {e}")
            return ""

class NewsSearchApp:
    """User interface for the news search engine"""
    
    def __init__(self):
        self.database = NewsDatabase()
        self.scraper = NewsScraper(self.database)
        
        self.root = tk.Tk()
        self.root.title("موتور جستجوی جامع اخبار")
        self.root.geometry("1200x800")
        
        self.default_font = ('Arial', 10)
        self.title_font = ('Arial', 12, 'bold')
        
        self.setup_ui()
    
    def setup_ui(self):
        """Set up the user interface"""
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        title_label = tk.Label(main_frame, text="موتور جستجوی جامع اخبار", 
                              font=('Arial', 16, 'bold'), fg='blue')
        title_label.grid(row=0, column=0, columnspan=4, pady=10)
        
        # Search Frame
        search_frame = ttk.Frame(main_frame)
        search_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
        tk.Label(search_frame, text="کلمه کلیدی:", font=self.default_font).grid(row=0, column=0, padx=5)
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
                                   font=self.default_font, width=30)
        self.search_entry.grid(row=0, column=1, padx=5)
        self.search_entry.bind('<Return>', lambda event: self.search_news())
        
        tk.Label(search_frame, text="دسته‌بندی:", font=self.default_font).grid(row=0, column=2, padx=5)
        self.category_var = tk.StringVar()
        categories = ['تکنولوژی', 'ورزش', 'سیاست', 'اقتصاد', 'عمومی']
        self.category_combo = ttk.Combobox(search_frame, textvariable=self.category_var, 
                                         values=categories, font=self.default_font, width=20)
        self.category_combo.grid(row=0, column=3, padx=5)
        
        tk.Label(search_frame, text="از تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=0, padx=5)
        self.start_date_var = tk.StringVar()
        self.start_date_entry = tk.Entry(search_frame, textvariable=self.start_date_var, 
                                        font=self.default_font, width=15)
        self.start_date_entry.grid(row=1, column=1, padx=5)
        
        tk.Label(search_frame, text="تا تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=2, padx=5)
        self.end_date_var = tk.StringVar()
        self.end_date_entry = tk.Entry(search_frame, textvariable=self.end_date_var, 
                                      font=self.default_font, width=15)
        self.end_date_entry.grid(row=1, column=3, padx=5)
        
        self.search_btn = tk.Button(search_frame, text="جستجو", 
                                  command=self.search_news, font=self.default_font)
        self.search_btn.grid(row=0, column=4, padx=5, rowspan=2)
        
        # Control Frame
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
        self.scrape_btn = tk.Button(control_frame, text="جمع‌آوری اخبار جدید", 
                                  command=self.start_scraping, font=self.default_font, bg='green', fg='white')
        self.scrape_btn.grid(row=0, column=0, padx=5)
        
        self.show_all_btn = tk.Button(control_frame, text="نمایش همه اخبار", 
                                    command=self.show_all_news, font=self.default_font, bg='orange', fg='white')
        self.show_all_btn.grid(row=0, column=1, padx=5)
        
        self.stats_btn = tk.Button(control_frame, text="آمار پایگاه داده", 
                                 command=self.show_stats, font=self.default_font, bg='purple', fg='white')
        self.stats_btn.grid(row=0, column=2, padx=5)
        
        self.export_btn = tk.Button(control_frame, text="خروجی CSV", 
                                  command=self.export_to_csv, font=self.default_font, bg='blue', fg='white')
        self.export_btn.grid(row=0, column=3, padx=5)
        
        # Status Bar
        self.status_var = tk.StringVar()
        self.status_var.set("آماده...")
        self.status_label = tk.Label(main_frame, textvariable=self.status_var, 
                                   font=self.default_font, relief=tk.SUNKEN, anchor=tk.W)
        self.status_label.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
        # Results Frame
        results_frame = ttk.Frame(main_frame)
        results_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        columns = ('عنوان', 'خلاصه', 'تاریخ', 'دسته‌بندی', 'منبع')
        self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=20)
        
        self.results_tree.heading('عنوان', text='عنوان')
        self.results_tree.heading('خلاصه', text='خلاصه')
        self.results_tree.heading('تاریخ', text='تاریخ')
        self.results_tree.heading('دسته‌بندی', text='دسته‌بندی')
        self.results_tree.heading('منبع', text='منبع')
        
        self.results_tree.column('عنوان', width=300)
        self.results_tree.column('خلاصه', width=400)
        self.results_tree.column('تاریخ', width=150)
        self.results_tree.column('دسته‌بندی', width=100)
        self.results_tree.column('منبع', width=100)
        
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar.set)
        
        self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
        self.results_tree.bind('<Double-1>', self.show_full_article)
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(5, weight=1)
        results_frame.columnconfigure(0, weight=1)
        results_frame.rowconfigure(0, weight=1)
        
        self.show_all_news()
    
    def validate_date(self, date_str):
        """Validate date format (YYYY-MM-DD)"""
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True
        except ValueError:
            return False
    
    def show_error(self, message):
        """Helper function to show error message in Tkinter"""
        messagebox.showerror("خطا", message)
    
    def search_news(self):
        """Search news articles with filters"""
        query = self.search_var.get().strip()
        category = self.category_var.get().strip() or None
        start_date = self.start_date_var.get().strip()
        end_date = self.end_date_var.get().strip()
        
        if not query:
            messagebox.showwarning("هشدار", "لطفاً کلمه کلیدی را وارد کنید")
            return
        
        if start_date and not self.validate_date(start_date):
            messagebox.showwarning("هشدار", "فرمت تاریخ شروع نامعتبر است (YYYY-MM-DD)")
            return
        
        if end_date and not self.validate_date(end_date):
            messagebox.showwarning("هشدار", "فرمت تاریخ پایان نامعتبر است (YYYY-MM-DD)")
            return
        
        self.status_var.set(f"در حال جستجو برای: {query}")
        self.progress.start()
        
        def search_thread():
            try:
                results = self.database.search_news(query, category, start_date, end_date)
                self.root.after(0, lambda: self.display_results(results, f"نتایج جستجو برای: {query}"))
            except Exception as e:
                error_message = f"خطا در جستجو: {str(e)}"
                self.root.after(0, lambda: self.show_error(error_message))
            finally:
                self.root.after(0, self.progress.stop)
        
        threading.Thread(target=search_thread, daemon=True).start()
    
    def show_all_news(self):
        """Display all news articles"""
        self.status_var.set("در حال بارگذاری اخبار...")
        self.progress.start()
        
        def load_thread():
            try:
                results = self.database.get_all_news()
                self.root.after(0, lambda: self.display_results(results, "آخرین اخبار"))
            except Exception as e:
                error_message = f"خطا در بارگذاری: {str(e)}"
                self.root.after(0, lambda: self.show_error(error_message))
            finally:
                self.root.after(0, self.progress.stop)
        
        threading.Thread(target=load_thread, daemon=True).start()
    
    def display_results(self, results, title):
        """Display search results"""
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        
        for result in results:
            news_id, title_text, summary, _, _, date_pub, category, source = result
            
            title_short = title_text[:50] + "..." if len(title_text) > 50 else title_text
            summary_short = summary[:80] + "..." if len(summary) > 80 else summary
            
            try:
                if date_pub:
                    date_formatted = datetime.fromisoformat(date_pub.replace('Z', '+00:00')).strftime('%Y/%m/%d')
                else:
                    date_formatted = "نامشخص"
            except:
                date_formatted = "نامشخص"
            
            self.results_tree.insert('', 'end', values=(
                title_short,
                summary_short,
                date_formatted,
                category or "عمومی",
                source or "نامشخص"
            ), tags=(news_id,))
        
        self.status_var.set(f"{title} - {len(results)} نتیجه یافت شد")
        
        # Export results to CSV
        if results:
            df = pd.DataFrame(
                [(r[1], r[2], r[5], r[6], r[7]) for r in results],
                columns=['Title', 'Summary', 'Date Published', 'Category', 'Source']
            )
            df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
    
    def show_full_article(self, event):
        """Show full article"""
        selection = self.results_tree.selection()
        if not selection:
            return
        
        item = self.results_tree.item(selection[0])
        news_id = item['tags'][0]
        
        with sqlite3.connect(self.database.db_name) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT title, content, url, source FROM news WHERE id = ?', (news_id,))
            result = cursor.fetchone()
        
        if not result:
            return
        
        title, content, url, source = result
        
        article_window = tk.Toplevel(self.root)
        article_window.title(f"مقاله: {title[:50]}")
        article_window.geometry("800x600")
        
        main_frame = ttk.Frame(article_window, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        title_label = tk.Label(main_frame, text=title, font=self.title_font, 
                              wraplength=780, justify=tk.RIGHT)
        title_label.pack(pady=10)
        
        source_label = tk.Label(main_frame, text=f"منبع: {source} ({url})", font=self.default_font, 
                               fg='blue', cursor='hand2')
        source_label.pack(pady=5)
        
        content_text = scrolledtext.ScrolledText(main_frame, font=self.default_font, 
                                               wrap=tk.WORD, height=25)
        content_text.pack(fill=tk.BOTH, expand=True, pady=10)
        content_text.insert(tk.END, content or "محتوای کامل در دسترس نیست")
        content_text.config(state=tk.DISABLED)
        
        close_btn = tk.Button(main_frame, text="بستن", command=article_window.destroy,
                            font=self.default_font)
        close_btn.pack(pady=10)
    
    def start_scraping(self):
        """Start scraping news"""
        query = self.search_var.get().strip() or "technology"
        category = self.category_var.get().strip() or None
        start_date = self.start_date_var.get().strip() or (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        end_date = self.end_date_var.get().strip() or datetime.now().strftime('%Y-%m-%d')
        
        if not self.validate_date(start_date) or not self.validate_date(end_date):
            messagebox.showwarning("هشدار", "فرمت تاریخ نامعتبر است (YYYY-MM-DD)")
            return
        
        if messagebox.askyesno("تأیید", "آیا می‌خواهید اخبار جدید را جمع‌آوری کنید؟"):
            self.scrape_btn.config(state=tk.DISABLED, text="در حال جمع‌آوری...")
            self.progress.start()
            
            def scrape_thread():
                try:
                    total_scraped = 0
                    
                    self.root.after(0, lambda: self.status_var.set("جمع‌آوری از مجله دیجی‌کالا..."))
                    scraped = self.scraper.scrape_digikala_mag(pages=2)
                    total_scraped += scraped
                    
                    self.root.after(0, lambda: self.status_var.set("جمع‌آوری از زومیت..."))
                    scraped = self.scraper.scrape_zoomit(pages=2)
                    total_scraped += scraped
                    
                    self.root.after(0, lambda: self.status_var.set("جمع‌آوری از NewsAPI..."))
                    scraped = self.scraper.scrape_newsapi(query, category, start_date, end_date)
                    total_scraped += scraped
                    
                    self.root.after(0, lambda: self.scraping_completed(total_scraped))
                    
                except Exception as e:
                    error_message = f"خطا در جمع‌آوری: {str(e)}"
                    self.root.after(0, lambda: self.show_error(error_message))
                    self.root.after(0, self.scraping_failed)
            
            threading.Thread(target=scrape_thread, daemon=True).start()
    
    def scraping_completed(self, count):
        """Handle scraping completion"""
        self.progress.stop()
        self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
        self.status_var.set(f"جمع‌آوری کامل شد - {count} خبر جدید اضافه شد")
        messagebox.showinfo("موفقیت", f"{count} خبر جدید با موفقیت اضافه شد")
        self.show_all_news()
    
    def scraping_failed(self):
        """Handle scraping failure"""
        self.progress.stop()
        self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
        self.status_var.set("خطا در جمع‌آوری اخبار")
    
    def export_to_csv(self):
        """Export current results to CSV"""
        results = [self.results_tree.item(item)['values'] for item in self.results_tree.get_children()]
        if not results:
            messagebox.showwarning("هشدار", "هیچ نتیجه‌ای برای خروجی وجود ندارد")
            return
        
        df = pd.DataFrame(results, columns=['Title', 'Summary', 'Date Published', 'Category', 'Source'])
        df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
        messagebox.showinfo("موفقیت", "نتایج با موفقیت به فایل news_articles.csv ذخیره شد")
    
    def show_stats(self):
        """Show database statistics with a bar chart using Tkinter Canvas"""
        stats = self.database.get_stats()
        
        stats_window = tk.Toplevel(self.root)
        stats_window.title("آمار پایگاه داده")
        stats_window.geometry("600x500")
        
        main_frame = ttk.Frame(stats_window, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(main_frame, text="آمار پایگاه داده", font=self.title_font).pack(pady=10)
        
        tk.Label(main_frame, text=f"تعداد کل اخبار: {stats['total_news']}", 
                font=self.default_font).pack(pady=5)
        
        tk.Label(main_frame, text=f"تعداد جستجوها: {stats['total_searches']}", 
                font=self.default_font).pack(pady=5)
        
        # Prepare data for chart
        categories = list(stats['category_counts'].keys())
        counts = list(stats['category_counts'].values())
        
        # Create a canvas for the bar chart
        chart_frame = ttk.Frame(main_frame)
        chart_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        
        canvas = tk.Canvas(chart_frame, width=500, height=300, bg='white')
        canvas.pack()
        
        # Chart parameters
        bar_width = 80
        spacing = 20
        max_height = 200
        x_start = 50
        y_start = 250
        max_count = max(counts, default=1)  # Avoid division by zero
        
        # Colors for bars
        colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0']
        
        # Draw bars
        for i, (category, count) in enumerate(zip(categories, counts)):
            bar_height = (count / max_count) * max_height if max_count > 0 else 0
            x0 = x_start + i * (bar_width + spacing)
            y0 = y_start - bar_height
            x1 = x0 + bar_width
            y1 = y_start
            canvas.create_rectangle(x0, y0, x1, y1, fill=colors[i % len(colors)])
            canvas.create_text(x0 + bar_width/2, y1 + 15, text=category, font=self.default_font, angle=45, anchor=tk.N)
            canvas.create_text(x0 + bar_width/2, y0 - 10, text=str(count), font=self.default_font)
        
        # Draw axes
        canvas.create_line(x_start-10, y_start, x_start + len(categories) * (bar_width + spacing), y_start, fill='black')  # X-axis
        canvas.create_line(x_start-10, y_start, x_start-10, y_start - max_height - 10, fill='black')  # Y-axis
        canvas.create_text(x_start + len(categories) * (bar_width + spacing) / 2, y_start + 40, text="دسته‌بندی", font=self.default_font)
        canvas.create_text(x_start - 40, y_start - max_height / 2, text="تعداد اخبار", font=self.default_font, angle=90)
        
        tk.Button(main_frame, text="بستن", command=stats_window.destroy,
                 font=self.default_font).pack(pady=20)
    
    def run(self):
        """Run the application"""
        self.root.mainloop()

if __name__ == "__main__":
    try:
        app = NewsSearchApp()
        app.run()
    except Exception as e:
        print(f"Error running application: {e}")
        import traceback
        traceback.print_exc()





















































































































































































# import tkinter as tk
# from tkinter import ttk, messagebox, scrolledtext
# import sqlite3
# import requests
# from bs4 import BeautifulSoup
# from datetime import datetime, timedelta
# import threading
# import re
# from urllib.parse import urljoin
# import time
# import pandas as pd

# class NewsDatabase:
#     """Class for managing the news database"""
    
#     def __init__(self, db_name="news_database.db"):
#         self.db_name = db_name
#         self.init_database()
    
#     def init_database(self):
#         """Initialize database tables"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('''
#                 CREATE TABLE IF NOT EXISTS news (
#                     id INTEGER PRIMARY KEY AUTOINCREMENT,
#                     title TEXT NOT NULL,
#                     content TEXT,
#                     summary TEXT,
#                     url TEXT UNIQUE,
#                     date_published TEXT,
#                     category TEXT,
#                     tags TEXT,
#                     source TEXT,
#                     scraped_date TEXT DEFAULT CURRENT_TIMESTAMP
#                 )
#             ''')
#             cursor.execute('''
#                 CREATE TABLE IF NOT EXISTS search_history (
#                     id INTEGER PRIMARY KEY AUTOINCREMENT,
#                     query TEXT,
#                     category TEXT,
#                     start_date TEXT,
#                     end_date TEXT,
#                     search_date TEXT DEFAULT CURRENT_TIMESTAMP,
#                     results_count INTEGER
#                 )
#             ''')
    
#     def insert_news(self, news_data):
#         """Insert new news article into the database"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             try:
#                 cursor.execute('''
#                     INSERT OR REPLACE INTO news 
#                     (title, content, summary, url, date_published, category, tags, source)
#                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)
#                 ''', news_data)
#                 conn.commit()
#                 return True
#             except Exception as e:
#                 print(f"Error inserting data: {e}")
#                 return False
    
#     def search_news(self, query, category=None, start_date=None, end_date=None, limit=50):
#         """Search news articles with filters"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             search_query = f"%{query}%"
#             sql = '''
#                 SELECT id, title, summary, content, url, date_published, category, source
#                 FROM news 
#                 WHERE (title LIKE ? OR content LIKE ? OR summary LIKE ? OR tags LIKE ?)
#             '''
#             params = [search_query, search_query, search_query, search_query]
            
#             if category:
#                 sql += ' AND category = ?'
#                 params.append(category)
            
#             if start_date and end_date:
#                 sql += ' AND date_published BETWEEN ? AND ?'
#                 params.extend([start_date, end_date])
            
#             sql += ' ORDER BY date_published DESC LIMIT ?'
#             params.append(limit)
            
#             cursor.execute(sql, params)
#             results = cursor.fetchall()
            
#             cursor.execute('''
#                 INSERT INTO search_history (query, category, start_date, end_date, results_count)
#                 VALUES (?, ?, ?, ?, ?)
#             ''', (query, category, start_date, end_date, len(results)))
#             conn.commit()
            
#             return results
    
#     def get_all_news(self, limit=100):
#         """Retrieve all news articles"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('''
#                 SELECT id, title, summary, date_published, category, source
#                 FROM news 
#                 ORDER BY date_published DESC
#                 LIMIT ?
#             ''', (limit,))
#             return cursor.fetchall()
    
#     def get_stats(self):
#         """Retrieve database statistics"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('SELECT COUNT(*) FROM news')
#             news_count = cursor.fetchone()[0]
#             cursor.execute('SELECT COUNT(*) FROM search_history')
#             search_count = cursor.fetchone()[0]
#             cursor.execute('SELECT category, COUNT(*) FROM news GROUP BY category')
#             category_counts = cursor.fetchall()
#             return {
#                 'total_news': news_count,
#                 'total_searches': search_count,
#                 'category_counts': {cat: count for cat, count in category_counts}
#             }

# class NewsScraper:
#     """Class for scraping news from various websites"""
    
#     def __init__(self, database):
#         self.database = database
#         self.session = requests.Session()
#         self.session.headers.update({
#             'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
#         })
#         # Replace with your News API key
#         self.newsapi_key = "YOUR_NEWSAPI_KEY"  # Get from https://newsapi.org
    
#     def scrape_digikala_mag(self, pages=2):
#         """Scrape news from Digikala Magazine"""
#         base_url = "https://www.digikala.com/mag/category/technology/"
#         scraped_count = 0
        
#         for page in range(1, pages + 1):
#             try:
#                 url = f"{base_url}?pageno={page}"
#                 response = self.session.get(url, timeout=10)
#                 response.raise_for_status()
                
#                 soup = BeautifulSoup(response.content, 'html.parser')
#                 articles = soup.find_all('article', class_='c-post-item')
                
#                 for article in articles:
#                     try:
#                         title_elem = article.find('h2', class_='c-post-item__title')
#                         if not title_elem:
#                             continue
                        
#                         title = title_elem.get_text(strip=True)
#                         link_elem = title_elem.find('a')
#                         if not link_elem:
#                             continue
                        
#                         article_url = urljoin(base_url, link_elem.get('href'))
#                         summary_elem = article.find('div', class_='c-post-item__excerpt')
#                         summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
#                         date_elem = article.find('time', class_='c-post-item__date')
#                         date_published = date_elem.get('datetime') if date_elem else datetime.now().isoformat()
                        
#                         content = self.get_article_content(article_url)
                        
#                         news_data = (
#                             title,
#                             content,
#                             summary,
#                             article_url,
#                             date_published,
#                             'تکنولوژی',
#                             'دیجی‌کالا، تکنولوژی',
#                             'Digikala'
#                         )
                        
#                         if self.database.insert_news(news_data):
#                             scraped_count += 1
                        
#                         time.sleep(1)
                        
#                     except Exception as e:
#                         print(f"Error processing Digikala article: {e}")
#                         continue
                
#             except Exception as e:
#                 print(f"Error on Digikala page {page}: {e}")
#                 continue
        
#         return scraped_count
    
#     def scrape_zoomit(self, pages=2):
#         """Scrape news from Zoomit"""
#         base_url = "https://www.zoomit.ir/technology/"
#         scraped_count = 0
        
#         for page in range(1, pages + 1):
#             try:
#                 url = f"{base_url}?page={page}"
#                 response = self.session.get(url, timeout=10)
#                 response.raise_for_status()
                
#                 soup = BeautifulSoup(response.content, 'html.parser')
#                 articles = soup.find_all('article', class_='c-list-item')
                
#                 for article in articles:
#                     try:
#                         title_elem = article.find('h3', class_='c-list-item__title')
#                         if not title_elem:
#                             continue
                        
#                         title_link = title_elem.find('a')
#                         if not title_link:
#                             continue
                        
#                         title = title_link.get_text(strip=True)
#                         article_url = urljoin(base_url, title_link.get('href'))
#                         summary_elem = article.find('p', class_='c-list-item__excerpt')
#                         summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
#                         content = self.get_article_content(article_url)
                        
#                         news_data = (
#                             title,
#                             content,
#                             summary,
#                             article_url,
#                             datetime.now().isoformat(),
#                             'اخبار تکنولوژی',
#                             'زومیت، تکنولوژی، اخبار',
#                             'Zoomit'
#                         )
                        
#                         if self.database.insert_news(news_data):
#                             scraped_count += 1
                        
#                         time.sleep(1)
                        
#                     except Exception as e:
#                         print(f"Error processing Zoomit article: {e}")
#                         continue
                
#             except Exception as e:
#                 print(f"Error on Zoomit page {page}: {e}")
#                 continue
        
#         return scraped_count
    
#     def scrape_newsapi(self, keyword, category, start_date, end_date):
#         """Fetch news from News API"""
#         url = "https://newsapi.org/v2/everything"
#         params = {
#             'q': keyword,
#             'apiKey': self.newsapi_key,
#             'language': 'en',
#             'sortBy': 'publishedAt',
#             'from': start_date,
#             'to': end_date
#         }
#         if category:
#             params['category'] = category
        
#         scraped_count = 0
#         try:
#             response = self.session.get(url, params=params, timeout=10)
#             response.raise_for_status()
#             data = response.json()
            
#             if data.get('status') != 'ok':
#                 print(f"News API error: {data.get('message')}")
#                 return scraped_count
            
#             for article in data.get('articles', []):
#                 try:
#                     title = article.get('title', 'No Title')
#                     content = article.get('content', '') or article.get('description', '')[:2000]
#                     summary = article.get('description', title[:200])
#                     article_url = article.get('url', '')
#                     date_published = article.get('publishedAt', datetime.now().isoformat())
#                     source = article.get('source', {}).get('name', 'NewsAPI')
                    
#                     news_data = (
#                         title,
#                         content,
#                         summary,
#                         article_url,
#                         date_published,
#                         category or 'عمومی',
#                         f"{keyword}, {category or 'اخبار'}",
#                         source
#                     )
                    
#                     if self.database.insert_news(news_data):
#                         scraped_count += 1
                
#                 except Exception as e:
#                     print(f"Error processing NewsAPI article: {e}")
#                     continue
            
#             time.sleep(1)
        
#         except Exception as e:
#             print(f"Error fetching from NewsAPI: {e}")
        
#         return scraped_count
    
#     def get_article_content(self, url):
#         """Extract full article content"""
#         try:
#             response = self.session.get(url, timeout=10)
#             response.raise_for_status()
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             content_selectors = [
#                 'div.c-content',
#                 'div.c-post-content',
#                 'div.entry-content',
#                 'article',
#                 'div.article-body'
#             ]
            
#             for selector in content_selectors:
#                 content_elem = soup.select_one(selector)
#                 if content_elem:
#                     for unwanted in content_elem.find_all(['script', 'style', 'nav', 'footer']):
#                         unwanted.decompose()
#                     content = content_elem.get_text(strip=True, separator=' ')
#                     return content[:2000]
            
#             return ""
        
#         except Exception as e:
#             print(f"Error extracting content from {url}: {e}")
#             return ""

# class NewsSearchApp:
#     """User interface for the news search engine"""
    
#     def __init__(self):
#         self.database = NewsDatabase()
#         self.scraper = NewsScraper(self.database)
        
#         self.root = tk.Tk()
#         self.root.title("موتور جستجوی جامع اخبار")
#         self.root.geometry("1200x800")
        
#         self.default_font = ('Arial', 10)
#         self.title_font = ('Arial', 12, 'bold')
        
#         self.setup_ui()
    
#     def setup_ui(self):
#         """Set up the user interface"""
#         main_frame = ttk.Frame(self.root, padding="10")
#         main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
#         title_label = tk.Label(main_frame, text="موتور جستجوی جامع اخبار", 
#                               font=('Arial', 16, 'bold'), fg='blue')
#         title_label.grid(row=0, column=0, columnspan=4, pady=10)
        
#         # Search Frame
#         search_frame = ttk.Frame(main_frame)
#         search_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
#         tk.Label(search_frame, text="کلمه کلیدی:", font=self.default_font).grid(row=0, column=0, padx=5)
#         self.search_var = tk.StringVar()
#         self.search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
#                                    font=self.default_font, width=30)
#         self.search_entry.grid(row=0, column=1, padx=5)
#         self.search_entry.bind('<Return>', lambda e: self.search_news())
        
#         tk.Label(search_frame, text="دسته‌بندی:", font=self.default_font).grid(row=0, column=2, padx=5)
#         self.category_var = tk.StringVar()
#         categories = ['تکنولوژی', 'ورزش', 'سیاست', 'اقتصاد', 'عمومی']
#         self.category_combo = ttk.Combobox(search_frame, textvariable=self.category_var, 
#                                          values=categories, font=self.default_font, width=20)
#         self.category_combo.grid(row=0, column=3, padx=5)
        
#         tk.Label(search_frame, text="از تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=0, padx=5)
#         self.start_date_var = tk.StringVar()
#         self.start_date_entry = tk.Entry(search_frame, textvariable=self.start_date_var, 
#                                         font=self.default_font, width=15)
#         self.start_date_entry.grid(row=1, column=1, padx=5)
        
#         tk.Label(search_frame, text="تا تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=2, padx=5)
#         self.end_date_var = tk.StringVar()
#         self.end_date_entry = tk.Entry(search_frame, textvariable=self.end_date_var, 
#                                       font=self.default_font, width=15)
#         self.end_date_entry.grid(row=1, column=3, padx=5)
        
#         self.search_btn = tk.Button(search_frame, text="جستجو", 
#                                   command=self.search_news, font=self.default_font)
#         self.search_btn.grid(row=0, column=4, padx=5, rowspan=2)
        
#         # Control Frame
#         control_frame = ttk.Frame(main_frame)
#         control_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
#         self.scrape_btn = tk.Button(control_frame, text="جمع‌آوری اخبار جدید", 
#                                   command=self.start_scraping, font=self.default_font, bg='green', fg='white')
#         self.scrape_btn.grid(row=0, column=0, padx=5)
        
#         self.show_all_btn = tk.Button(control_frame, text="نمایش همه اخبار", 
#                                     command=self.show_all_news, font=self.default_font, bg='orange', fg='white')
#         self.show_all_btn.grid(row=0, column=1, padx=5)
        
#         self.stats_btn = tk.Button(control_frame, text="آمار پایگاه داده", 
#                                  command=self.show_stats, font=self.default_font, bg='purple', fg='white')
#         self.stats_btn.grid(row=0, column=2, padx=5)
        
#         self.export_btn = tk.Button(control_frame, text="خروجی CSV", 
#                                   command=self.export_to_csv, font=self.default_font, bg='blue', fg='white')
#         self.export_btn.grid(row=0, column=3, padx=5)
        
#         # Status Bar
#         self.status_var = tk.StringVar()
#         self.status_var.set("آماده...")
#         self.status_label = tk.Label(main_frame, textvariable=self.status_var, 
#                                    font=self.default_font, relief=tk.SUNKEN, anchor=tk.W)
#         self.status_label.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
#         self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
#         self.progress.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
#         # Results Frame
#         results_frame = ttk.Frame(main_frame)
#         results_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
#         columns = ('عنوان', 'خلاصه', 'تاریخ', 'دسته‌بندی', 'منبع')
#         self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=20)
        
#         self.results_tree.heading('عنوان', text='عنوان')
#         self.results_tree.heading('خلاصه', text='خلاصه')
#         self.results_tree.heading('تاریخ', text='تاریخ')
#         self.results_tree.heading('دسته‌بندی', text='دسته‌بندی')
#         self.results_tree.heading('منبع', text='منبع')
        
#         self.results_tree.column('عنوان', width=300)
#         self.results_tree.column('خلاصه', width=400)
#         self.results_tree.column('تاریخ', width=150)
#         self.results_tree.column('دسته‌بندی', width=100)
#         self.results_tree.column('منبع', width=100)
        
#         scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
#         self.results_tree.configure(yscrollcommand=scrollbar.set)
        
#         self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
#         scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
#         self.results_tree.bind('<Double-1>', self.show_full_article)
        
#         self.root.columnconfigure(0, weight=1)
#         self.root.rowconfigure(0, weight=1)
#         main_frame.columnconfigure(0, weight=1)
#         main_frame.rowconfigure(5, weight=1)
#         results_frame.columnconfigure(0, weight=1)
#         results_frame.rowconfigure(0, weight=1)
        
#         self.show_all_news()
    
#     def validate_date(self, date_str):
#         """Validate date format (YYYY-MM-DD)"""
#         try:
#             datetime.strptime(date_str, '%Y-%m-%d')
#             return True
#         except ValueError:
#             return False
    
#     def show_error(self, message):
#         """Helper function to show error message in Tkinter"""
#         messagebox.showerror("خطا", message)
    
#     def search_news(self):
#         """Search news articles with filters"""
#         query = self.search_var.get().strip()
#         category = self.category_var.get().strip() or None
#         start_date = self.start_date_var.get().strip()
#         end_date = self.end_date_var.get().strip()
        
#         if not query:
#             messagebox.showwarning("هشدار", "لطفاً کلمه کلیدی را وارد کنید")
#             return
        
#         if start_date and not self.validate_date(start_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ شروع نامعتبر است (YYYY-MM-DD)")
#             return
        
#         if end_date and not self.validate_date(end_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ پایان نامعتبر است (YYYY-MM-DD)")
#             return
        
#         self.status_var.set(f"در حال جستجو برای: {query}")
#         self.progress.start()
        
#         def search_thread():
#             try:
#                 results = self.database.search_news(query, category, start_date, end_date)
#                 self.root.after(0, lambda: self.display_results(results, f"نتایج جستجو برای: {query}"))
#             except Exception as e:
#                 self.root.after(0, lambda: self.show_error(f"خطا در جستجو: {str(e)}"))
#             finally:
#                 self.root.after(0, self.progress.stop)
        
#         threading.Thread(target=search_thread, daemon=True).start()
    
#     def show_all_news(self):
#         """Display all news articles"""
#         self.status_var.set("در حال بارگذاری اخبار...")
#         self.progress.start()
        
#         def load_thread():
#             try:
#                 results = self.database.get_all_news()
#                 self.root.after(0, lambda: self.display_results(results, "آخرین اخبار"))
#             except Exception as e:
#                 self.root.after(0, lambda: self.show_error(f"خطا در بارگذاری: {str(e)}"))
#             finally:
#                 self.root.after(0, self.progress.stop)
        
#         threading.Thread(target=load_thread, daemon=True).start()
    
#     def display_results(self, results, title):
#         """Display search results"""
#         for item in self.results_tree.get_children():
#             self.results_tree.delete(item)
        
#         for result in results:
#             news_id, title_text, summary, _, _, date_pub, category, source = result
            
#             title_short = title_text[:50] + "..." if len(title_text) > 50 else title_text
#             summary_short = summary[:80] + "..." if len(summary) > 80 else summary
            
#             try:
#                 if date_pub:
#                     date_formatted = datetime.fromisoformat(date_pub.replace('Z', '+00:00')).strftime('%Y/%m/%d')
#                 else:
#                     date_formatted = "نامشخص"
#             except:
#                 date_formatted = "نامشخص"
            
#             self.results_tree.insert('', 'end', values=(
#                 title_short,
#                 summary_short,
#                 date_formatted,
#                 category or "عمومی",
#                 source or "نامشخص"
#             ), tags=(news_id,))
        
#         self.status_var.set(f"{title} - {len(results)} نتیجه یافت شد")
        
#         # Export results to CSV
#         if results:
#             df = pd.DataFrame(
#                 [(r[1], r[2], r[5], r[6], r[7]) for r in results],
#                 columns=['Title', 'Summary', 'Date Published', 'Category', 'Source']
#             )
#             df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
    
#     def show_full_article(self, event):
#         """Show full article"""
#         selection = self.results_tree.selection()
#         if not selection:
#             return
        
#         item = self.results_tree.item(selection[0])
#         news_id = item['tags'][0]
        
#         with sqlite3.connect(self.database.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('SELECT title, content, url, source FROM news WHERE id = ?', (news_id,))
#             result = cursor.fetchone()
        
#         if not result:
#             return
        
#         title, content, url, source = result
        
#         article_window = tk.Toplevel(self.root)
#         article_window.title(f"مقاله: {title[:50]}")
#         article_window.geometry("800x600")
        
#         main_frame = ttk.Frame(article_window, padding="10")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         title_label = tk.Label(main_frame, text=title, font=self.title_font, 
#                               wraplength=780, justify=tk.RIGHT)
#         title_label.pack(pady=10)
        
#         source_label = tk.Label(main_frame, text=f"منبع: {source} ({url})", font=self.default_font, 
#                                fg='blue', cursor='hand2')
#         source_label.pack(pady=5)
        
#         content_text = scrolledtext.ScrolledText(main_frame, font=self.default_font, 
#                                                wrap=tk.WORD, height=25)
#         content_text.pack(fill=tk.BOTH, expand=True, pady=10)
#         content_text.insert(tk.END, content or "محتوای کامل در دسترس نیست")
#         content_text.config(state=tk.DISABLED)
        
#         close_btn = tk.Button(main_frame, text="بستن", command=article_window.destroy,
#                             font=self.default_font)
#         close_btn.pack(pady=10)
    
#     def start_scraping(self):
#         """Start scraping news"""
#         query = self.search_var.get().strip() or "technology"
#         category = self.category_var.get().strip() or None
#         start_date = self.start_date_var.get().strip() or (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
#         end_date = self.end_date_var.get().strip() or datetime.now().strftime('%Y-%m-%d')
        
#         if not self.validate_date(start_date) or not self.validate_date(end_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ نامعتبر است (YYYY-MM-DD)")
#             return
        
#         if messagebox.askyesno("تأیید", "آیا می‌خواهید اخبار جدید را جمع‌آوری کنید؟"):
#             self.scrape_btn.config(state=tk.DISABLED, text="در حال جمع‌آوری...")
#             self.progress.start()
            
#             def scrape_thread():
#                 try:
#                     total_scraped = 0
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از مجله دیجی‌کالا..."))
#                     scraped = self.scraper.scrape_digikala_mag(pages=2)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از زومیت..."))
#                     scraped = self.scraper.scrape_zoomit(pages=2)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از NewsAPI..."))
#                     scraped = self.scraper.scrape_newsapi(query, category, start_date, end_date)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.scraping_completed(total_scraped))
                    
#                 except Exception as e:
#                     self.root.after(0, lambda: self.show_error(f"خطا در جمع‌آوری: {str(e)}"))
#                     self.root.after(0, self.scraping_failed)
            
#             threading.Thread(target=scrape_thread, daemon=True).start()
    
#     def scraping_completed(self, count):
#         """Handle scraping completion"""
#         self.progress.stop()
#         self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
#         self.status_var.set(f"جمع‌آوری کامل شد - {count} خبر جدید اضافه شد")
#         messagebox.showinfo("موفقیت", f"{count} خبر جدید با موفقیت اضافه شد")
#         self.show_all_news()
    
#     def scraping_failed(self):
#         """Handle scraping failure"""
#         self.progress.stop()
#         self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
#         self.status_var.set("خطا در جمع‌آوری اخبار")
    
#     def export_to_csv(self):
#         """Export current results to CSV"""
#         results = [self.results_tree.item(item)['values'] for item in self.results_tree.get_children()]
#         if not results:
#             messagebox.showwarning("هشدار", "هیچ نتیجه‌ای برای خروجی وجود ندارد")
#             return
        
#         df = pd.DataFrame(results, columns=['Title', 'Summary', 'Date Published', 'Category', 'Source'])
#         df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
#         messagebox.showinfo("موفقیت", "نتایج با موفقیت به فایل news_articles.csv ذخیره شد")
    
#     def show_stats(self):
#         """Show database statistics with a bar chart using Tkinter Canvas"""
#         stats = self.database.get_stats()
        
#         stats_window = tk.Toplevel(self.root)
#         stats_window.title("آمار پایگاه داده")
#         stats_window.geometry("600x500")
        
#         main_frame = ttk.Frame(stats_window, padding="20")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         tk.Label(main_frame, text="آمار پایگاه داده", font=self.title_font).pack(pady=10)
        
#         tk.Label(main_frame, text=f"تعداد کل اخبار: {stats['total_news']}", 
#                 font=self.default_font).pack(pady=5)
        
#         tk.Label(main_frame, text=f"تعداد جستجوها: {stats['total_searches']}", 
#                 font=self.default_font).pack(pady=5)
        
#         # Prepare data for chart
#         categories = list(stats['category_counts'].keys())
#         counts = list(stats['category_counts'].values())
        
#         # Create a canvas for the bar chart
#         chart_frame = ttk.Frame(main_frame)
#         chart_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        
#         canvas = tk.Canvas(chart_frame, width=500, height=300, bg='white')
#         canvas.pack()
        
#         # Chart parameters
#         bar_width = 80
#         spacing = 20
#         max_height = 200
#         x_start = 50
#         y_start = 250
#         max_count = max(counts, default=1)  # Avoid division by zero
        
#         # Colors for bars
#         colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0']
        
#         # Draw bars
#         for i, (category, count) in enumerate(zip(categories, counts)):
#             bar_height = (count / max_count) * max_height if max_count > 0 else 0
#             x0 = x_start + i * (bar_width + spacing)
#             y0 = y_start - bar_height
#             x1 = x0 + bar_width
#             y1 = y_start
#             canvas.create_rectangle(x0, y0, x1, y1, fill=colors[i % len(colors)])
#             canvas.create_text(x0 + bar_width/2, y1 + 15, text=category, font=self.default_font, angle=45, anchor=tk.N)
#             canvas.create_text(x0 + bar_width/2, y0 - 10, text=str(count), font=self.default_font)
        
#         # Draw axes
#         canvas.create_line(x_start-10, y_start, x_start + len(categories) * (bar_width + spacing), y_start, fill='black')  # X-axis
#         canvas.create_line(x_start-10, y_start, x_start-10, y_start - max_height - 10, fill='black')  # Y-axis
#         canvas.create_text(x_start + len(categories) * (bar_width + spacing) / 2, y_start + 40, text="دسته‌بندی", font=self.default_font)
#         canvas.create_text(x_start - 40, y_start - max_height / 2, text="تعداد اخبار", font=self.default_font, angle=90)
        
#         tk.Button(main_frame, text="بستن", command=stats_window.destroy,
#                  font=self.default_font).pack(pady=20)
    
#     def run(self):
#         """Run the application"""
#         self.root.mainloop()

# if __name__ == "__main__":
#     try:
#         app = NewsSearchApp()
#         app.run()
#     except Exception as e:
#         print(f"Error running application: {e}")
#         import traceback
#         traceback.print_exc()










































































































# import tkinter as tk
# from tkinter import ttk, messagebox, scrolledtext
# import sqlite3
# import requests
# from bs4 import BeautifulSoup
# from datetime import datetime, timedelta
# import threading
# import re
# from urllib.parse import urljoin
# import time
# import pandas as pd

# class NewsDatabase:
#     """Class for managing the news database"""
    
#     def __init__(self, db_name="news_database.db"):
#         self.db_name = db_name
#         self.init_database()
    
#     def init_database(self):
#         """Initialize database tables"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('''
#                 CREATE TABLE IF NOT EXISTS news (
#                     id INTEGER PRIMARY KEY AUTOINCREMENT,
#                     title TEXT NOT NULL,
#                     content TEXT,
#                     summary TEXT,
#                     url TEXT UNIQUE,
#                     date_published TEXT,
#                     category TEXT,
#                     tags TEXT,
#                     source TEXT,
#                     scraped_date TEXT DEFAULT CURRENT_TIMESTAMP
#                 )
#             ''')
#             cursor.execute('''
#                 CREATE TABLE IF NOT EXISTS search_history (
#                     id INTEGER PRIMARY KEY AUTOINCREMENT,
#                     query TEXT,
#                     category TEXT,
#                     start_date TEXT,
#                     end_date TEXT,
#                     search_date TEXT DEFAULT CURRENT_TIMESTAMP,
#                     results_count INTEGER
#                 )
#             ''')
    
#     def insert_news(self, news_data):
#         """Insert new news article into the database"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             try:
#                 cursor.execute('''
#                     INSERT OR REPLACE INTO news 
#                     (title, content, summary, url, date_published, category, tags, source)
#                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)
#                 ''', news_data)
#                 conn.commit()
#                 return True
#             except Exception as e:
#                 print(f"Error inserting data: {e}")
#                 return False
    
#     def search_news(self, query, category=None, start_date=None, end_date=None, limit=50):
#         """Search news articles with filters"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             search_query = f"%{query}%"
#             sql = '''
#                 SELECT id, title, summary, content, url, date_published, category, source
#                 FROM news 
#                 WHERE (title LIKE ? OR content LIKE ? OR summary LIKE ? OR tags LIKE ?)
#             '''
#             params = [search_query, search_query, search_query, search_query]
            
#             if category:
#                 sql += ' AND category = ?'
#                 params.append(category)
            
#             if start_date and end_date:
#                 sql += ' AND date_published BETWEEN ? AND ?'
#                 params.extend([start_date, end_date])
            
#             sql += ' ORDER BY date_published DESC LIMIT ?'
#             params.append(limit)
            
#             cursor.execute(sql, params)
#             results = cursor.fetchall()
            
#             cursor.execute('''
#                 INSERT INTO search_history (query, category, start_date, end_date, results_count)
#                 VALUES (?, ?, ?, ?, ?)
#             ''', (query, category, start_date, end_date, len(results)))
#             conn.commit()
            
#             return results
    
#     def get_all_news(self, limit=100):
#         """Retrieve all news articles"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('''
#                 SELECT id, title, summary, date_published, category, source
#                 FROM news 
#                 ORDER BY date_published DESC
#                 LIMIT ?
#             ''', (limit,))
#             return cursor.fetchall()
    
#     def get_stats(self):
#         """Retrieve database statistics"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('SELECT COUNT(*) FROM news')
#             news_count = cursor.fetchone()[0]
#             cursor.execute('SELECT COUNT(*) FROM search_history')
#             search_count = cursor.fetchone()[0]
#             cursor.execute('SELECT category, COUNT(*) FROM news GROUP BY category')
#             category_counts = cursor.fetchall()
#             return {
#                 'total_news': news_count,
#                 'total_searches': search_count,
#                 'category_counts': {cat: count for cat, count in category_counts}
#             }

# class NewsScraper:
#     """Class for scraping news from various websites"""
    
#     def __init__(self, database):
#         self.database = database
#         self.session = requests.Session()
#         self.session.headers.update({
#             'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
#         })
#         # Replace with your News API key
#         self.newsapi_key = "YOUR_NEWSAPI_KEY"  # Get from https://newsapi.org
    
#     def scrape_digikala_mag(self, pages=2):
#         """Scrape news from Digikala Magazine"""
#         base_url = "https://www.digikala.com/mag/category/technology/"
#         scraped_count = 0
        
#         for page in range(1, pages + 1):
#             try:
#                 url = f"{base_url}?pageno={page}"
#                 response = self.session.get(url, timeout=10)
#                 response.raise_for_status()
                
#                 soup = BeautifulSoup(response.content, 'html.parser')
#                 articles = soup.find_all('article', class_='c-post-item')
                
#                 for article in articles:
#                     try:
#                         title_elem = article.find('h2', class_='c-post-item__title')
#                         if not title_elem:
#                             continue
                        
#                         title = title_elem.get_text(strip=True)
#                         link_elem = title_elem.find('a')
#                         if not link_elem:
#                             continue
                        
#                         article_url = urljoin(base_url, link_elem.get('href'))
#                         summary_elem = article.find('div', class_='c-post-item__excerpt')
#                         summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
#                         date_elem = article.find('time', class_='c-post-item__date')
#                         date_published = date_elem.get('datetime') if date_elem else datetime.now().isoformat()
                        
#                         content = self.get_article_content(article_url)
                        
#                         news_data = (
#                             title,
#                             content,
#                             summary,
#                             article_url,
#                             date_published,
#                             'تکنولوژی',
#                             'دیجی‌کالا، تکنولوژی',
#                             'Digikala'
#                         )
                        
#                         if self.database.insert_news(news_data):
#                             scraped_count += 1
                        
#                         time.sleep(1)
                        
#                     except Exception as e:
#                         print(f"Error processing Digikala article: {e}")
#                         continue
                
#             except Exception as e:
#                 print(f"Error on Digikala page {page}: {e}")
#                 continue
        
#         return scraped_count
    
#     def scrape_zoomit(self, pages=2):
#         """Scrape news from Zoomit"""
#         base_url = "https://www.zoomit.ir/technology/"
#         scraped_count = 0
        
#         for page in range(1, pages + 1):
#             try:
#                 url = f"{base_url}?page={page}"
#                 response = self.session.get(url, timeout=10)
#                 response.raise_for_status()
                
#                 soup = BeautifulSoup(response.content, 'html.parser')
#                 articles = soup.find_all('article', class_='c-list-item')
                
#                 for article in articles:
#                     try:
#                         title_elem = article.find('h3', class_='c-list-item__title')
#                         if not title_elem:
#                             continue
                        
#                         title_link = title_elem.find('a')
#                         if not title_link:
#                             continue
                        
#                         title = title_link.get_text(strip=True)
#                         article_url = urljoin(base_url, title_link.get('href'))
#                         summary_elem = article.find('p', class_='c-list-item__excerpt')
#                         summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
#                         content = self.get_article_content(article_url)
                        
#                         news_data = (
#                             title,
#                             content,
#                             summary,
#                             article_url,
#                             datetime.now().isoformat(),
#                             'اخبار تکنولوژی',
#                             'زومیت، تکنولوژی، اخبار',
#                             'Zoomit'
#                         )
                        
#                         if self.database.insert_news(news_data):
#                             scraped_count += 1
                        
#                         time.sleep(1)
                        
#                     except Exception as e:
#                         print(f"Error processing Zoomit article: {e}")
#                         continue
                
#             except Exception as e:
#                 print(f"Error on Zoomit page {page}: {e}")
#                 continue
        
#         return scraped_count
    
#     def scrape_newsapi(self, keyword, category, start_date, end_date):
#         """Fetch news from News API"""
#         url = "https://newsapi.org/v2/everything"
#         params = {
#             'q': keyword,
#             'apiKey': self.newsapi_key,
#             'language': 'en',
#             'sortBy': 'publishedAt',
#             'from': start_date,
#             'to': end_date
#         }
#         if category:
#             params['category'] = category
        
#         scraped_count = 0
#         try:
#             response = self.session.get(url, params=params, timeout=10)
#             response.raise_for_status()
#             data = response.json()
            
#             if data.get('status') != 'ok':
#                 print(f"News API error: {data.get('message')}")
#                 return scraped_count
            
#             for article in data.get('articles', []):
#                 try:
#                     title = article.get('title', 'No Title')
#                     content = article.get('content', '') or article.get('description', '')[:2000]
#                     summary = article.get('description', title[:200])
#                     article_url = article.get('url', '')
#                     date_published = article.get('publishedAt', datetime.now().isoformat())
#                     source = article.get('source', {}).get('name', 'NewsAPI')
                    
#                     news_data = (
#                         title,
#                         content,
#                         summary,
#                         article_url,
#                         date_published,
#                         category or 'عمومی',
#                         f"{keyword}, {category or 'اخبار'}",
#                         source
#                     )
                    
#                     if self.database.insert_news(news_data):
#                         scraped_count += 1
                
#                 except Exception as e:
#                     print(f"Error processing NewsAPI article: {e}")
#                     continue
            
#             time.sleep(1)
        
#         except Exception as e:
#             print(f"Error fetching from NewsAPI: {e}")
        
#         return scraped_count
    
#     def get_article_content(self, url):
#         """Extract full article content"""
#         try:
#             response = self.session.get(url, timeout=10)
#             response.raise_for_status()
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             content_selectors = [
#                 'div.c-content',
#                 'div.c-post-content',
#                 'div.entry-content',
#                 'article',
#                 'div.article-body'
#             ]
            
#             for selector in content_selectors:
#                 content_elem = soup.select_one(selector)
#                 if content_elem:
#                     for unwanted in content_elem.find_all(['script', 'style', 'nav', 'footer']):
#                         unwanted.decompose()
#                     content = content_elem.get_text(strip=True, separator=' ')
#                     return content[:2000]
            
#             return ""
        
#         except Exception as e:
#             print(f"Error extracting content from {url}: {e}")
#             return ""

# class NewsSearchApp:
#     """User interface for the news search engine"""
    
#     def __init__(self):
#         self.database = NewsDatabase()
#         self.scraper = NewsScraper(self.database)
        
#         self.root = tk.Tk()
#         self.root.title("موتور جستجوی جامع اخبار")
#         self.root.geometry("1200x800")
        
#         self.default_font = ('Arial', 10)
#         self.title_font = ('Arial', 12, 'bold')
        
#         self.setup_ui()
    
#     def setup_ui(self):
#         """Set up the user interface"""
#         main_frame = ttk.Frame(self.root, padding="10")
#         main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
#         title_label = tk.Label(main_frame, text="موتور جستجوی جامع اخبار", 
#                               font=('Arial', 16, 'bold'), fg='blue')
#         title_label.grid(row=0, column=0, columnspan=4, pady=10)
        
#         # Search Frame
#         search_frame = ttk.Frame(main_frame)
#         search_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
#         tk.Label(search_frame, text="کلمه کلیدی:", font=self.default_font).grid(row=0, column=0, padx=5)
#         self.search_var = tk.StringVar()
#         self.search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
#                                    font=self.default_font, width=30)
#         self.search_entry.grid(row=0, column=1, padx=5)
#         self.search_entry.bind('<Return>', lambda e: self.search_news())
        
#         tk.Label(search_frame, text="دسته‌بندی:", font=self.default_font).grid(row=0, column=2, padx=5)
#         self.category_var = tk.StringVar()
#         categories = ['تکنولوژی', 'ورزش', 'سیاست', 'اقتصاد', 'عمومی']
#         self.category_combo = ttk.Combobox(search_frame, textvariable=self.category_var, 
#                                          values=categories, font=self.default_font, width=20)
#         self.category_combo.grid(row=0, column=3, padx=5)
        
#         tk.Label(search_frame, text="از تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=0, padx=5)
#         self.start_date_var = tk.StringVar()
#         self.start_date_entry = tk.Entry(search_frame, textvariable=self.start_date_var, 
#                                         font=self.default_font, width=15)
#         self.start_date_entry.grid(row=1, column=1, padx=5)
        
#         tk.Label(search_frame, text="تا تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=2, padx=5)
#         self.end_date_var = tk.StringVar()
#         self.end_date_entry = tk.Entry(search_frame, textvariable=self.end_date_var, 
#                                       font=self.default_font, width=15)
#         self.end_date_entry.grid(row=1, column=3, padx=5)
        
#         self.search_btn = tk.Button(search_frame, text="جستجو", 
#                                   command=self.search_news, font=self.default_font)
#         self.search_btn.grid(row=0, column=4, padx=5, rowspan=2)
        
#         # Control Frame
#         control_frame = ttk.Frame(main_frame)
#         control_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
#         self.scrape_btn = tk.Button(control_frame, text="جمع‌آوری اخبار جدید", 
#                                   command=self.start_scraping, font=self.default_font, bg='green', fg='white')
#         self.scrape_btn.grid(row=0, column=0, padx=5)
        
#         self.show_all_btn = tk.Button(control_frame, text="نمایش همه اخبار", 
#                                     command=self.show_all_news, font=self.default_font, bg='orange', fg='white')
#         self.show_all_btn.grid(row=0, column=1, padx=5)
        
#         self.stats_btn = tk.Button(control_frame, text="آمار پایگاه داده", 
#                                  command=self.show_stats, font=self.default_font, bg='purple', fg='white')
#         self.stats_btn.grid(row=0, column=2, padx=5)
        
#         self.export_btn = tk.Button(control_frame, text="خروجی CSV", 
#                                   command=self.export_to_csv, font=self.default_font, bg='blue', fg='white')
#         self.export_btn.grid(row=0, column=3, padx=5)
        
#         # Status Bar
#         self.status_var = tk.StringVar()
#         self.status_var.set("آماده...")
#         self.status_label = tk.Label(main_frame, textvariable=self.status_var, 
#                                    font=self.default_font, relief=tk.SUNKEN, anchor=tk.W)
#         self.status_label.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
#         self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
#         self.progress.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
#         # Results Frame
#         results_frame = ttk.Frame(main_frame)
#         results_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
#         columns = ('عنوان', 'خلاصه', 'تاریخ', 'دسته‌بندی', 'منبع')
#         self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=20)
        
#         self.results_tree.heading('عنوان', text='عنوان')
#         self.results_tree.heading('خلاصه', text='خلاصه')
#         self.results_tree.heading('تاریخ', text='تاریخ')
#         self.results_tree.heading('دسته‌بندی', text='دسته‌بندی')
#         self.results_tree.heading('منبع', text='منبع')
        
#         self.results_tree.column('عنوان', width=300)
#         self.results_tree.column('خلاصه', width=400)
#         self.results_tree.column('تاریخ', width=150)
#         self.results_tree.column('دسته‌بندی', width=100)
#         self.results_tree.column('منبع', width=100)
        
#         scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
#         self.results_tree.configure(yscrollcommand=scrollbar.set)
        
#         self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
#         scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
#         self.results_tree.bind('<Double-1>', self.show_full_article)
        
#         self.root.columnconfigure(0, weight=1)
#         self.root.rowconfigure(0, weight=1)
#         main_frame.columnconfigure(0, weight=1)
#         main_frame.rowconfigure(5, weight=1)
#         results_frame.columnconfigure(0, weight=1)
#         results_frame.rowconfigure(0, weight=1)
        
#         self.show_all_news()
    
#     def validate_date(self, date_str):
#         """Validate date format (YYYY-MM-DD)"""
#         try:
#             datetime.strptime(date_str, '%Y-%m-%d')
#             return True
#         except ValueError:
#             return False
    
#     def search_news(self):
#         """Search news articles with filters"""
#         query = self.search_var.get().strip()
#         category = self.category_var.get().strip() or None
#         start_date = self.start_date_var.get().strip()
#         end_date = self.end_date_var.get().strip()
        
#         if not query:
#             messagebox.showwarning("هشدار", "لطفاً کلمه کلیدی را وارد کنید")
#             return
        
#         if start_date and not self.validate_date(start_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ شروع نامعتبر است (YYYY-MM-DD)")
#             return
        
#         if end_date and not self.validate_date(end_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ پایان نامعتبر است (YYYY-MM-DD)")
#             return
        
#         self.status_var.set(f"در حال جستجو برای: {query}")
#         self.progress.start()
        
#         def search_thread():
#             try:
#                 results = self.database.search_news(query, category, start_date, end_date)
#                 self.root.after(0, lambda: self.display_results(results, f"نتایج جستجو برای: {query}"))
#             except Exception as e:
#                 self.root.after(0, lambda: messagebox.showerror("خطا", f"خطا در جستجو: {e}"))
#             finally:
#                 self.root.after(0, self.progress.stop)
        
#         threading.Thread(target=search_thread, daemon=True).start()
    
#     def show_all_news(self):
#         """Display all news articles"""
#         self.status_var.set("در حال بارگذاری اخبار...")
#         self.progress.start()
        
#         def load_thread():
#             try:
#                 results = self.database.get_all_news()
#                 self.root.after(0, lambda: self.display_results(results, "آخرین اخبار"))
#             except Exception as e:
#                 self.root.after(0, lambda: messagebox.showerror("خطا", f"خطا در بارگذاری: {e}"))
#             finally:
#                 self.root.after(0, self.progress.stop)
        
#         threading.Thread(target=load_thread, daemon=True).start()
    
#     def display_results(self, results, title):
#         """Display search results"""
#         for item in self.results_tree.get_children():
#             self.results_tree.delete(item)
        
#         for result in results:
#             news_id, title_text, summary, _, _, date_pub, category, source = result
            
#             title_short = title_text[:50] + "..." if len(title_text) > 50 else title_text
#             summary_short = summary[:80] + "..." if len(summary) > 80 else summary
            
#             try:
#                 if date_pub:
#                     date_formatted = datetime.fromisoformat(date_pub.replace('Z', '+00:00')).strftime('%Y/%m/%d')
#                 else:
#                     date_formatted = "نامشخص"
#             except:
#                 date_formatted = "نامشخص"
            
#             self.results_tree.insert('', 'end', values=(
#                 title_short,
#                 summary_short,
#                 date_formatted,
#                 category or "عمومی",
#                 source or "نامشخص"
#             ), tags=(news_id,))
        
#         self.status_var.set(f"{title} - {len(results)} نتیجه یافت شد")
        
#         # Export results to CSV
#         if results:
#             df = pd.DataFrame(
#                 [(r[1], r[2], r[5], r[6], r[7]) for r in results],
#                 columns=['Title', 'Summary', 'Date Published', 'Category', 'Source']
#             )
#             df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
    
#     def show_full_article(self, event):
#         """Show full article"""
#         selection = self.results_tree.selection()
#         if not selection:
#             return
        
#         item = self.results_tree.item(selection[0])
#         news_id = item['tags'][0]
        
#         with sqlite3.connect(self.database.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('SELECT title, content, url, source FROM news WHERE id = ?', (news_id,))
#             result = cursor.fetchone()
        
#         if not result:
#             return
        
#         title, content, url, source = result
        
#         article_window = tk.Toplevel(self.root)
#         article_window.title(f"مقاله: {title[:50]}")
#         article_window.geometry("800x600")
        
#         main_frame = ttk.Frame(article_window, padding="10")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         title_label = tk.Label(main_frame, text=title, font=self.title_font, 
#                               wraplength=780, justify=tk.RIGHT)
#         title_label.pack(pady=10)
        
#         source_label = tk.Label(main_frame, text=f"منبع: {source} ({url})", font=self.default_font, 
#                                fg='blue', cursor='hand2')
#         source_label.pack(pady=5)
        
#         content_text = scrolledtext.ScrolledText(main_frame, font=self.default_font, 
#                                                wrap=tk.WORD, height=25)
#         content_text.pack(fill=tk.BOTH, expand=True, pady=10)
#         content_text.insert(tk.END, content or "محتوای کامل در دسترس نیست")
#         content_text.config(state=tk.DISABLED)
        
#         close_btn = tk.Button(main_frame, text="بستن", command=article_window.destroy,
#                             font=self.default_font)
#         close_btn.pack(pady=10)
    
#     def start_scraping(self):
#         """Start scraping news"""
#         query = self.search_var.get().strip() or "technology"
#         category = self.category_var.get().strip() or None
#         start_date = self.start_date_var.get().strip() or (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
#         end_date = self.end_date_var.get().strip() or datetime.now().strftime('%Y-%m-%d')
        
#         if not self.validate_date(start_date) or not self.validate_date(end_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ نامعتبر است (YYYY-MM-DD)")
#             return
        
#         if messagebox.askyesno("تأیید", "آیا می‌خواهید اخبار جدید را جمع‌آوری کنید؟"):
#             self.scrape_btn.config(state=tk.DISABLED, text="در حال جمع‌آوری...")
#             self.progress.start()
            
#             def scrape_thread():
#                 try:
#                     total_scraped = 0
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از مجله دیجی‌کالا..."))
#                     scraped = self.scraper.scrape_digikala_mag(pages=2)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از زومیت..."))
#                     scraped = self.scraper.scrape_zoomit(pages=2)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از NewsAPI..."))
#                     scraped = self.scraper.scrape_newsapi(query, category, start_date, end_date)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.scraping_completed(total_scraped))
                    
#                 except Exception as e:
#                     self.root.after(0, lambda: messagebox.showerror("خطا", f"خطا در جمع‌آوری: {e}"))
#                     self.root.after(0, self.scraping_failed)
            
#             threading.Thread(target=scrape_thread, daemon=True).start()
    
#     def scraping_completed(self, count):
#         """Handle scraping completion"""
#         self.progress.stop()
#         self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
#         self.status_var.set(f"جمع‌آوری کامل شد - {count} خبر جدید اضافه شد")
#         messagebox.showinfo("موفقیت", f"{count} خبر جدید با موفقیت اضافه شد")
#         self.show_all_news()
    
#     def scraping_failed(self):
#         """Handle scraping failure"""
#         self.progress.stop()
#         self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
#         self.status_var.set("خطا در جمع‌آوری اخبار")
    
#     def export_to_csv(self):
#         """Export current results to CSV"""
#         results = [self.results_tree.item(item)['values'] for item in self.results_tree.get_children()]
#         if not results:
#             messagebox.showwarning("هشدار", "هیچ نتیجه‌ای برای خروجی وجود ندارد")
#             return
        
#         df = pd.DataFrame(results, columns=['Title', 'Summary', 'Date Published', 'Category', 'Source'])
#         df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
#         messagebox.showinfo("موفقیت", "نتایج با موفقیت به فایل news_articles.csv ذخیره شد")
    
#     def show_stats(self):
#         """Show database statistics with a bar chart using Tkinter Canvas"""
#         stats = self.database.get_stats()
        
#         stats_window = tk.Toplevel(self.root)
#         stats_window.title("آمار پایگاه داده")
#         stats_window.geometry("600x500")
        
#         main_frame = ttk.Frame(stats_window, padding="20")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         tk.Label(main_frame, text="آمار پایگاه داده", font=self.title_font).pack(pady=10)
        
#         tk.Label(main_frame, text=f"تعداد کل اخبار: {stats['total_news']}", 
#                 font=self.default_font).pack(pady=5)
        
#         tk.Label(main_frame, text=f"تعداد جستجوها: {stats['total_searches']}", 
#                 font=self.default_font).pack(pady=5)
        
#         # Prepare data for chart
#         categories = list(stats['category_counts'].keys())
#         counts = list(stats['category_counts'].values())
        
#         # Create a canvas for the bar chart
#         chart_frame = ttk.Frame(main_frame)
#         chart_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        
#         canvas = tk.Canvas(chart_frame, width=500, height=300, bg='white')
#         canvas.pack()
        
#         # Chart parameters
#         bar_width = 80
#         spacing = 20
#         max_height = 200
#         x_start = 50
#         y_start = 250
#         max_count = max(counts, default=1)  # Avoid division by zero
        
#         # Colors for bars (matching the original chartjs colors)
#         colors = ['#4CAF50', '#2196F3', '#FF9800', '#F44336', '#9C27B0']
        
#         # Draw bars
#         for i, (category, count) in enumerate(zip(categories, counts)):
#             bar_height = (count / max_count) * max_height if max_count > 0 else 0
#             x0 = x_start + i * (bar_width + spacing)
#             y0 = y_start - bar_height
#             x1 = x0 + bar_width
#             y1 = y_start
#             canvas.create_rectangle(x0, y0, x1, y1, fill=colors[i % len(colors)])
#             canvas.create_text(x0 + bar_width/2, y1 + 15, text=category, font=self.default_font, angle=45, anchor=tk.N)
#             canvas.create_text(x0 + bar_width/2, y0 - 10, text=str(count), font=self.default_font)
        
#         # Draw axes
#         canvas.create_line(x_start-10, y_start, x_start + len(categories) * (bar_width + spacing), y_start, fill='black')  # X-axis
#         canvas.create_line(x_start-10, y_start, x_start-10, y_start - max_height - 10, fill='black')  # Y-axis
#         canvas.create_text(x_start + len(categories) * (bar_width + spacing) / 2, y_start + 40, text="دسته‌بندی", font=self.default_font)
#         canvas.create_text(x_start - 40, y_start - max_height / 2, text="تعداد اخبار", font=self.default_font, angle=90)
        
#         tk.Button(main_frame, text="بستن", command=stats_window.destroy,
#                  font=self.default_font).pack(pady=20)
    
#     def run(self):
#         """Run the application"""
#         self.root.mainloop()

# if __name__ == "__main__":
#     try:
#         app = NewsSearchApp()
#         app.run()
#     except Exception as e:
#         print(f"Error running application: {e}")
#         import traceback
#         traceback.print_exc()




































































# import tkinter as tk
# from tkinter import ttk, messagebox, scrolledtext
# import sqlite3
# import requests
# from bs4 import BeautifulSoup
# from datetime import datetime, timedelta
# import threading
# import re
# from urllib.parse import urljoin
# import time
# import pandas as pd
# import json

# class NewsDatabase:
#     """Class for managing the news database"""
    
#     def __init__(self, db_name="news_database.db"):
#         self.db_name = db_name
#         self.init_database()
    
#     def init_database(self):
#         """Initialize database tables"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('''
#                 CREATE TABLE IF NOT EXISTS news (
#                     id INTEGER PRIMARY KEY AUTOINCREMENT,
#                     title TEXT NOT NULL,
#                     content TEXT,
#                     summary TEXT,
#                     url TEXT UNIQUE,
#                     date_published TEXT,
#                     category TEXT,
#                     tags TEXT,
#                     source TEXT,
#                     scraped_date TEXT DEFAULT CURRENT_TIMESTAMP
#                 )
#             ''')
#             cursor.execute('''
#                 CREATE TABLE IF NOT EXISTS search_history (
#                     id INTEGER PRIMARY KEY AUTOINCREMENT,
#                     query TEXT,
#                     category TEXT,
#                     start_date TEXT,
#                     end_date TEXT,
#                     search_date TEXT DEFAULT CURRENT_TIMESTAMP,
#                     results_count INTEGER
#                 )
#             ''')
    
#     def insert_news(self, news_data):
#         """Insert new news article into the database"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             try:
#                 cursor.execute('''
#                     INSERT OR REPLACE INTO news 
#                     (title, content, summary, url, date_published, category, tags, source)
#                     VALUES (?, ?, ?, ?, ?, ?, ?, ?)
#                 ''', news_data)
#                 conn.commit()
#                 return True
#             except Exception as e:
#                 print(f"Error inserting data: {e}")
#                 return False
    
#     def search_news(self, query, category=None, start_date=None, end_date=None, limit=50):
#         """Search news articles with filters"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             search_query = f"%{query}%"
#             sql = '''
#                 SELECT id, title, summary, content, url, date_published, category, source
#                 FROM news 
#                 WHERE (title LIKE ? OR content LIKE ? OR summary LIKE ? OR tags LIKE ?)
#             '''
#             params = [search_query, search_query, search_query, search_query]
            
#             if category:
#                 sql += ' AND category = ?'
#                 params.append(category)
            
#             if start_date and end_date:
#                 sql += ' AND date_published BETWEEN ? AND ?'
#                 params.extend([start_date, end_date])
            
#             sql += ' ORDER BY date_published DESC LIMIT ?'
#             params.append(limit)
            
#             cursor.execute(sql, params)
#             results = cursor.fetchall()
            
#             cursor.execute('''
#                 INSERT INTO search_history (query, category, start_date, end_date, results_count)
#                 VALUES (?, ?, ?, ?, ?)
#             ''', (query, category, start_date, end_date, len(results)))
#             conn.commit()
            
#             return results
    
#     def get_all_news(self, limit=100):
#         """Retrieve all news articles"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('''
#                 SELECT id, title, summary, date_published, category, source
#                 FROM news 
#                 ORDER BY date_published DESC
#                 LIMIT ?
#             ''', (limit,))
#             return cursor.fetchall()
    
#     def get_stats(self):
#         """Retrieve database statistics"""
#         with sqlite3.connect(self.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('SELECT COUNT(*) FROM news')
#             news_count = cursor.fetchone()[0]
#             cursor.execute('SELECT COUNT(*) FROM search_history')
#             search_count = cursor.fetchone()[0]
#             cursor.execute('SELECT category, COUNT(*) FROM news GROUP BY category')
#             category_counts = cursor.fetchall()
#             return {
#                 'total_news': news_count,
#                 'total_searches': search_count,
#                 'category_counts': {cat: count for cat, count in category_counts}
#             }

# class NewsScraper:
#     """Class for scraping news from various websites"""
    
#     def __init__(self, database):
#         self.database = database
#         self.session = requests.Session()
#         self.session.headers.update({
#             'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
#         })
#         # Replace with your News API key
#         self.newsapi_key = "YOUR_NEWSAPI_KEY"  # Get from https://newsapi.org
    
#     def scrape_digikala_mag(self, pages=2):
#         """Scrape news from Digikala Magazine"""
#         base_url = "https://www.digikala.com/mag/category/technology/"
#         scraped_count = 0
        
#         for page in range(1, pages + 1):
#             try:
#                 url = f"{base_url}?pageno={page}"
#                 response = self.session.get(url, timeout=10)
#                 response.raise_for_status()
                
#                 soup = BeautifulSoup(response.content, 'html.parser')
#                 articles = soup.find_all('article', class_='c-post-item')
                
#                 for article in articles:
#                     try:
#                         title_elem = article.find('h2', class_='c-post-item__title')
#                         if not title_elem:
#                             continue
                        
#                         title = title_elem.get_text(strip=True)
#                         link_elem = title_elem.find('a')
#                         if not link_elem:
#                             continue
                        
#                         article_url = urljoin(base_url, link_elem.get('href'))
#                         summary_elem = article.find('div', class_='c-post-item__excerpt')
#                         summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
#                         date_elem = article.find('time', class_='c-post-item__date')
#                         date_published = date_elem.get('datetime') if date_elem else datetime.now().isoformat()
                        
#                         content = self.get_article_content(article_url)
                        
#                         news_data = (
#                             title,
#                             content,
#                             summary,
#                             article_url,
#                             date_published,
#                             'تکنولوژی',
#                             'دیجی‌کالا، تکنولوژی',
#                             'Digikala'
#                         )
                        
#                         if self.database.insert_news(news_data):
#                             scraped_count += 1
                        
#                         time.sleep(1)
                        
#                     except Exception as e:
#                         print(f"Error processing Digikala article: {e}")
#                         continue
                
#             except Exception as e:
#                 print(f"Error on Digikala page {page}: {e}")
#                 continue
        
#         return scraped_count
    
#     def scrape_zoomit(self, pages=2):
#         """Scrape news from Zoomit"""
#         base_url = "https://www.zoomit.ir/technology/"
#         scraped_count = 0
        
#         for page in range(1, pages + 1):
#             try:
#                 url = f"{base_url}?page={page}"
#                 response = self.session.get(url, timeout=10)
#                 response.raise_for_status()
                
#                 soup = BeautifulSoup(response.content, 'html.parser')
#                 articles = soup.find_all('article', class_='c-list-item')
                
#                 for article in articles:
#                     try:
#                         title_elem = article.find('h3', class_='c-list-item__title')
#                         if not title_elem:
#                             continue
                        
#                         title_link = title_elem.find('a')
#                         if not title_link:
#                             continue
                        
#                         title = title_link.get_text(strip=True)
#                         article_url = urljoin(base_url, title_link.get('href'))
#                         summary_elem = article.find('p', class_='c-list-item__excerpt')
#                         summary = summary_elem.get_text(strip=True) if summary_elem else title[:200]
                        
#                         content = self.get_article_content(article_url)
                        
#                         news_data = (
#                             title,
#                             content,
#                             summary,
#                             article_url,
#                             datetime.now().isoformat(),
#                             'اخبار تکنولوژی',
#                             'زومیت، تکنولوژی، اخبار',
#                             'Zoomit'
#                         )
                        
#                         if self.database.insert_news(news_data):
#                             scraped_count += 1
                        
#                         time.sleep(1)
                        
#                     except Exception as e:
#                         print(f"Error processing Zoomit article: {e}")
#                         continue
                
#             except Exception as e:
#                 print(f"Error on Zoomit page {page}: {e}")
#                 continue
        
#         return scraped_count
    
#     def scrape_newsapi(self, keyword, category, start_date, end_date):
#         """Fetch news from News API"""
#         url = "https://newsapi.org/v2/everything"
#         params = {
#             'q': keyword,
#             'apiKey': self.newsapi_key,
#             'language': 'en',
#             'sortBy': 'publishedAt',
#             'from': start_date,
#             'to': end_date
#         }
#         if category:
#             params['category'] = category
        
#         scraped_count = 0
#         try:
#             response = self.session.get(url, params=params, timeout=10)
#             response.raise_for_status()
#             data = response.json()
            
#             if data.get('status') != 'ok':
#                 print(f"News API error: {data.get('message')}")
#                 return scraped_count
            
#             for article in data.get('articles', []):
#                 try:
#                     title = article.get('title', 'No Title')
#                     content = article.get('content', '') or article.get('description', '')[:2000]
#                     summary = article.get('description', title[:200])
#                     article_url = article.get('url', '')
#                     date_published = article.get('publishedAt', datetime.now().isoformat())
#                     source = article.get('source', {}).get('name', 'NewsAPI')
                    
#                     news_data = (
#                         title,
#                         content,
#                         summary,
#                         article_url,
#                         date_published,
#                         category or 'عمومی',
#                         f"{keyword}, {category or 'اخبار'}",
#                         source
#                     )
                    
#                     if self.database.insert_news(news_data):
#                         scraped_count += 1
                
#                 except Exception as e:
#                     print(f"Error processing NewsAPI article: {e}")
#                     continue
            
#             time.sleep(1)
        
#         except Exception as e:
#             print(f"Error fetching from NewsAPI: {e}")
        
#         return scraped_count
    
#     def get_article_content(self, url):
#         """Extract full article content"""
#         try:
#             response = self.session.get(url, timeout=10)
#             response.raise_for_status()
#             soup = BeautifulSoup(response.content, 'html.parser')
            
#             content_selectors = [
#                 'div.c-content',
#                 'div.c-post-content',
#                 'div.entry-content',
#                 'article',
#                 'div.article-body'
#             ]
            
#             for selector in content_selectors:
#                 content_elem = soup.select_one(selector)
#                 if content_elem:
#                     for unwanted in content_elem.find_all(['script', 'style', 'nav', 'footer']):
#                         unwanted.decompose()
#                     content = content_elem.get_text(strip=True, separator=' ')
#                     return content[:2000]
            
#             return ""
        
#         except Exception as e:
#             print(f"Error extracting content from {url}: {e}")
#             return ""

# class NewsSearchApp:
#     """User interface for the news search engine"""
    
#     def __init__(self):
#         self.database = NewsDatabase()
#         self.scraper = NewsScraper(self.database)
        
#         self.root = tk.Tk()
#         self.root.title("موتور جستجوی جامع اخبار")
#         self.root.geometry("1200x800")
        
#         self.default_font = ('Arial', 10)
#         self.title_font = ('Arial', 12, 'bold')
        
#         self.setup_ui()
    
#     def setup_ui(self):
#         """Set up the user interface"""
#         main_frame = ttk.Frame(self.root, padding="10")
#         main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
#         title_label = tk.Label(main_frame, text="موتور جستجوی جامع اخبار", 
#                               font=('Arial', 16, 'bold'), fg='blue')
#         title_label.grid(row=0, column=0, columnspan=4, pady=10)
        
#         # Search Frame
#         search_frame = ttk.Frame(main_frame)
#         search_frame.grid(row=1, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
#         tk.Label(search_frame, text="کلمه کلیدی:", font=self.default_font).grid(row=0, column=0, padx=5)
#         self.search_var = tk.StringVar()
#         self.search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
#                                    font=self.default_font, width=30)
#         self.search_entry.grid(row=0, column=1, padx=5)
#         self.search_entry.bind('<Return>', lambda e: self.search_news())
        
#         tk.Label(search_frame, text="دسته‌بندی:", font=self.default_font).grid(row=0, column=2, padx=5)
#         self.category_var = tk.StringVar()
#         categories = ['تکنولوژی', 'ورزش', 'سیاست', 'اقتصاد', 'عمومی']
#         self.category_combo = ttk.Combobox(search_frame, textvariable=self.category_var, 
#                                          values=categories, font=self.default_font, width=20)
#         self.category_combo.grid(row=0, column=3, padx=5)
        
#         tk.Label(search_frame, text="از تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=0, padx=5)
#         self.start_date_var = tk.StringVar()
#         self.start_date_entry = tk.Entry(search_frame, textvariable=self.start_date_var, 
#                                         font=self.default_font, width=15)
#         self.start_date_entry.grid(row=1, column=1, padx=5)
        
#         tk.Label(search_frame, text="تا تاریخ (YYYY-MM-DD):", font=self.default_font).grid(row=1, column=2, padx=5)
#         self.end_date_var = tk.StringVar()
#         self.end_date_entry = tk.Entry(search_frame, textvariable=self.end_date_var, 
#                                       font=self.default_font, width=15)
#         self.end_date_entry.grid(row=1, column=3, padx=5)
        
#         self.search_btn = tk.Button(search_frame, text="جستجو", 
#                                   command=self.search_news, font=self.default_font)
#         self.search_btn.grid(row=0, column=4, padx=5, rowspan=2)
        
#         # Control Frame
#         control_frame = ttk.Frame(main_frame)
#         control_frame.grid(row=2, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=10)
        
#         self.scrape_btn = tk.Button(control_frame, text="جمع‌آوری اخبار جدید", 
#                                   command=self.start_scraping, font=self.default_font, bg='green', fg='white')
#         self.scrape_btn.grid(row=0, column=0, padx=5)
        
#         self.show_all_btn = tk.Button(control_frame, text="نمایش همه اخبار", 
#                                     command=self.show_all_news, font=self.default_font, bg='orange', fg='white')
#         self.show_all_btn.grid(row=0, column=1, padx=5)
        
#         self.stats_btn = tk.Button(control_frame, text="آمار پایگاه داده", 
#                                  command=self.show_stats, font=self.default_font, bg='purple', fg='white')
#         self.stats_btn.grid(row=0, column=2, padx=5)
        
#         self.export_btn = tk.Button(control_frame, text="خروجی CSV", 
#                                   command=self.export_to_csv, font=self.default_font, bg='blue', fg='white')
#         self.export_btn.grid(row=0, column=3, padx=5)
        
#         # Status Bar
#         self.status_var = tk.StringVar()
#         self.status_var.set("آماده...")
#         self.status_label = tk.Label(main_frame, textvariable=self.status_var, 
#                                    font=self.default_font, relief=tk.SUNKEN, anchor=tk.W)
#         self.status_label.grid(row=3, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
#         self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
#         self.progress.grid(row=4, column=0, columnspan=4, sticky=(tk.W, tk.E), pady=5)
        
#         # Results Frame
#         results_frame = ttk.Frame(main_frame)
#         results_frame.grid(row=5, column=0, columnspan=4, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
#         columns = ('عنوان', 'خلاصه', 'تاریخ', 'دسته‌بندی', 'منبع')
#         self.results_tree = ttk.Treeview(results_frame, columns=columns, show='headings', height=20)
        
#         self.results_tree.heading('عنوان', text='عنوان')
#         self.results_tree.heading('خلاصه', text='خلاصه')
#         self.results_tree.heading('تاریخ', text='تاریخ')
#         self.results_tree.heading('دسته‌بندی', text='دسته‌بندی')
#         self.results_tree.heading('منبع', text='منبع')
        
#         self.results_tree.column('عنوان', width=300)
#         self.results_tree.column('خلاصه', width=400)
#         self.results_tree.column('تاریخ', width=150)
#         self.results_tree.column('دسته‌بندی', width=100)
#         self.results_tree.column('منبع', width=100)
        
#         scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
#         self.results_tree.configure(yscrollcommand=scrollbar.set)
        
#         self.results_tree.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
#         scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        
#         self.results_tree.bind('<Double-1>', self.show_full_article)
        
#         self.root.columnconfigure(0, weight=1)
#         self.root.rowconfigure(0, weight=1)
#         main_frame.columnconfigure(0, weight=1)
#         main_frame.rowconfigure(5, weight=1)
#         results_frame.columnconfigure(0, weight=1)
#         results_frame.rowconfigure(0, weight=1)
        
#         self.show_all_news()
    
#     def validate_date(self, date_str):
#         """Validate date format (YYYY-MM-DD)"""
#         try:
#             datetime.strptime(date_str, '%Y-%m-%d')
#             return True
#         except ValueError:
#             return False
    
#     def search_news(self):
#         """Search news articles with filters"""
#         query = self.search_var.get().strip()
#         category = self.category_var.get().strip() or None
#         start_date = self.start_date_var.get().strip()
#         end_date = self.end_date_var.get().strip()
        
#         if not query:
#             messagebox.showwarning("هشدار", "لطفاً کلمه کلیدی را وارد کنید")
#             return
        
#         if start_date and not self.validate_date(start_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ شروع نامعتبر است (YYYY-MM-DD)")
#             return
        
#         if end_date and not self.validate_date(end_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ پایان نامعتبر است (YYYY-MM-DD)")
#             return
        
#         self.status_var.set(f"در حال جستجو برای: {query}")
#         self.progress.start()
        
#         def search_thread():
#             try:
#                 results = self.database.search_news(query, category, start_date, end_date)
#                 self.root.after(0, lambda: self.display_results(results, f"نتایج جستجو برای: {query}"))
#             except Exception as e:
#                 self.root.after(0, lambda: messagebox.showerror("خطا", f"خطا در جستجو: {e}"))
#             finally:
#                 self.root.after(0, self.progress.stop)
        
#         threading.Thread(target=search_thread, daemon=True).start()
    
#     def show_all_news(self):
#         """Display all news articles"""
#         self.status_var.set("در حال بارگذاری اخبار...")
#         self.progress.start()
        
#         def load_thread():
#             try:
#                 results = self.database.get_all_news()
#                 self.root.after(0, lambda: self.display_results(results, "آخرین اخبار"))
#             except Exception as e:
#                 self.root.after(0, lambda: messagebox.showerror("خطا", f"خطا در بارگذاری: {e}"))
#             finally:
#                 self.root.after(0, self.progress.stop)
        
#         threading.Thread(target=load_thread, daemon=True).start()
    
#     def display_results(self, results, title):
#         """Display search results"""
#         for item in self.results_tree.get_children():
#             self.results_tree.delete(item)
        
#         for result in results:
#             news_id, title_text, summary, _, _, date_pub, category, source = result
            
#             title_short = title_text[:50] + "..." if len(title_text) > 50 else title_text
#             summary_short = summary[:80] + "..." if len(summary) > 80 else summary
            
#             try:
#                 if date_pub:
#                     date_formatted = datetime.fromisoformat(date_pub.replace('Z', '+00:00')).strftime('%Y/%m/%d')
#                 else:
#                     date_formatted = "نامشخص"
#             except:
#                 date_formatted = "نامشخص"
            
#             self.results_tree.insert('', 'end', values=(
#                 title_short,
#                 summary_short,
#                 date_formatted,
#                 category or "عمومی",
#                 source or "نامشخص"
#             ), tags=(news_id,))
        
#         self.status_var.set(f"{title} - {len(results)} نتیجه یافت شد")
        
#         # Export results to CSV
#         if results:
#             df = pd.DataFrame(
#                 [(r[1], r[2], r[5], r[6], r[7]) for r in results],
#                 columns=['Title', 'Summary', 'Date Published', 'Category', 'Source']
#             )
#             df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
    
#     def show_full_article(self, event):
#         """Show full article"""
#         selection = self.results_tree.selection()
#         if not selection:
#             return
        
#         item = self.results_tree.item(selection[0])
#         news_id = item['tags'][0]
        
#         with sqlite3.connect(self.database.db_name) as conn:
#             cursor = conn.cursor()
#             cursor.execute('SELECT title, content, url, source FROM news WHERE id = ?', (news_id,))
#             result = cursor.fetchone()
        
#         if not result:
#             return
        
#         title, content, url, source = result
        
#         article_window = tk.Toplevel(self.root)
#         article_window.title(f"مقاله: {title[:50]}")
#         article_window.geometry("800x600")
        
#         main_frame = ttk.Frame(article_window, padding="10")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         title_label = tk.Label(main_frame, text=title, font=self.title_font, 
#                               wraplength=780, justify=tk.RIGHT)
#         title_label.pack(pady=10)
        
#         source_label = tk.Label(main_frame, text=f"منبع: {source} ({url})", font=self.default_font, 
#                                fg='blue', cursor='hand2')
#         source_label.pack(pady=5)
        
#         content_text = scrolledtext.ScrolledText(main_frame, font=self.default_font, 
#                                                wrap=tk.WORD, height=25)
#         content_text.pack(fill=tk.BOTH, expand=True, pady=10)
#         content_text.insert(tk.END, content or "محتوای کامل در دسترس نیست")
#         content_text.config(state=tk.DISABLED)
        
#         close_btn = tk.Button(main_frame, text="بستن", command=article_window.destroy,
#                             font=self.default_font)
#         close_btn.pack(pady=10)
    
#     def start_scraping(self):
#         """Start scraping news"""
#         query = self.search_var.get().strip() or "technology"
#         category = self.category_var.get().strip() or None
#         start_date = self.start_date_var.get().strip() or (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
#         end_date = self.end_date_var.get().strip() or datetime.now().strftime('%Y-%m-%d')
        
#         if not self.validate_date(start_date) or not self.validate_date(end_date):
#             messagebox.showwarning("هشدار", "فرمت تاریخ نامعتبر است (YYYY-MM-DD)")
#             return
        
#         if messagebox.askyesno("تأیید", "آیا می‌خواهید اخبار جدید را جمع‌آوری کنید؟"):
#             self.scrape_btn.config(state=tk.DISABLED, text="در حال جمع‌آوری...")
#             self.progress.start()
            
#             def scrape_thread():
#                 try:
#                     total_scraped = 0
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از مجله دیجی‌کالا..."))
#                     scraped = self.scraper.scrape_digikala_mag(pages=2)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از زومیت..."))
#                     scraped = self.scraper.scrape_zoomit(pages=2)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.status_var.set("جمع‌آوری از NewsAPI..."))
#                     scraped = self.scraper.scrape_newsapi(query, category, start_date, end_date)
#                     total_scraped += scraped
                    
#                     self.root.after(0, lambda: self.scraping_completed(total_scraped))
                    
#                 except Exception as e:
#                     self.root.after(0, lambda: messagebox.showerror("خطا", f"خطا در جمع‌آوری: {e}"))
#                     self.root.after(0, self.scraping_failed)
            
#             threading.Thread(target=scrape_thread, daemon=True).start()
    
#     def scraping_completed(self, count):
#         """Handle scraping completion"""
#         self.progress.stop()
#         self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
#         self.status_var.set(f"جمع‌آوری کامل شد - {count} خبر جدید اضافه شد")
#         messagebox.showinfo("موفقیت", f"{count} خبر جدید با موفقیت اضافه شد")
#         self.show_all_news()
    
#     def scraping_failed(self):
#         """Handle scraping failure"""
#         self.progress.stop()
#         self.scrape_btn.config(state=tk.NORMAL, text="جمع‌آوری اخبار جدید")
#         self.status_var.set("خطا در جمع‌آوری اخبار")
    
#     def export_to_csv(self):
#         """Export current results to CSV"""
#         results = [self.results_tree.item(item)['values'] for item in self.results_tree.get_children()]
#         if not results:
#             messagebox.showwarning("هشدار", "هیچ نتیجه‌ای برای خروجی وجود ندارد")
#             return
        
#         df = pd.DataFrame(results, columns=['Title', 'Summary', 'Date Published', 'Category', 'Source'])
#         df.to_csv('news_articles.csv', index=False, encoding='utf-8-sig')
#         messagebox.showinfo("موفقیت", "نتایج با موفقیت به فایل news_articles.csv ذخیره شد")
    
#     def show_stats(self):
#         """Show database statistics with a chart"""
#         stats = self.database.get_stats()
        
#         stats_window = tk.Toplevel(self.root)
#         stats_window.title("آمار پایگاه داده")
#         stats_window.geometry("600x400")
        
#         main_frame = ttk.Frame(stats_window, padding="20")
#         main_frame.pack(fill=tk.BOTH, expand=True)
        
#         tk.Label(main_frame, text="آمار پایگاه داده", font=self.title_font).pack(pady=10)
        
#         tk.Label(main_frame, text=f"تعداد کل اخبار: {stats['total_news']}", 
#                 font=self.default_font).pack(pady=5)
        
#         tk.Label(main_frame, text=f"تعداد جستجوها: {stats['total_searches']}", 
#                 font=self.default_font).pack(pady=5)
        
#         # Prepare data for chart
#         categories = list(stats['category_counts'].keys())
#         counts = list(stats['category_counts'].values())
        
#         ```chartjs
#         {
#             "type": "bar",
#             "data": {
#                 "labels": categories,
#                 "datasets": [{
#                     "label": "تعداد اخبار در هر دسته‌بندی",
#                     "data": counts,
#                     "backgroundColor": ["#4CAF50", "#2196F3", "#FF9800", "#F44336", "#9C27B0"],
#                     "borderColor": ["#388E3C", "#1976D2", "#F57C00", "#D32F2F", "#7B1FA2"],
#                     "borderWidth": 1
#                 }]
#             },
#             "options": {
#                 "scales": {
#                     "y": {
#                         "beginAtZero": true,
#                         "title": {
#                             "display": true,
#                             "text": "تعداد اخبار"
#                         }
#                     },
#                     "x": {
#                         "title": {
#                             "display": true,
#                             "text": "دسته‌بندی"
#                         }
#                     }
#                 },
#                 "plugins": {
#                     "legend": {
#                         "display": false
#                     }
#                 }
#             }
#         }
#                 # Continue the show_stats method after the chartjs block
#         tk.Button(main_frame, text="بستن", command=stats_window.destroy,
#                     font=self.default_font).pack(pady=20)
    
#     def run(self):
#         """Run the application"""
#         self.root.mainloop()

# if __name__ == "__main__":
#     try:
#         app = NewsSearchApp()
#         app.run()
#     except Exception as e:
#         print(f"Error running application: {e}")
#         import traceback
#         traceback.print_exc()
































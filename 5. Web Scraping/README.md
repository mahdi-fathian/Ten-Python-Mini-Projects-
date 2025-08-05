# Web Scraping Project

A Python-based web scraping tool that extracts news articles from Digiato's AI section and other sources. This project demonstrates web scraping techniques using BeautifulSoup and requests libraries, along with data storage in multiple formats.

## Features

- Extract news articles from Digiato's AI section
- Save data in both Excel and text formats
- Handle different HTML structures with flexible selectors
- Error handling and user-agent rotation
- Clean and format extracted text
- Support for pagination (if needed)

## Requirements

- Python 3.6+
- Required packages:
  - beautifulsoup4
  - requests
  - pandas
  - openpyxl (for Excel support)
  - lxml (for faster HTML parsing)

## Installation

1. Clone the repository
2. Install the required packages:
   ```
   pip install beautifulsoup4 requests pandas openpyxl lxml
   ```

## Usage

### Basic Usage

```python
from web_scraper import DigiatoScraper

# Create a scraper instance
scraper = DigiatoScraper()

# Scrape AI news from Digiato
articles = scraper.scrape_ai_news()

# Save to Excel
scraper.save_to_excel(articles, 'ai_news.xlsx')

# Save to text file
scraper.save_to_text(articles, 'ai_news.txt')
```

### Advanced Usage

```python
from web_scraper import DigiatoScraper

# Customize the scraper
scraper = DigiatoScraper(
    base_url="https://digiato.com/topic/tech/artificial-intelligence",
    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    timeout=10
)

# Scrape multiple pages
all_articles = []
for page in range(1, 4):  # First 3 pages
    articles = scraper.scrape_ai_news(page=page)
    all_articles.extend(articles)
    print(f"Scraped {len(articles)} articles from page {page}")

# Process and analyze the data
import pandas as pd
df = pd.DataFrame(all_articles)
print(f"Total articles scraped: {len(df)}")
print("\nSample data:")
print(df.head())
```

## Project Structure

```
web_scraping/
├── web_scraper.py     # Main scraper class
├── requirements.txt   # Project dependencies
├── example.py        # Usage examples
└── README.md         # This file
```

## Error Handling

The scraper includes basic error handling for:
- Network errors (retries with exponential backoff)
- HTML parsing errors
- Missing or unexpected page structures
- Rate limiting (with delays between requests)

## Customization

You can customize the scraper by:
- Modifying the CSS selectors in the `_parse_article` method
- Adjusting the request headers and timeouts
- Adding proxy support
- Implementing additional data processing methods

## Legal Considerations

- Always check the website's `robots.txt` before scraping
- Respect the website's terms of service
- Add delays between requests to avoid overloading the server
- Consider using the website's official API if available

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

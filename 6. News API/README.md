# News API Project

A Python application that demonstrates how to use the NewsAPI to fetch, analyze, and visualize news articles. This project showcases API integration, data processing, and basic natural language processing.

## Features

- Fetch news articles from various sources using NewsAPI
- Filter news by keywords, categories, and date ranges
- Perform basic sentiment analysis on article titles and descriptions
- Save results to CSV and JSON formats
- Generate word clouds from article content
- Simple command-line interface for interaction

## Requirements

- Python 3.7+
- NewsAPI key (free tier available at [newsapi.org](https://newsapi.org/))
- Required Python packages (see `requirements.txt`)

## Installation

1. Clone this repository
2. Install the required packages:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root and add your NewsAPI key:
   ```
   NEWS_API_KEY=your_api_key_here
   ```

## Usage

### Basic Usage

```python
from news_analyzer import NewsAnalyzer

# Initialize with your API key
analyzer = NewsAnalyzer(api_key="your_api_key")

# Fetch top headlines
headlines = analyzer.get_top_headlines(
    query="artificial intelligence",
    language="en",
    page_size=10
)

# Analyze sentiment of articles
analysis = analyzer.analyze_articles(headlines)

# Save results
analyzer.save_to_csv(analysis, "ai_news_analysis.csv")
analyzer.generate_wordcloud(analysis, "wordcloud.png")
```

### Command Line Interface

```bash
# Get top headlines about AI
python news_cli.py --query "artificial intelligence" --output ai_news.csv

# Get business news from the last week
python news_cli.py --category business --days 7 --output business_news.csv

# Generate a word cloud from technology news
python news_cli.py --category technology --wordcloud tech_cloud.png
```

## Project Structure

```
news_api/
├── news_analyzer.py    # Main NewsAPI wrapper and analysis functions
├── news_cli.py        # Command-line interface
├── utils.py           # Utility functions
├── requirements.txt   # Project dependencies
├── .env.example      # Example environment variables
└── README.md         # This file
```

## Configuration

Create a `.env` file with the following variables:

```
NEWS_API_KEY=your_api_key_here
CACHE_EXPIRY=3600  # Cache expiration time in seconds (optional)
```

## Error Handling

The application includes error handling for:
- Invalid API keys
- Rate limiting (50 requests per day on free tier)
- Network connectivity issues
- Invalid search parameters

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This project is for educational purposes only. Please respect the NewsAPI terms of service and rate limits.

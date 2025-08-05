import pandas as pd
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
import string
import matplotlib.pyplot as plt
import seaborn as sns
from collections import Counter
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Set style for better plots
plt.style.use('seaborn-v0_8')
sns.set_palette("husl")

# Download required NLTK data - FIXED VERSION
def download_nltk_data():
    print("Downloading NLTK data...")
    try:
        # Download essential NLTK resources
        nltk.download('vader_lexicon', quiet=True)
        nltk.download('stopwords', quiet=True)
        
        # Try to download punkt_tab first (newer version)
        try:
            nltk.download('punkt_tab', quiet=True)
        except:
            # If punkt_tab fails, try the older punkt
            nltk.download('punkt', quiet=True)
        
        print("NLTK data downloaded successfully!")
        return True
    except Exception as e:
        print(f"Error downloading NLTK data: {e}")
        return False

# Alternative tokenization function that doesn't rely on punkt
def safe_word_tokenize(text):
    """Alternative tokenization that doesn't require punkt"""
    if not isinstance(text, str) or not text.strip():
        return []
    
    # Simple word tokenization using regex
    import re
    # Remove punctuation and split on whitespace
    words = re.findall(r'\b[a-zA-Z]+\b', text.lower())
    return words

# Step 1: Load the dataset
def load_dataset():
    try:
        # Try to load the dataset
        df = pd.read_csv("sentimentdataset.csv")
        print(f"Dataset loaded successfully! Shape: {df.shape}")
        return df
    except FileNotFoundError:
        print("Error: Dataset file 'sentimentdataset.csv' not found.")
        print("Please ensure the file is in the same directory as this script.")
        return None

# Step 2: Data exploration
def explore_data(df):
    print("\n" + "="*50)
    print("DATA EXPLORATION")
    print("="*50)
    
    print(f"Dataset shape: {df.shape}")
    print(f"\nColumns: {list(df.columns)}")
    
    # Check for missing values
    print(f"\nMissing values:")
    print(df.isnull().sum())
    
    # Basic info about text column
    if 'Text' in df.columns:
        print(f"\nText column statistics:")
        print(f"Total texts: {len(df['Text'])}")
        print(f"Non-null texts: {df['Text'].notna().sum()}")
        print(f"Average text length: {df['Text'].str.len().mean():.2f} characters")
    
    # Show sample data
    print(f"\nFirst 3 rows:")
    print(df.head(3))

# Step 3: Text preprocessing
def preprocess_text(text):
    """Clean and preprocess text data"""
    if not isinstance(text, str) or pd.isna(text):
        return ""
    
    # Convert to lowercase and strip whitespace
    text = text.lower().strip()
    
    # Remove URLs
    import re
    text = re.sub(r'http\S+|www.\S+', '', text)
    
    # Remove mentions and hashtags (keep the text)
    text = re.sub(r'@\w+|#\w+', '', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove punctuation
    text = text.translate(str.maketrans('', '', string.punctuation))
    
    return text.strip()

# Step 4: Sentiment analysis using VADER
def analyze_sentiment(df):
    print("\n" + "="*50)
    print("SENTIMENT ANALYSIS")
    print("="*50)
    
    # Initialize VADER analyzer
    sid = SentimentIntensityAnalyzer()
    
    def get_sentiment_scores(text):
        if not text:
            return {'compound': 0, 'pos': 0, 'neu': 0, 'neg': 0}
        return sid.polarity_scores(text)
    
    def classify_sentiment(compound_score):
        if compound_score >= 0.05:
            return 'Positive'
        elif compound_score <= -0.05:
            return 'Negative'
        else:
            return 'Neutral'
    
    # Preprocess text
    print("Preprocessing text...")
    df['cleaned_text'] = df['Text'].apply(preprocess_text)
    
    # Get sentiment scores
    print("Analyzing sentiment...")
    sentiment_scores = df['cleaned_text'].apply(get_sentiment_scores)
    
    # Extract individual scores
    df['compound'] = sentiment_scores.apply(lambda x: x['compound'])
    df['positive'] = sentiment_scores.apply(lambda x: x['pos'])
    df['neutral'] = sentiment_scores.apply(lambda x: x['neu'])
    df['negative'] = sentiment_scores.apply(lambda x: x['neg'])
    
    # Classify sentiment
    df['vader_sentiment'] = df['compound'].apply(classify_sentiment)
    
    # Compare with original sentiment if exists
    if 'Sentiment' in df.columns:
        print("\nOriginal vs VADER Sentiment Comparison:")
        comparison = pd.crosstab(df['Sentiment'], df['vader_sentiment'], margins=True)
        print(comparison)
    
    return df

# Step 5: Word frequency analysis - FIXED VERSION
def analyze_word_frequency(df, top_n=15):
    print("\n" + "="*50)
    print("WORD FREQUENCY ANALYSIS")
    print("="*50)
    
    try:
        stop_words = set(stopwords.words('english'))
    except:
        # Fallback stop words if NLTK stopwords not available
        stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'from', 'up', 'about', 'into', 'through', 'during', 'before', 'after', 'above', 'below', 'between', 'among', 'within', 'without', 'under', 'over', 'upon', 'across', 'around', 'since', 'until', 'while', 'during', 'because', 'although', 'though', 'if', 'unless', 'when', 'where', 'why', 'how', 'what', 'which', 'who', 'whom', 'whose', 'that', 'this', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'her', 'its', 'our', 'their', 'mine', 'yours', 'hers', 'ours', 'theirs', 'am', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'must', 'can', 'shall'}
    
    # Add common social media words to stop words
    stop_words.update(['like', 'get', 'go', 'know', 'see', 'would', 'could', 'one', 'two'])
    
    all_words = []
    positive_words = []
    negative_words = []
    
    for idx, text in enumerate(df['cleaned_text']):
        if text:
            try:
                # Try NLTK tokenization first
                words = word_tokenize(text)
            except:
                # Fall back to safe tokenization
                words = safe_word_tokenize(text)
            
            words = [word for word in words if word not in stop_words and word.isalpha() and len(word) > 2]
            all_words.extend(words)
            
            # Separate words by sentiment
            sentiment = df.iloc[idx]['vader_sentiment']
            if sentiment == 'Positive':
                positive_words.extend(words)
            elif sentiment == 'Negative':
                negative_words.extend(words)
    
    # Get frequency counts
    word_freq = Counter(all_words)
    pos_word_freq = Counter(positive_words)
    neg_word_freq = Counter(negative_words)
    
    print(f"Total unique words: {len(word_freq)}")
    print(f"Top {top_n} most frequent words:")
    for word, freq in word_freq.most_common(top_n):
        print(f"  {word}: {freq}")
    
    return word_freq, pos_word_freq, neg_word_freq

# Step 6: Advanced analysis
def advanced_analysis(df):
    print("\n" + "="*50)
    print("ADVANCED ANALYSIS")
    print("="*50)
    
    # Sentiment by platform (if available)
    if 'Platform' in df.columns:
        print("Sentiment by Platform:")
        platform_sentiment = pd.crosstab(df['Platform'], df['vader_sentiment'], normalize='index') * 100
        print(platform_sentiment.round(2))
    
    # Sentiment by country (if available)
    if 'Country' in df.columns:
        print("\nTop 5 Countries by Number of Posts:")
        country_counts = df['Country'].value_counts().head()
        print(country_counts)
    
    # Sentiment over time (if timestamp available)
    if 'Timestamp' in df.columns:
        try:
            df['Timestamp'] = pd.to_datetime(df['Timestamp'])
            df['Date'] = df['Timestamp'].dt.date
            daily_sentiment = df.groupby(['Date', 'vader_sentiment']).size().unstack(fill_value=0)
            print(f"\nSentiment trends over time (showing last 5 days):")
            print(daily_sentiment.tail())
        except:
            print("Could not process timestamp data")

# Step 7: Visualization
def create_visualizations(df, word_freq, pos_word_freq, neg_word_freq):
    print("\n" + "="*50)
    print("CREATING VISUALIZATIONS")
    print("="*50)
    
    # Create a figure with multiple subplots
    fig = plt.figure(figsize=(20, 15))
    
    # Plot 1: Sentiment Distribution (Pie Chart)
    plt.subplot(2, 3, 1)
    sentiment_counts = df['vader_sentiment'].value_counts()
    colors = ['#2E8B57', '#DC143C', '#FFD700']  # Green, Red, Gold
    plt.pie(sentiment_counts.values, labels=sentiment_counts.index, colors=colors, 
            autopct='%1.1f%%', startangle=90)
    plt.title('Sentiment Distribution\n(VADER Analysis)', fontsize=14, fontweight='bold')
    
    # Plot 2: Top 10 Most Frequent Words (Bar Chart)
    plt.subplot(2, 3, 2)
    top_words = dict(word_freq.most_common(10))
    plt.bar(range(len(top_words)), list(top_words.values()), color='skyblue')
    plt.xticks(range(len(top_words)), list(top_words.keys()), rotation=45, ha='right')
    plt.title('Top 10 Most Frequent Words', fontsize=14, fontweight='bold')
    plt.ylabel('Frequency')
    
    # Plot 3: Sentiment Scores Distribution (Histogram)
    plt.subplot(2, 3, 3)
    plt.hist(df['compound'], bins=30, alpha=0.7, color='purple', edgecolor='black')
    plt.axvline(x=0.05, color='green', linestyle='--', label='Positive threshold')
    plt.axvline(x=-0.05, color='red', linestyle='--', label='Negative threshold')
    plt.xlabel('Compound Score')
    plt.ylabel('Frequency')
    plt.title('Distribution of Sentiment Scores', fontsize=14, fontweight='bold')
    plt.legend()
    
    # Plot 4: Positive vs Negative Words (Bar Chart)
    plt.subplot(2, 3, 4)
    pos_words = dict(pos_word_freq.most_common(5))
    neg_words = dict(neg_word_freq.most_common(5))
    
    x_pos = np.arange(len(pos_words))
    x_neg = np.arange(len(neg_words))
    
    plt.barh(x_pos, list(pos_words.values()), color='green', alpha=0.7, label='Positive')
    plt.barh(x_neg - 0.4, list(neg_words.values()), color='red', alpha=0.7, label='Negative')
    
    all_words = list(pos_words.keys()) + list(neg_words.keys())
    plt.yticks(range(len(all_words)), all_words)
    plt.xlabel('Frequency')
    plt.title('Top Words in Positive vs Negative Posts', fontsize=14, fontweight='bold')
    plt.legend()
    
    # Plot 5: Sentiment by Platform (if available)
    if 'Platform' in df.columns:
        plt.subplot(2, 3, 5)
        platform_sentiment = pd.crosstab(df['Platform'], df['vader_sentiment'])
        platform_sentiment.plot(kind='bar', stacked=True, ax=plt.gca(), 
                               color=['red', 'gold', 'green'])
        plt.title('Sentiment Distribution by Platform', fontsize=14, fontweight='bold')
        plt.xticks(rotation=45)
        plt.legend(title='Sentiment')
    
    # Plot 6: Text Length vs Sentiment
    plt.subplot(2, 3, 6)
    df['text_length'] = df['Text'].str.len()
    sentiment_colors = {'Positive': 'green', 'Negative': 'red', 'Neutral': 'gray'}
    
    for sentiment in df['vader_sentiment'].unique():
        data = df[df['vader_sentiment'] == sentiment]['text_length']
        plt.hist(data, alpha=0.6, label=sentiment, bins=20, 
                color=sentiment_colors.get(sentiment, 'blue'))
    
    plt.xlabel('Text Length (characters)')
    plt.ylabel('Frequency')
    plt.title('Text Length Distribution by Sentiment', fontsize=14, fontweight='bold')
    plt.legend()
    
    plt.tight_layout()
    plt.show()
    
    # Additional visualization: Word Cloud (if wordcloud is available)
    try:
        from wordcloud import WordCloud
        
        plt.figure(figsize=(15, 5))
        
        # All words
        plt.subplot(1, 3, 1)
        all_text = ' '.join(df['cleaned_text'].dropna())
        if all_text.strip():
            wordcloud = WordCloud(width=400, height=300, background_color='white').generate(all_text)
            plt.imshow(wordcloud, interpolation='bilinear')
            plt.axis('off')
            plt.title('All Words', fontsize=14, fontweight='bold')
        
        # Positive words
        plt.subplot(1, 3, 2)
        pos_text = ' '.join(df[df['vader_sentiment'] == 'Positive']['cleaned_text'].dropna())
        if pos_text.strip():
            wordcloud_pos = WordCloud(width=400, height=300, background_color='white', 
                                     colormap='Greens').generate(pos_text)
            plt.imshow(wordcloud_pos, interpolation='bilinear')
            plt.axis('off')
            plt.title('Positive Sentiment Words', fontsize=14, fontweight='bold')
        
        # Negative words
        plt.subplot(1, 3, 3)
        neg_text = ' '.join(df[df['vader_sentiment'] == 'Negative']['cleaned_text'].dropna())
        if neg_text.strip():
            wordcloud_neg = WordCloud(width=400, height=300, background_color='white', 
                                     colormap='Reds').generate(neg_text)
            plt.imshow(wordcloud_neg, interpolation='bilinear')
            plt.axis('off')
            plt.title('Negative Sentiment Words', fontsize=14, fontweight='bold')
        
        plt.tight_layout()
        plt.show()
        
    except ImportError:
        print("WordCloud library not available. Install with: pip install wordcloud")
    except Exception as e:
        print(f"Could not create word clouds: {e}")

# Step 8: Generate report
def generate_report(df, word_freq):
    print("\n" + "="*60)
    print("SOCIAL MEDIA SENTIMENT ANALYSIS REPORT")
    print("="*60)
    
    total_posts = len(df)
    sentiment_counts = df['vader_sentiment'].value_counts()
    
    print(f"📊 DATASET OVERVIEW:")
    print(f"   • Total posts analyzed: {total_posts:,}")
    if 'Timestamp' in df.columns:
        try:
            print(f"   • Date range: {df['Timestamp'].min()} to {df['Timestamp'].max()}")
        except:
            print("   • Date range: Could not determine")
    print(f"   • Unique words found: {len(word_freq):,}")
    
    print(f"\n😊 SENTIMENT BREAKDOWN:")
    for sentiment, count in sentiment_counts.items():
        percentage = (count / total_posts) * 100
        emoji = "😊" if sentiment == "Positive" else "😢" if sentiment == "Negative" else "😐"
        print(f"   {emoji} {sentiment}: {count:,} posts ({percentage:.1f}%)")
    
    print(f"\n📈 KEY INSIGHTS:")
    dominant_sentiment = sentiment_counts.index[0]
    dominant_percentage = (sentiment_counts.iloc[0] / total_posts) * 100
    print(f"   • Dominant sentiment: {dominant_sentiment} ({dominant_percentage:.1f}%)")
    
    if 'Platform' in df.columns:
        top_platform = df['Platform'].value_counts().index[0]
        print(f"   • Most active platform: {top_platform}")
    
    avg_compound = df['compound'].mean()
    sentiment_trend = "Positive" if avg_compound > 0.05 else "Negative" if avg_compound < -0.05 else "Neutral"
    print(f"   • Overall sentiment trend: {sentiment_trend} (avg score: {avg_compound:.3f})")
    
    print(f"\n🔤 TOP 5 WORDS:")
    for i, (word, freq) in enumerate(word_freq.most_common(5), 1):
        print(f"   {i}. '{word}' appears {freq:,} times")
    
    print(f"\n" + "="*60)

# Main execution function
def main():
    print("🚀 Starting Social Media Sentiment Analysis...")
    print("="*60)
    
    # Download NLTK data
    if not download_nltk_data():
        print("Warning: Some NLTK features may not work properly")
    
    # Load dataset
    df = load_dataset()
    if df is None:
        return
    
    # Explore data
    explore_data(df)
    
    # Analyze sentiment
    df = analyze_sentiment(df)
    
    # Analyze word frequency
    try:
        word_freq, pos_word_freq, neg_word_freq = analyze_word_frequency(df)
    except Exception as e:
        print(f"Error in word frequency analysis: {e}")
        print("Using fallback method...")
        # Simple fallback
        word_freq = Counter()
        pos_word_freq = Counter()
        neg_word_freq = Counter()
    
    # Advanced analysis
    advanced_analysis(df)
    
    # Create visualizations
    try:
        create_visualizations(df, word_freq, pos_word_freq, neg_word_freq)
    except Exception as e:
        print(f"Error creating visualizations: {e}")
    
    # Generate report
    generate_report(df, word_freq)
    
    print("\n✅ Analysis completed successfully!")
    print("📊 Check the generated plots and summary report above.")
    
    # Save results
    try:
        output_file = 'sentiment_analysis_results.csv'
        df.to_csv(output_file, index=False)
        print(f"💾 Results saved to: {output_file}")
    except Exception as e:
        print(f"⚠️  Could not save results: {e}")

# Run the analysis
if __name__ == "__main__":
    main()
















































































































# import pandas as pd
# import nltk
# from nltk.sentiment.vader import SentimentIntensityAnalyzer
# from nltk.tokenize import word_tokenize
# from nltk.corpus import stopwords
# import string
# import matplotlib.pyplot as plt
# import seaborn as sns
# from collections import Counter
# import numpy as np
# from datetime import datetime
# import warnings
# warnings.filterwarnings('ignore')

# # Set style for better plots
# plt.style.use('seaborn-v0_8')
# sns.set_palette("husl")

# # Download required NLTK data
# print("Downloading NLTK data...")
# nltk.download('vader_lexicon', quiet=True)
# nltk.download('punkt', quiet=True)
# nltk.download('stopwords', quiet=True)
# print("NLTK data downloaded successfully!")

# # Step 1: Load the dataset
# def load_dataset():
#     try:
#         # Try to load the dataset
#         df = pd.read_csv("sentimentdataset.csv")
#         print(f"Dataset loaded successfully! Shape: {df.shape}")
#         return df
#     except FileNotFoundError:
#         print("Error: Dataset file 'sentimentdataset.csv' not found.")
#         print("Please ensure the file is in the same directory as this script.")
#         return None

# # Step 2: Data exploration
# def explore_data(df):
#     print("\n" + "="*50)
#     print("DATA EXPLORATION")
#     print("="*50)
    
#     print(f"Dataset shape: {df.shape}")
#     print(f"\nColumns: {list(df.columns)}")
    
#     # Check for missing values
#     print(f"\nMissing values:")
#     print(df.isnull().sum())
    
#     # Basic info about text column
#     if 'Text' in df.columns:
#         print(f"\nText column statistics:")
#         print(f"Total texts: {len(df['Text'])}")
#         print(f"Non-null texts: {df['Text'].notna().sum()}")
#         print(f"Average text length: {df['Text'].str.len().mean():.2f} characters")
    
#     # Show sample data
#     print(f"\nFirst 3 rows:")
#     print(df.head(3))

# # Step 3: Text preprocessing
# def preprocess_text(text):
#     """Clean and preprocess text data"""
#     if not isinstance(text, str) or pd.isna(text):
#         return ""
    
#     # Convert to lowercase and strip whitespace
#     text = text.lower().strip()
    
#     # Remove URLs
#     import re
#     text = re.sub(r'http\S+|www.\S+', '', text)
    
#     # Remove mentions and hashtags (keep the text)
#     text = re.sub(r'@\w+|#\w+', '', text)
    
#     # Remove extra whitespace
#     text = re.sub(r'\s+', ' ', text)
    
#     # Remove punctuation
#     text = text.translate(str.maketrans('', '', string.punctuation))
    
#     return text.strip()

# # Step 4: Sentiment analysis using VADER
# def analyze_sentiment(df):
#     print("\n" + "="*50)
#     print("SENTIMENT ANALYSIS")
#     print("="*50)
    
#     # Initialize VADER analyzer
#     sid = SentimentIntensityAnalyzer()
    
#     def get_sentiment_scores(text):
#         if not text:
#             return {'compound': 0, 'pos': 0, 'neu': 0, 'neg': 0}
#         return sid.polarity_scores(text)
    
#     def classify_sentiment(compound_score):
#         if compound_score >= 0.05:
#             return 'Positive'
#         elif compound_score <= -0.05:
#             return 'Negative'
#         else:
#             return 'Neutral'
    
#     # Preprocess text
#     print("Preprocessing text...")
#     df['cleaned_text'] = df['Text'].apply(preprocess_text)
    
#     # Get sentiment scores
#     print("Analyzing sentiment...")
#     sentiment_scores = df['cleaned_text'].apply(get_sentiment_scores)
    
#     # Extract individual scores
#     df['compound'] = sentiment_scores.apply(lambda x: x['compound'])
#     df['positive'] = sentiment_scores.apply(lambda x: x['pos'])
#     df['neutral'] = sentiment_scores.apply(lambda x: x['neu'])
#     df['negative'] = sentiment_scores.apply(lambda x: x['neg'])
    
#     # Classify sentiment
#     df['vader_sentiment'] = df['compound'].apply(classify_sentiment)
    
#     # Compare with original sentiment if exists
#     if 'Sentiment' in df.columns:
#         print("\nOriginal vs VADER Sentiment Comparison:")
#         comparison = pd.crosstab(df['Sentiment'], df['vader_sentiment'], margins=True)
#         print(comparison)
    
#     return df

# # Step 5: Word frequency analysis
# def analyze_word_frequency(df, top_n=15):
#     print("\n" + "="*50)
#     print("WORD FREQUENCY ANALYSIS")
#     print("="*50)
    
#     stop_words = set(stopwords.words('english'))
#     # Add common social media words to stop words
#     stop_words.update(['like', 'get', 'go', 'know', 'see', 'would', 'could', 'one', 'two'])
    
#     all_words = []
#     positive_words = []
#     negative_words = []
    
#     for idx, text in enumerate(df['cleaned_text']):
#         if text:
#             words = word_tokenize(text)
#             words = [word for word in words if word not in stop_words and word.isalpha() and len(word) > 2]
#             all_words.extend(words)
            
#             # Separate words by sentiment
#             sentiment = df.iloc[idx]['vader_sentiment']
#             if sentiment == 'Positive':
#                 positive_words.extend(words)
#             elif sentiment == 'Negative':
#                 negative_words.extend(words)
    
#     # Get frequency counts
#     word_freq = Counter(all_words)
#     pos_word_freq = Counter(positive_words)
#     neg_word_freq = Counter(negative_words)
    
#     print(f"Total unique words: {len(word_freq)}")
#     print(f"Top {top_n} most frequent words:")
#     for word, freq in word_freq.most_common(top_n):
#         print(f"  {word}: {freq}")
    
#     return word_freq, pos_word_freq, neg_word_freq

# # Step 6: Advanced analysis
# def advanced_analysis(df):
#     print("\n" + "="*50)
#     print("ADVANCED ANALYSIS")
#     print("="*50)
    
#     # Sentiment by platform (if available)
#     if 'Platform' in df.columns:
#         print("Sentiment by Platform:")
#         platform_sentiment = pd.crosstab(df['Platform'], df['vader_sentiment'], normalize='index') * 100
#         print(platform_sentiment.round(2))
    
#     # Sentiment by country (if available)
#     if 'Country' in df.columns:
#         print("\nTop 5 Countries by Number of Posts:")
#         country_counts = df['Country'].value_counts().head()
#         print(country_counts)
    
#     # Sentiment over time (if timestamp available)
#     if 'Timestamp' in df.columns:
#         try:
#             df['Timestamp'] = pd.to_datetime(df['Timestamp'])
#             df['Date'] = df['Timestamp'].dt.date
#             daily_sentiment = df.groupby(['Date', 'vader_sentiment']).size().unstack(fill_value=0)
#             print(f"\nSentiment trends over time (showing last 5 days):")
#             print(daily_sentiment.tail())
#         except:
#             print("Could not process timestamp data")

# # Step 7: Visualization
# def create_visualizations(df, word_freq, pos_word_freq, neg_word_freq):
#     print("\n" + "="*50)
#     print("CREATING VISUALIZATIONS")
#     print("="*50)
    
#     # Create a figure with multiple subplots
#     fig = plt.figure(figsize=(20, 15))
    
#     # Plot 1: Sentiment Distribution (Pie Chart)
#     plt.subplot(2, 3, 1)
#     sentiment_counts = df['vader_sentiment'].value_counts()
#     colors = ['#2E8B57', '#DC143C', '#FFD700']  # Green, Red, Gold
#     plt.pie(sentiment_counts.values, labels=sentiment_counts.index, colors=colors, 
#             autopct='%1.1f%%', startangle=90)
#     plt.title('Sentiment Distribution\n(VADER Analysis)', fontsize=14, fontweight='bold')
    
#     # Plot 2: Top 10 Most Frequent Words (Bar Chart)
#     plt.subplot(2, 3, 2)
#     top_words = dict(word_freq.most_common(10))
#     plt.bar(range(len(top_words)), list(top_words.values()), color='skyblue')
#     plt.xticks(range(len(top_words)), list(top_words.keys()), rotation=45, ha='right')
#     plt.title('Top 10 Most Frequent Words', fontsize=14, fontweight='bold')
#     plt.ylabel('Frequency')
    
#     # Plot 3: Sentiment Scores Distribution (Histogram)
#     plt.subplot(2, 3, 3)
#     plt.hist(df['compound'], bins=30, alpha=0.7, color='purple', edgecolor='black')
#     plt.axvline(x=0.05, color='green', linestyle='--', label='Positive threshold')
#     plt.axvline(x=-0.05, color='red', linestyle='--', label='Negative threshold')
#     plt.xlabel('Compound Score')
#     plt.ylabel('Frequency')
#     plt.title('Distribution of Sentiment Scores', fontsize=14, fontweight='bold')
#     plt.legend()
    
#     # Plot 4: Positive vs Negative Words (Bar Chart)
#     plt.subplot(2, 3, 4)
#     pos_words = dict(pos_word_freq.most_common(5))
#     neg_words = dict(neg_word_freq.most_common(5))
    
#     x_pos = np.arange(len(pos_words))
#     x_neg = np.arange(len(neg_words))
    
#     plt.barh(x_pos, list(pos_words.values()), color='green', alpha=0.7, label='Positive')
#     plt.barh(x_neg - 0.4, list(neg_words.values()), color='red', alpha=0.7, label='Negative')
    
#     all_words = list(pos_words.keys()) + list(neg_words.keys())
#     plt.yticks(range(len(all_words)), all_words)
#     plt.xlabel('Frequency')
#     plt.title('Top Words in Positive vs Negative Posts', fontsize=14, fontweight='bold')
#     plt.legend()
    
#     # Plot 5: Sentiment by Platform (if available)
#     if 'Platform' in df.columns:
#         plt.subplot(2, 3, 5)
#         platform_sentiment = pd.crosstab(df['Platform'], df['vader_sentiment'])
#         platform_sentiment.plot(kind='bar', stacked=True, ax=plt.gca(), 
#                                color=['red', 'gold', 'green'])
#         plt.title('Sentiment Distribution by Platform', fontsize=14, fontweight='bold')
#         plt.xticks(rotation=45)
#         plt.legend(title='Sentiment')
    
#     # Plot 6: Text Length vs Sentiment
#     plt.subplot(2, 3, 6)
#     df['text_length'] = df['Text'].str.len()
#     sentiment_colors = {'Positive': 'green', 'Negative': 'red', 'Neutral': 'gray'}
    
#     for sentiment in df['vader_sentiment'].unique():
#         data = df[df['vader_sentiment'] == sentiment]['text_length']
#         plt.hist(data, alpha=0.6, label=sentiment, bins=20, 
#                 color=sentiment_colors.get(sentiment, 'blue'))
    
#     plt.xlabel('Text Length (characters)')
#     plt.ylabel('Frequency')
#     plt.title('Text Length Distribution by Sentiment', fontsize=14, fontweight='bold')
#     plt.legend()
    
#     plt.tight_layout()
#     plt.show()
    
#     # Additional visualization: Word Cloud (if wordcloud is available)
#     try:
#         from wordcloud import WordCloud
        
#         plt.figure(figsize=(15, 5))
        
#         # All words
#         plt.subplot(1, 3, 1)
#         all_text = ' '.join(df['cleaned_text'].dropna())
#         wordcloud = WordCloud(width=400, height=300, background_color='white').generate(all_text)
#         plt.imshow(wordcloud, interpolation='bilinear')
#         plt.axis('off')
#         plt.title('All Words', fontsize=14, fontweight='bold')
        
#         # Positive words
#         plt.subplot(1, 3, 2)
#         pos_text = ' '.join(df[df['vader_sentiment'] == 'Positive']['cleaned_text'].dropna())
#         if pos_text:
#             wordcloud_pos = WordCloud(width=400, height=300, background_color='white', 
#                                      colormap='Greens').generate(pos_text)
#             plt.imshow(wordcloud_pos, interpolation='bilinear')
#         plt.axis('off')
#         plt.title('Positive Sentiment Words', fontsize=14, fontweight='bold')
        
#         # Negative words
#         plt.subplot(1, 3, 3)
#         neg_text = ' '.join(df[df['vader_sentiment'] == 'Negative']['cleaned_text'].dropna())
#         if neg_text:
#             wordcloud_neg = WordCloud(width=400, height=300, background_color='white', 
#                                      colormap='Reds').generate(neg_text)
#             plt.imshow(wordcloud_neg, interpolation='bilinear')
#         plt.axis('off')
#         plt.title('Negative Sentiment Words', fontsize=14, fontweight='bold')
        
#         plt.tight_layout()
#         plt.show()
        
#     except ImportError:
#         print("WordCloud library not available. Install with: pip install wordcloud")

# # Step 8: Generate report
# def generate_report(df, word_freq):
#     print("\n" + "="*60)
#     print("SOCIAL MEDIA SENTIMENT ANALYSIS REPORT")
#     print("="*60)
    
#     total_posts = len(df)
#     sentiment_counts = df['vader_sentiment'].value_counts()
    
#     print(f"📊 DATASET OVERVIEW:")
#     print(f"   • Total posts analyzed: {total_posts:,}")
#     print(f"   • Date range: {df['Timestamp'].min()} to {df['Timestamp'].max()}" if 'Timestamp' in df.columns else "")
#     print(f"   • Unique words found: {len(word_freq):,}")
    
#     print(f"\n😊 SENTIMENT BREAKDOWN:")
#     for sentiment, count in sentiment_counts.items():
#         percentage = (count / total_posts) * 100
#         emoji = "😊" if sentiment == "Positive" else "😢" if sentiment == "Negative" else "😐"
#         print(f"   {emoji} {sentiment}: {count:,} posts ({percentage:.1f}%)")
    
#     print(f"\n📈 KEY INSIGHTS:")
#     dominant_sentiment = sentiment_counts.index[0]
#     dominant_percentage = (sentiment_counts.iloc[0] / total_posts) * 100
#     print(f"   • Dominant sentiment: {dominant_sentiment} ({dominant_percentage:.1f}%)")
    
#     if 'Platform' in df.columns:
#         top_platform = df['Platform'].value_counts().index[0]
#         print(f"   • Most active platform: {top_platform}")
    
#     avg_compound = df['compound'].mean()
#     sentiment_trend = "Positive" if avg_compound > 0.05 else "Negative" if avg_compound < -0.05 else "Neutral"
#     print(f"   • Overall sentiment trend: {sentiment_trend} (avg score: {avg_compound:.3f})")
    
#     print(f"\n🔤 TOP 5 WORDS:")
#     for i, (word, freq) in enumerate(word_freq.most_common(5), 1):
#         print(f"   {i}. '{word}' appears {freq:,} times")
    
#     print(f"\n" + "="*60)

# # Main execution function
# def main():
#     print("🚀 Starting Social Media Sentiment Analysis...")
#     print("="*60)
    
#     # Load dataset
#     df = load_dataset()
#     if df is None:
#         return
    
#     # Explore data
#     explore_data(df)
    
#     # Analyze sentiment
#     df = analyze_sentiment(df)
    
#     # Analyze word frequency
#     word_freq, pos_word_freq, neg_word_freq = analyze_word_frequency(df)
    
#     # Advanced analysis
#     advanced_analysis(df)
    
#     # Create visualizations
#     create_visualizations(df, word_freq, pos_word_freq, neg_word_freq)
    
#     # Generate report
#     generate_report(df, word_freq)
    
#     print("\n✅ Analysis completed successfully!")
#     print("📊 Check the generated plots and summary report above.")
    
#     # Save results
#     try:
#         output_file = 'sentiment_analysis_results.csv'
#         df.to_csv(output_file, index=False)
#         print(f"💾 Results saved to: {output_file}")
#     except Exception as e:
#         print(f"⚠️  Could not save results: {e}")

# # Run the analysis
# if __name__ == "__main__":
#     main()




















































































































# import pandas as pd
# import nltk
# from nltk.sentiment.vader import SentimentIntensityAnalyzer
# from nltk.tokenize import word_tokenize
# from nltk.corpus import stopwords
# import string
# import matplotlib.pyplot as plt
# from collections import Counter

# # Download required NLTK data
# nltk.download('vader_lexicon')
# nltk.download('punkt')
# nltk.download('stopwords')

# # Step 1: Load the dataset
# try:
#     df = pd.read_csv('sentimentdataset.csv')
# except FileNotFoundError:
#     print("Error: Dataset file 'sentimentdataset.csv' not found. Please ensure the file is in the same directory as this script.")
#     exit()

# # Ensure the 'Text' column exists
# if 'Text' not in df.columns:
#     print("Error: 'Text' column not found in the dataset. Available columns:", df.columns)
#     exit()

# # Step 2: Preprocess text
# def preprocess_text(text):
#     if not isinstance(text, str):
#         return ""
#     # Convert to lowercase and strip whitespace
#     text = text.lower().strip()
#     # Remove punctuation
#     text = text.translate(str.maketrans('', '', string.punctuation))
#     return text

# df['cleaned_text'] = df['Text'].apply(preprocess_text)

# # Step 3: Sentiment analysis using VADER
# sid = SentimentIntensityAnalyzer()

# def get_sentiment(text):
#     if not text:
#         return 'Neutral'
#     scores = sid.polarity_scores(text)
#     compound = scores['compound']
#     if compound >= 0.05:
#         return 'Positive'
#     elif compound <= -0.05:
#         return 'Negative'
#     else:
#         return 'Neutral'

# df['vader_sentiment'] = df['cleaned_text'].apply(get_sentiment)

# # Step 4: Word frequency analysis
# stop_words = set(stopwords.words('english'))
# all_words = []
# for text in df['cleaned_text']:
#     words = word_tokenize(text)
#     words = [word for word in words if word not in stop_words and word.isalpha()]
#     all_words.extend(words)

# word_freq = Counter(all_words)
# # Sort by frequency (most frequent first)
# word_freq = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)

# # Step 5: Visualization
# # Plot 1: Pie chart for sentiment distribution (using VADER sentiment)
# sentiment_counts = df['vader_sentiment'].value_counts()
# labels = sentiment_counts.index
# sizes = sentiment_counts.values
# colors = ['#66b3ff', '#ff6666', '#ffcc99']  # Blue, Red, Orange for Positive, Negative, Neutral

# plt.figure(figsize=(8, 6))
# plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
# plt.title('Distribution of Sentiments in Social Media Comments (VADER Analysis)')
# plt.axis('equal')
# plt.show()

# # Plot 2: Bar chart for word frequency
# words = [word for word, freq in word_freq[:10]]  # Top 10 words
# freqs = [freq for word, freq in word_freq[:10]]

# plt.figure(figsize=(10, 6))
# plt.bar(words, freqs, color='#66b3ff')
# plt.xlabel('Words')
# plt.ylabel('Frequency')
# plt.title('Top 10 Most Frequent Words in Social Media Comments')
# plt.xticks(rotation=45)
# plt.show()





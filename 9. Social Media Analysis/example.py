
import pandas as pd
import nltk
from nltk.sentiment.vader import SentimentIntensityAnalyzer
from nltk.tokenize import word_tokenize
from nltk.corpus import stopwords
import string
import matplotlib.pyplot as plt
from collections import Counter

# Download required NLTK data
nltk.download('vader_lexicon')
nltk.download('punkt')
nltk.download('stopwords')

# Sample dataset (replace with actual dataset from Kaggle)
data = {
    'TEXT': [
        "I love this product, it's amazing!",
        "This is the worst experience ever.",
        "It's okay, nothing special.",
        "Absolutely fantastic service!",
        "Terrible quality, very disappointed.",
        "Neutral opinion, could be better.",
        "Great job, keep it up!",
        "Not happy with this at all."
    ]
}
df = pd.DataFrame(data)

# Step 1: Preprocess text
def preprocess_text(text):
    # Convert to lowercase
    text = text.lower()
    # Remove punctuation
    text = text.translate(str.maketrans('', '', string.punctuation))
    return text

df['cleaned_text'] = df['TEXT'].apply(preprocess_text)

# Step 2: Sentiment analysis using VADER
sid = SentimentIntensityAnalyzer()

def get_sentiment(text):
    scores = sid.polarity_scores(text)
    compound = scores['compound']
    if compound >= 0.05:
        return 'Positive'
    elif compound <= -0.05:
        return 'Negative'
    else:
        return 'Neutral'

df['sentiment'] = df['cleaned_text'].apply(get_sentiment)

# Step 3: Word frequency analysis
stop_words = set(stopwords.words('english'))
all_words = []
for text in df['cleaned_text']:
    words = word_tokenize(text)
    words = [word for word in words if word not in stop_words and word.isalpha()]
    all_words.extend(words)

word_freq = Counter(all_words)
# Sort by frequency (most frequent first)
word_freq = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)

# Step 4: Visualization
# Plot 1: Pie chart for sentiment distribution
sentiment_counts = df['sentiment'].value_counts()
labels = sentiment_counts.index
sizes = sentiment_counts.values
colors = ['#66b3ff', '#ff6666', '#ffcc99']  # Blue, Red, Orange for Positive, Negative, Neutral

plt.figure(figsize=(8, 6))
plt.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
plt.title('Distribution of Sentiments in Social Media Comments')
plt.axis('equal')
plt.show()

# Plot 2: Bar chart for word frequency
words = [word for word, freq in word_freq[:10]]  # Top 10 words
freqs = [freq for word, freq in word_freq[:10]]

plt.figure(figsize=(10, 6))
plt.bar(words, freqs, color='#66b3ff')
plt.xlabel('Words')
plt.ylabel('Frequency')
plt.title('Top 10 Most Frequent Words in Comments')
plt.xticks(rotation=45)
plt.show()
























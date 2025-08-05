from sentiment_analysis import sentiment_analysis

# Example Persian text
example_text = """
امروز هوا عالی است. من خیلی خوشحالم که اینجا هستم. 
دیروز اتفاق بدی افتاد و ناراحت شدم. 
ولی حالا همه چیز بهتر شده است.
"""

# Analyze the text
results = sentiment_analysis(example_text)

# Print the results
print("Example Text:")
print(example_text)
print("\nAnalysis Results:")
print("-" * 40)
print(f"Positive sentences: {results['positive_sentences']}")
print(f"Negative sentences: {results['negative_sentences']}")
print(f"Neutral sentences: {results['neutral_sentences']}")
print(f"Total sentences analyzed: {results['total_sentences']}")
print(f"Overall sentiment: {results['overall_sentiment']}")






























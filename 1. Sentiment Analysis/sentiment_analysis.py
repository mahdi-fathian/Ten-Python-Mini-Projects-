def sentiment_analysis(paragraph):
    """
    Analyze the sentiment of a Persian text paragraph.
    
    Args:
        paragraph (str): Input text in Persian
        
    Returns:
        dict: Dictionary containing analysis results
    """
    # Positive and negative word lists
    positive_words = ["عالی", "زیبا", "خوشحال", "شاد", "بهتر"]
    negative_words = ["بد", "غمگین", "زشت", "ناراحت", "عصبی"]
    
    # Split text into sentences
    sentences = [s.strip() for s in paragraph.split('.') if s.strip()]
    
    positive_count = 0
    negative_count = 0
    
    # Analyze each sentence
    for sentence in sentences:
        pos_score = sum(1 for word in positive_words if word in sentence)
        neg_score = sum(1 for word in negative_words if word in sentence)
        
        if pos_score > neg_score:
            positive_count += 1
        elif neg_score > pos_score:
            negative_count += 1
    
    # Determine overall sentiment
    if positive_count > negative_count:
        overall_sentiment = "Positive"
    elif negative_count > positive_count:
        overall_sentiment = "Negative"
    else:
        overall_sentiment = "Neutral"
    
    # Return results as dictionary
    return {
        "positive_sentences": positive_count,
        "negative_sentences": negative_count,
        "neutral_sentences": len(sentences) - positive_count - negative_count,
        "total_sentences": len(sentences),
        "overall_sentiment": overall_sentiment
    }

def main():
    """Main function to run the sentiment analysis interactively."""
    print("Sentiment Analysis Tool (Persian Text)")
    print("=" * 40)
    print("Enter a paragraph in Persian (press Enter twice to finish):")
    
    # Read multiple lines of input
    lines = []
    while True:
        line = input()
        if line.strip() == "":
            break
        lines.append(line)
    
    paragraph = " ".join(lines)
    
    if not paragraph.strip():
        print("No input provided. Exiting...")
        return
    
    # Perform analysis
    results = sentiment_analysis(paragraph)
    
    # Display results
    print("\nAnalysis Results:")
    print("-" * 40)
    print(f"Positive sentences: {results['positive_sentences']}")
    print(f"Negative sentences: {results['negative_sentences']}")
    print(f"Neutral sentences: {results['neutral_sentences']}")
    print(f"Total sentences analyzed: {results['total_sentences']}")
    print(f"\nOverall sentiment: {results['overall_sentiment']}")

if __name__ == "__main__":
    main()

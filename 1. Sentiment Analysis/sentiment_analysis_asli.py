def analyze_sentiment():
    
    positive_words = ["عالی", "خوب", "خوشحال", "شاد", "بهتر"]
    negative_words = ["بد", "غمگین", "زشت", "ناراحت", "غمسی"]
    
    
    paragraph = input("Enter a paragraph: ")
    
    
    sentences = [s.strip() for s in paragraph.split('.') if s.strip()]
    
    positive_count = 0
    negative_count = 0
    
   
    for sentence in sentences:
        has_positive = any(word in sentence for word in positive_words)
        has_negative = any(word in sentence for word in negative_words)
        
        if has_positive and not has_negative:
            positive_count += 1
        elif has_negative and not has_positive:
            negative_count += 1
    
   
    if positive_count > negative_count:
        overall_sentiment = "Positive"
    elif negative_count > positive_count:
        overall_sentiment = "Negative"
    else:
        overall_sentiment = "Neutral"
    
    # نمایش نتایج
    print(f"Positive sentences: {positive_count}")
    print(f"Negative sentences: {negative_count}")
    print(f"Overall sentiment: {overall_sentiment}")

# اجرای تابع
analyze_sentiment()








import sqlite3

# Database setup
def init_db():
    conn = sqlite3.connect('search_engine.db')
    cursor = conn.cursor()
    
    # Create news articles table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            source TEXT NOT NULL,
            published_at TEXT NOT NULL
        )
    ''')
    
    # Insert sample data
    sample_articles = [
        ('The Impact of Artificial Intelligence on Society', 'This article explores how AI is shaping our daily lives and future.', 'Tech Today', '2023-09-12'),
        ('Advances in Artificial Intelligence Technology', 'An overview of the latest breakthroughs in AI technologies.', 'Innovation Weekly', '2023-09-08'),
        ('Ethical Considerations in AI Development', 'Discussing the ethical implications of developing AI systems.', 'AI Ethics Journal', '2023-09-01')
    ]
    
    cursor.executemany('INSERT OR IGNORE INTO articles (title, description, source, published_at) VALUES (?, ?, ?, ?)', sample_articles)
    conn.commit()
    conn.close()

# Search articles
def search_articles(keyword):
    conn = sqlite3.connect('search_engine.db')
    cursor = conn.cursor()
    
    # Search for articles containing the keyword in title or description
    query = f'%{keyword}%'
    cursor.execute('''
        SELECT title, description, source, published_at
        FROM articles
        WHERE title LIKE ? OR description LIKE ?
        ORDER BY published_at DESC
    ''', (query, query))
    
    results = cursor.fetchall()
    conn.close()
    
    if not results:
        print("No articles found.")
        return
    
    print(f"Number of articles found: {len(results)}")
    for article in results:
        print(f"Title: {article[0]}")
        print(f"Description: {article[1]}")
        print(f"Source: {article[2]}")
        print(f"Published at: {article[3]}")
        print()

# Main menu
def main():
    init_db()
    
    while True:
        print("\n1. Search Articles")
        print("2. Exit")
        choice = input("Enter your choice: ")
        
        if choice == '1':
            keyword = input("Enter keyword for news search: ")
            search_articles(keyword)
        
        elif choice == '2':
            print("Exiting...")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
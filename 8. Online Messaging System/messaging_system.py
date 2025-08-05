import sqlite3
import bcrypt
import getpass
from datetime import datetime

# Database setup
def init_db():
    conn = sqlite3.connect('messaging.db')
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            profile_picture TEXT,
            bio TEXT
        )
    ''')
    
    # Create messages table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER,
            receiver_id INTEGER,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('read', 'unread')),
            FOREIGN KEY (sender_id) REFERENCES users(id),
            FOREIGN KEY (receiver_id) REFERENCES users(id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Hash password
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

# Verify password
def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

# Register a new user
def register_user(username, password, profile_picture='', bio=''):
    conn = sqlite3.connect('messaging.db')
    cursor = conn.cursor()
    
    try:
        password_hash = hash_password(password)
        cursor.execute('INSERT INTO users (username, password_hash, profile_picture, bio) VALUES (?, ?, ?, ?)',
                      (username, password_hash, profile_picture, bio))
        conn.commit()
        print(f"Profile created for user: '{username}'")
    except sqlite3.IntegrityError:
        print("Username already exists.")
    finally:
        conn.close()

# Login user
def login_user(username, password):
    conn = sqlite3.connect('messaging.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT id, password_hash FROM users WHERE username = ?', (username,))
    result = cursor.fetchone()
    
    conn.close()
    
    if result and verify_password(password, result[1]):
        print(f"Login successful for user: '{username}'")
        return {'id': result[0], 'username': username}
    else:
        print("Invalid username or password.")
        return None

# Send message
def send_message(sender_id, receiver_username, content):
    conn = sqlite3.connect('messaging.db')
    cursor = conn.cursor()
    
    # Check if receiver exists
    cursor.execute('SELECT id FROM users WHERE username = ?', (receiver_username,))
    receiver = cursor.fetchone()
    
    if not receiver:
        print("Receiver not found.")
        conn.close()
        return
    
    timestamp = datetime.now().strftime('%Y-%m-%d %I:%M %p')
    cursor.execute('INSERT INTO messages (sender_id, receiver_id, content, timestamp, status) VALUES (?, ?, ?, ?, ?)',
                  (sender_id, receiver[0], content, timestamp, 'unread'))
    conn.commit()
    print(f"Message sent to user '{receiver_username}': '{content}'")
    
    conn.close()

# View message history
def view_message_history(user_id, username):
    conn = sqlite3.connect('messaging.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT u.username, m.content, m.timestamp
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.receiver_id = ? OR m.sender_id = ?
        ORDER BY m.timestamp
    ''', (user_id, user_id))
    
    messages = cursor.fetchall()
    
    if not messages:
        print("No messages found.")
    else:
        print(f"Message history for user '{username}':")
        for i, (sender, content, timestamp) in enumerate(messages, 1):
            print(f"{i}. [{timestamp}] {sender}: '{content}'")
    
    # Mark messages as read
    cursor.execute('UPDATE messages SET status = ? WHERE receiver_id = ? AND status = ?',
                  ('read', user_id, 'unread'))
    conn.commit()
    conn.close()

# Main menu
def main():
    init_db()
    
    # Create a default user for testing
    register_user('Ali', 'password123', 'ali.jpg', 'Hello, I am Ali!')
    register_user('Sara', 'password456', 'sara.jpg', 'Hi, I am Sara!')
    
    while True:
        print("\n1. Register")
        print("2. Login")
        print("3. Send Message")
        print("4. View Message History")
        print("5. Exit")
        choice = input("Enter your choice: ")
        
        if choice == '1':
            username = input("Enter username: ")
            password = getpass.getpass("Enter password: ")
            profile_picture = input("Enter profile picture URL (optional): ")
            bio = input("Enter bio (optional): ")
            register_user(username, password, profile_picture, bio)
        
        elif choice == '2':
            username = input("Enter username: ")
            password = getpass.getpass("Enter password: ")
            user = login_user(username, password)
        
        elif choice == '3':
            if 'user' not in locals() or user is None:
                print("Please login first.")
                continue
            receiver = input("Enter receiver username: ")
            content = input("Enter message content: ")
            send_message(user['id'], receiver, content)
        
        elif choice == '4':
            if 'user' not in locals() or user is None:
                print("Please login first.")
                continue
            view_message_history(user['id'], user['username'])
        
        elif choice == '5':
            print("Exiting...")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
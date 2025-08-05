import sqlite3
import bcrypt
import getpass

# Database setup
def init_db():
    conn = sqlite3.connect('competitions.db')
    cursor = conn.cursor()
    
    # Create tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'participant'))
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS competitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS competition_participants (
            competition_id INTEGER,
            user_id INTEGER,
            FOREIGN KEY (competition_id) REFERENCES competitions(id),
            FOREIGN KEY (user_id) REFERENCES users(id),
            PRIMARY KEY (competition_id, user_id)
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
def register_user(username, password, role='participant'):
    conn = sqlite3.connect('competitions.db')
    cursor = conn.cursor()
    
    try:
        password_hash = hash_password(password)
        cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                      (username, password_hash, role))
        conn.commit()
        print(f"User '{username}' registered successfully.")
    except sqlite3.IntegrityError:
        print("Username already exists.")
    finally:
        conn.close()

# Login user
def login_user(username, password):
    conn = sqlite3.connect('competitions.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT password_hash, role FROM users WHERE username = ?', (username,))
    result = cursor.fetchone()
    
    conn.close()
    
    if result and verify_password(password, result[0]):
        print(f"Login successful for user: '{username}'")
        return {'username': username, 'role': result[1]}
    else:
        print("Invalid username or password.")
        return None

# Add a new competition (admin only)
def add_competition(name, user):
    if user['role'] != 'admin':
        print("Access denied: Only admins can add competitions.")
        return
    
    conn = sqlite3.connect('competitions.db')
    cursor = conn.cursor()
    
    cursor.execute('INSERT INTO competitions (name) VALUES (?)', (name,))
    conn.commit()
    print(f"Competition added: '{name}'")
    
    conn.close()

# Register a participant for a competition (admin only)
def register_participant(competition_name, participant_username, user):
    if user['role'] != 'admin':
        print("Access denied: Only admins can register participants.")
        return
    
    conn = sqlite3.connect('competitions.db')
    cursor = conn.cursor()
    
    # Check if competition exists
    cursor.execute('SELECT id FROM competitions WHERE name = ?', (competition_name,))
    comp_id = cursor.fetchone()
    
    # Check if participant exists
    cursor.execute('SELECT id FROM users WHERE username = ?', (participant_username,))
    user_id = cursor.fetchone()
    
    if not comp_id:
        print("Competition not found.")
    elif not user_id:
        print("Participant not found.")
    else:
        try:
            cursor.execute('INSERT INTO competition_participants (competition_id, user_id) VALUES (?, ?)',
                          (comp_id[0], user_id[0]))
            conn.commit()
            print(f"Participant '{participant_username}' registered for competition '{competition_name}'")
        except sqlite3.IntegrityError:
            print("Participant is already registered for this competition.")
    
    conn.close()

# View all competitions and their participants
def view_competitions():
    conn = sqlite3.connect('competitions.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT name FROM competitions')
    competitions = cursor.fetchall()
    
    if not competitions:
        print("No competitions available.")
        return
    
    print("Competitions available:")
    for comp in competitions:
        print(f"Competition: {comp[0]}")
        cursor.execute('''
            SELECT u.username 
            FROM competition_participants cp 
            JOIN users u ON cp.user_id = u.id 
            JOIN competitions c ON cp.competition_id = c.id 
            WHERE c.name = ?
        ''', (comp[0],))
        participants = cursor.fetchall()
        
        print("Participants:")
        if participants:
            for p in participants:
                print(f" - {p[0]}")
        else:
            print(" - None")
    
    conn.close()

# Main menu
def main():
    init_db()
    
    # Create a default admin user for testing
    register_user('admin', 'admin123', 'admin')
    
    while True:
        print("\n1. Login")
        print("2. Add a new competition (Admin only)")
        print("3. Register a participant for a competition (Admin only)")
        print("4. View all competitions with their participants")
        print("5. Exit")
        choice = input("Enter your choice: ")
        
        if choice == '1':
            username = input("Enter username: ")
            password = getpass.getpass("Enter password: ")
            user = login_user(username, password)
        
        elif choice == '2':
            if 'user' not in locals() or user is None:
                print("Please login first.")
                continue
            comp_name = input("Enter competition name: ")
            add_competition(comp_name, user)
        
        elif choice == '3':
            if 'user' not in locals() or user is None:
                print("Please login first.")
                continue
            comp_name = input("Enter competition name: ")
            participant = input("Enter participant username: ")
            register_participant(comp_name, participant, user)
        
        elif choice == '4':
            view_competitions()
        
        elif choice == '5':
            print("Exiting...")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()
import string
import json
import random
from datetime import datetime

class AdvancedCaesarCipher:
    def __init__(self):
        # English alphabet
        self.english_alphabet = string.ascii_lowercase
        # Persian alphabet
        self.persian_alphabet = 'ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی'
        
        # Encryption/decryption history
        self.encryption_history = []
    
    def detect_language(self, text):
      
        persian_chars = sum(1 for char in text if char in self.persian_alphabet)
        english_chars = sum(1 for char in text if char.lower() in self.english_alphabet)
        
        if persian_chars > english_chars:
            return 'persian'
        elif english_chars > 0:
            return 'english'
        else:
            return 'mixed'
    
    def encrypt_english(self, text, shift):
       
        result = ""
        for char in text:
            if char.lower() in self.english_alphabet:
                # Preserve case
                is_upper = char.isupper()
                char = char.lower()
                
                # Calculate new position
                old_index = self.english_alphabet.index(char)
                new_index = (old_index + shift) % len(self.english_alphabet)
                new_char = self.english_alphabet[new_index]
                
                # Restore original case
                result += new_char.upper() if is_upper else new_char
            else:
                # Keep numbers, punctuation, and spaces as is
                result += char
        return result
    
    def encrypt_persian(self, text, shift):
        
        result = ""
        for char in text:
            if char in self.persian_alphabet:
                old_index = self.persian_alphabet.index(char)
                new_index = (old_index + shift) % len(self.persian_alphabet)
                result += self.persian_alphabet[new_index]
            else:
                result += char
        return result
    
    def encrypt(self, text, shift, save_history=True):
        
        if shift == 0:
            return text
        
        language = self.detect_language(text)
        
        if language == 'english':
            encrypted = self.encrypt_english(text, shift)
        elif language == 'persian':
            encrypted = self.encrypt_persian(text, shift)
        else:
            # Mixed text - process each character individually
            encrypted = ""
            for char in text:
                if char.lower() in self.english_alphabet:
                    encrypted += self.encrypt_english(char, shift)
                elif char in self.persian_alphabet:
                    encrypted += self.encrypt_persian(char, shift)
                else:
                    encrypted += char
        
        # Save to history
        if save_history:
            self.encryption_history.append({
                "timestamp": datetime.now().isoformat(),
                "original": text,
                "encrypted": encrypted,
                "shift": shift,
                "language": language,
                "operation": "encrypt"
            })
        
        return encrypted
    
    def decrypt(self, text, shift, save_history=True):
        
        # Decryption is just encryption with a negative shift
        decrypted = self.encrypt(text, -shift, save_history=False)
        
        if save_history:
            self.encryption_history.append({
                "timestamp": datetime.now().isoformat(),
                "encrypted": text,
                "decrypted": decrypted,
                "shift": shift,
                "operation": "decrypt"
            })
        
        return decrypted
    
    def brute_force_decrypt(self, encrypted_text, language='english'):
        """
        Try all possible shifts to decrypt the text (for cryptanalysis).
        
        Args:
            encrypted_text (str): Text to decrypt
            language (str): 'english' or 'persian'
            
        Returns:
            list: List of dictionaries with shift and decrypted text
        """
        alphabet_size = len(self.english_alphabet) if language == 'english' else len(self.persian_alphabet)
        results = []
        
        print(f"Attempting brute force decryption (checking {alphabet_size} possibilities)...")
        print("-" * 60)
        
        for shift in range(1, alphabet_size):
            decrypted = self.decrypt(encrypted_text, shift, save_history=False)
            results.append({
                "shift": shift,
                "decrypted": decrypted
            })
            print(f"Shift {shift:2d}: {decrypted}")
        
        return results
    
    def generate_random_key(self, language='english'):
       
        alphabet_size = len(self.english_alphabet) if language == 'english' else len(self.persian_alphabet)
        return random.randint(1, alphabet_size - 1)
    
    def save_history(self, filename='cipher_history.json'):
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.encryption_history, f, ensure_ascii=False, indent=2)
        print(f"History saved to {filename}")
    
    def load_history(self, filename='cipher_history.json'):
       
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                self.encryption_history = json.load(f)
            print(f"History loaded from {filename}")
        except FileNotFoundError:
            print(f"History file {filename} not found")
    
    def show_history(self, limit=10):
        
        if not self.encryption_history:
            print("No history available")
            return
        
        print("=== Encryption/Decryption History ===")
        for i, entry in enumerate(self.encryption_history[-limit:], 1):
            print(f"{i}. {entry['timestamp'][:19]}")
            print(f"   Operation: {entry['operation']}")
            if entry['operation'] == 'encrypt':
                print(f"   Original: {entry['original']}")
                print(f"   Encrypted: {entry['encrypted']}")
            else:
                print(f"   Encrypted: {entry['encrypted']}")
                print(f"   Decrypted: {entry['decrypted']}")
            print("   " + "-" * 40)

def interactive_cipher():
   
    cipher = AdvancedCaesarCipher()
    
    print("=== Advanced Caesar Cipher ===")
    print("Supports English and Persian text")
    print("Type 'help' for commands\n")
    
    while True:
        command = input("Command (encrypt/decrypt/bruteforce/history/save/load/help/exit): ").strip().lower()
        
        if command in ['e', 'encrypt']:
            text = input("Enter text to encrypt: ")
            try:
                shift = int(input("Enter shift value (or 'r' for random): ") or '3')
            except ValueError:
                shift = cipher.generate_random_key()
                print(f"Using random shift: {shift}")
            
            encrypted = cipher.encrypt(text, shift)
            print(f"Encrypted: {encrypted}")
            
        elif command in ['d', 'decrypt']:
            text = input("Enter text to decrypt: ")
            shift = int(input("Enter shift value: ") or '3')
            
            decrypted = cipher.decrypt(text, shift)
            print(f"Decrypted: {decrypted}")
            
        elif command in ['b', 'bruteforce']:
            text = input("Enter text to brute force decrypt: ")
            language = input("Language (en/fa) [en]: ").strip().lower() or 'en'
            language = 'english' if language.startswith('e') else 'persian'
            
            cipher.brute_force_decrypt(text, language)
            
        elif command in ['h', 'history']:
            cipher.show_history()
            
        elif command == 'save':
            filename = input("Enter filename [cipher_history.json]: ").strip() or 'cipher_history.json'
            cipher.save_history(filename)
            
        elif command == 'load':
            filename = input("Enter filename [cipher_history.json]: ").strip() or 'cipher_history.json'
            cipher.load_history(filename)
            
        elif command == 'help':
            print("\nAvailable commands:")
            print("  encrypt (e)    - Encrypt text")
            print("  decrypt (d)    - Decrypt text")
            print("  bruteforce (b) - Try all possible shifts")
            print("  history (h)    - Show operation history")
            print("  save           - Save history to file")
            print("  load           - Load history from file")
            print("  help           - Show this help")
            print("  exit (q)       - Exit the program\n")
            
        elif command in ['q', 'exit']:
            print("Goodbye!")
            break
            
        else:
            print("Unknown command. Type 'help' for available commands.")
        
        print()  

if __name__ == "__main__":
    interactive_cipher()

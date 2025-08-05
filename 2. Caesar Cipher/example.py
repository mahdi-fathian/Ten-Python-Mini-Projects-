from caesar_cipher import AdvancedCaesarCipher

def main():
   
    cipher = AdvancedCaesarCipher()
    
   
    print("=== English Example ===")
    text = "Hello, World!"
    shift = 3
    encrypted = cipher.encrypt(text, shift)
    decrypted = cipher.decrypt(encrypted, shift)
    
    print(f"Original: {text}")
    print(f"Encrypted (shift={shift}): {encrypted}")
    print(f"Decrypted: {decrypted}")
    
   
    print("\n=== Persian Example ===")
    persian_text = "سلام دنیا!"
    shift = 5
    encrypted_persian = cipher.encrypt(persian_text, shift)
    decrypted_persian = cipher.decrypt(encrypted_persian, shift)
    
    print(f"Original: {persian_text}")
    print(f"Encrypted (shift={shift}): {encrypted_persian}")
    print(f"Decrypted: {decrypted_persian}")
    
 
    print("\n=== Brute Force Example ===")
    secret_message = "Khoor, Zruog!"
    print(f"Trying to decrypt: {secret_message}")
    print("Possible decryptions:")
    cipher.brute_force_decrypt(secret_message)
    
    # Show history of operations
    print("\n=== Operation History ===")
    cipher.show_history()
    
    # Save history to file
    cipher.save_history("example_history.json")
    print("\nHistory saved to 'example_history.json'")

if __name__ == "__main__":
    main()

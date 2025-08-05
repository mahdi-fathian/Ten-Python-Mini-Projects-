def caesar_cipher():
    while True:
        print("\n1. Encrypt a message")
        print("2. Decrypt a message")
        print("3. Exit")
        choice = input("Enter your choice (1/2/3): ")
        
        if choice == '1':
            message = input("Enter the secret message: ")
            shift = int(input("Enter the shift key: "))
            encrypted = encrypt(message, shift)
            print(f"Encrypted message: {encrypted}")
            
        elif choice == '2':
            message = input("Enter the encrypted message: ")
            shift = int(input("Enter the shift key: "))
            decrypted = decrypt(message, shift)
            print(f"Decrypted message: {decrypted}")
            
        elif choice == '3':
            print("Exiting the program...")
            break
            
        else:
            print("Invalid choice. Please try again.")

def encrypt(text, shift):
    result = ""
    for char in text:
        if char.isalpha():
            
            base = ord('A') if char.isupper() else ord('a')
           
            shifted = (ord(char) - base + shift) % 26
            result += chr(base + shifted)
        else:
           
            result += char
    return result

def decrypt(text, shift):
  
    return encrypt(text, -shift)


if __name__ == "__main__":
    caesar_cipher()
















    
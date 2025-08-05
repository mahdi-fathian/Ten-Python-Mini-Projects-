# Caesar Cipher Project

An advanced implementation of the Caesar Cipher algorithm that supports both English and Persian text, with additional features like brute force decryption and operation history.

## Features
- Supports both English and Persian text
- Automatic language detection
- Case-sensitive encryption/decryption
- Brute force decryption for cryptanalysis
- Operation history with timestamp
- Save/Load history to/from JSON file
- Interactive command-line interface

## Requirements
- Python 3.x
- No external dependencies required

## Usage
### Basic Usage
```python
from caesar_cipher import AdvancedCaesarCipher

cipher = AdvancedCaesarCipher()

# Encrypt a message
encrypted = cipher.encrypt("Hello, World!", 3)
print(f"Encrypted: {encrypted}")

# Decrypt a message
decrypted = cipher.decrypt(encrypted, 3)
print(f"Decrypted: {decrypted}")
```

### Interactive Mode
Run the script directly to use the interactive mode:
```
python caesar_cipher.py
```

### Brute Force Decryption
```python
# Try all possible shifts to decrypt a message
cipher.brute_force_decrypt("Khoor, Zruog!")
```

## How It Works
The Caesar Cipher is one of the simplest and most widely known encryption techniques. Each letter in the plaintext is shifted a certain number of places down or up the alphabet.

### For English:
- Shifts letters while preserving case
- Non-alphabetic characters remain unchanged
- Wraps around from 'z' to 'a' or 'Z' to 'A'

### For Persian:
- Supports Persian alphabet
- Preserves non-Persian characters
- Wraps around from 'ی' to 'ا'

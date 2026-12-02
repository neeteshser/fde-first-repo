import math
import random
from datetime import date
from pathlib import Path

print("Square root of 16:", math.sqrt(16))
print("Random number between 1 and 10:", random.randint(1, 10)) 
print("Today's date:", date.today())
current_directory = Path.cwd()
print("Current directory:", current_directory)  

p = Path('example.txt')
p.write_text('Hello, this is a test file.', encoding='utf-8')  # Create and write to the file
print("File created and written to:", p.read_text(encoding='utf-8'))  # Read the content of the file
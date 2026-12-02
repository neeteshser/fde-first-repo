# import a whole module
import math
print(math.sqrt(16))  # Output: 4.0

# import specific functions from a module
from math import sqrt, pow  
print(sqrt(25))  # Output: 5.0
print(pow(2, 3))  # Output: 8.0

# import a module with an alias
import statistics as st
data = [1, 2, 3, 4, 5]
print(st.mean(data))  # Output: 3.0
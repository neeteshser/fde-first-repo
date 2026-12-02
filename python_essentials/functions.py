def avarage_hadle_time(total_time, total_calls):
    if total_calls == 0:
        return 0
    return round(total_time / total_calls / 60, 1)  # Convert seconds to minutes and round to 1 decimal place

print(avarage_hadle_time(3600, 60))  # Output: 1.0
print(avarage_hadle_time(0, 0))  # Output: 0

def greet_agent(name, greeting="Hello"):
    return f"{greeting}, {name}! Welcome to the support team."

print(greet_agent("Alice"))  # Output: Hello, Alice! Welcome to the support team.
print(greet_agent("Bob", "Hi"))  # Output: Hi, Bob! Welcome to the support team.    
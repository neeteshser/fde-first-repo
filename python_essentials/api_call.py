import requests

url = "https://api.github.com/users"
repo = requests.get(url, timeout=10)

print(f"Response status code: {repo.status_code}")
print(f"Response content: {repo.json()}")
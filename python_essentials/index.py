import os

env_var = os.environ.get('MY_ENV_VAR', 'development')

print(f'Environment variable value: {env_var}')

folder = os.environ["PATH"].split(os.pathsep)  # Get the first directory in the PAT
print(f'First directory in PATH: {len(folder) > 0 and folder[0] or "No directories found in PATH"}' and f' (Total directories in PATH: {len(folder)})')
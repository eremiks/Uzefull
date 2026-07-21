import os
print('YES' if os.environ.get('GITHUB_TOKEN') else 'NO')

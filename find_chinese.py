import os
import re

root = '/home/ght/tools/github_sitecreat/SiteCreat-AI-Powered-Static-Site-Generator'
chinese_pattern = re.compile(r'[\u4e00-\u9fff]+')

exclude_dirs = ['build', '.git', 'node_modules', '__pycache__']

files_with_chinese = []
for dirpath, dirnames, filenames in os.walk(root):
    dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
    for filename in filenames:
        filepath = os.path.join(dirpath, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
                if chinese_pattern.search(content):
                    files_with_chinese.append(filepath)
        except Exception as e:
            pass

print(f'Found {len(files_with_chinese)} files with Chinese content:')
for f in files_with_chinese:
    print(f'  {f}')

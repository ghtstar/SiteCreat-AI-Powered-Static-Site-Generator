"""setup.py — compatible旧版 pip/setuptools 的install入口"""

from setuptools import setup, find_packages

setup(
    name="sitecreat",
    version="2.0.0",
    description="AI 驱动纯静态网站generatetool — contentget/manage/build一体化",
    python_requires=">=3.9",
    packages=find_packages(include=["engine", "engine.*"]),
    install_requires=[
        "click>=8.0",
        "jinja2>=3.0",
        "pyyaml>=6.0",
        "markdown>=3.3",
        "requests>=2.25",
        "beautifulsoup4>=4.9",
        "lxml>=4.6",
        "python-frontmatter>=1.0",
        "rich>=12.0",
    ],
    entry_points={
        "console_scripts": [
            "sitecreat=engine.cli:main",
        ],
    },
)

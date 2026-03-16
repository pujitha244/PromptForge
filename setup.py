
from setuptools import setup, find_packages

setup(
    name="promptforge",
    version="1.0.0",
    description="An End-to-End Platform for Designing, Testing, and Deploying Prompt Workflows",
    author="PromptForge Team",
    packages=find_packages(),
    install_requires=[
        "streamlit>=1.28.0",
        "openai>=1.0.0",
        "firebase-admin>=6.2.0",
        "fastapi>=0.104.0",
        "uvicorn>=0.24.0",
        "pydantic>=2.0.0",
        "python-multipart>=0.0.6",
        "requests>=2.31.0",
        "plotly>=5.17.0",
        "streamlit-agraph>=0.0.45",
        "click>=8.0.0",
        "pandas>=1.5.0",
        "psutil>=5.9.0"
    ],
    entry_points={
        'console_scripts': [
            'promptforge=cli:cli',
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
    ],
)
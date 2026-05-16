# -*- coding: utf-8 -*-
"""
医疗设备心情指数监控系统
Setup script for installing the package
"""

from setuptools import setup, find_packages
import os

# Read long description from README if it exists
long_description = ""
readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
if os.path.exists(readme_path):
    with open(readme_path, 'r', encoding='utf-8') as f:
        long_description = f.read()

setup(
    name="equipment-emotion-monitor",
    version="0.1.0",
    description="医疗设备心情指数监控系统 - 用EWMA控制图监测设备状态",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="Hospital AI Team",
    author_email="ai-team@hospital.local",
    url="https://github.com/hospital-ai/equipment-emotion-monitor",
    packages=find_packages(where="src/python"),
    package_dir={"": "src/python"},
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.20.0",
        "pandas>=1.3.0",
        "scipy>=1.7.0",
        "pyyaml>=6.0",
        "websockets>=10.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-asyncio>=0.18.0",
            "pytest-cov>=3.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
        ],
        "web": [
            "fastapi>=0.68.0",
            "uvicorn>=0.15.0",
            "aiofiles>=0.8.0",
        ]
    },
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Healthcare Industry",
        "Topic :: Scientific/Engineering :: Medical Science Apps.",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
    ],
    entry_points={
        "console_scripts": [
            "em-engine=core_engine.scripts.run_engine:main",
        ],
    },
)
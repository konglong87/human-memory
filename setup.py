"""
Human Memory System - Setup Configuration
仿生记忆系统：让AI像人类一样思考和记忆
"""

from setuptools import setup, find_packages
import os

# Read README for long description
readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
with open(readme_path, 'r', encoding='utf-8') as f:
    long_description = f.read()

# Read requirements
requirements_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
with open(requirements_path, 'r', encoding='utf-8') as f:
    requirements = [
        line.strip() for line in f
        if line.strip() and not line.startswith('#')
    ]

setup(
    name='human-memory',
    version='1.0.0',
    author='Konglong',
    author_email='2235998553@qq.com',
    description='Bionic Memory System - Let AI think and remember like humans',
    long_description=long_description,
    long_description_content_type='text/markdown',
    url='https://github.com/konglong87/human-memory',
    packages=find_packages(exclude=['test*', 'tests*', 'memory-data*']),
    classifiers=[
        'Development Status :: 3 - Alpha',
        'Intended Audience :: Developers',
        'Intended Audience :: Science/Research',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Topic :: Scientific/Engineering :: Artificial Intelligence',
        'Topic :: Software Development :: Libraries :: Python Modules',
        'Topic :: Database',
        'Topic :: System :: Systems Management',
    ],
    python_requires='>=3.8',
    install_requires=requirements,
    extras_require={
        'ai': ['anthropic>=0.18.0'],
        'dev': ['pytest>=7.0', 'pytest-cov>=4.0'],
    },
    entry_points={
        'console_scripts': [
            'human-memory-test=test_mvp:test_mvp',
        ],
    },
    include_package_data=True,
    zip_safe=False,
    keywords='memory system, AI,human bionic memory, knowledge management, risk prediction',
    project_urls={
        'Bug Reports': 'https://github.com/konglong87/human-memory/issues',
        'Source': 'https://github.com/konglong87/human-memory',
        'Documentation': 'https://github.com/konglong87/human-memory#readme',
    },
)
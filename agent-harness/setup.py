from setuptools import setup, find_namespace_packages

setup(
    name="cli-anything-twapi",
    version="0.1.0",
    description="CLI for TwitterAPI.io - interact with Twitter/X from the command line",
    packages=find_namespace_packages(include=["cli_anything.*"]),
    python_requires=">=3.10",
    install_requires=[
        "click>=8.0",
        "requests>=2.28",
    ],
    extras_require={
        "dev": ["pytest>=7.0"],
    },
    entry_points={
        "console_scripts": [
            "twapi=cli_anything.twapi.twapi_cli:main",
            "cli-anything-twapi=cli_anything.twapi.twapi_cli:main",
        ],
    },
)

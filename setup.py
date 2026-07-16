from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

with open("requirements.txt", "r", encoding="utf-8") as f:
    requirements = [line.strip() for line in f if line.strip() and not line.startswith("#")]

setup(
    name="pomodoro",
    version="0.1.0",
    description="A terminal-based Pomodoro Timer",
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="bupttcl",
    author_email="bupttcl@126.com",
    packages=find_packages(),
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "pomodoro=pomodoro.cli:main",
        ],
    },
    python_requires=">=3.10",
)

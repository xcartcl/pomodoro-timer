# Pomodoro Timer

A terminal-based Pomodoro Timer built with Python, `click`, and `rich`.

## Features

- Classic Pomodoro workflow: 25 min work / 5 min short break / 15 min long break
- Customizable session durations
- Real-time terminal UI with progress bar
- macOS desktop notifications
- Session history tracking
- Keyboard controls (pause/resume/skip/quit)

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Install the package
pip install -e .
```

## Usage

### Start a timer

```bash
pomodoro
```

### Custom durations

```bash
pomodoro --work 30 --short-break 8 --long-break 20 --cycles 4
```

### Show statistics

```bash
pomodoro stat
```

### Keyboard controls

| Key | Action     |
|-----|------------|
| p   | Pause      |
| r   | Resume     |
| s   | Skip phase |
| q   | Quit       |

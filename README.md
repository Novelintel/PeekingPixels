<h1 align="center">PeekingPixels</h1>

<p align="center"> <strong>Pixelation is not reliable text censorship.</strong> </p>

<p align="center"> An educational Python tool demonstrating why pixelation should not be trusted to hide sensitive text. </p>

Features
Pixelate digits, letters and special characters.
Customize background and foreground colors.
Choose different fonts.
Configure pixelation grids.
Analyze images against different grid configurations.
Generate randomized pixelation puzzles.
Experiment with messaging app-inspired themes.
Installation

Clone the repository:

```bash
git clone https://github.com/YOUR_USERNAME/PeekingPixels.git
cd PeekingPixels
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Usage

Start the interactive CLI:

```bash
python3 PeekingPixels.py
```

Generate pixelated characters:

```bash
python3 PeekingPixels.py --digits "HELLO123" --grid 2x4
```

Customize colors and fonts:

```bash
python3 PeekingPixels.py --bg "#2f3a8c" --fg "#ffffff" --font "DejaVu Sans:bold"
```

Analyze an image:

```bash
python3 PeekingPixels.py --image code.png --grids 2x4,3x6,4x8
```

View available fonts:

```bash
python3 PeekingPixels.py --list-fonts
```

View all available arguments:

```bash
python3 PeekingPixels.py --help
```

Puzzle Generator

PeekingPixels includes a puzzle generator with three difficulty levels:

Easy
Medium
Hard

Puzzles contain randomized text and messaging app-inspired designs.

Why PeekingPixels?

Pixelation is frequently used to hide sensitive information in screenshots and images.

However, pixelation does not necessarily remove the underlying information. Depending on the character, grid size, font and surrounding context, some text may remain recognizable or potentially reconstructable.

PeekingPixels demonstrates why pixelation should not be treated as a reliable security or privacy measure.

For genuinely sensitive information, completely remove or cover the original content before sharing an image.

Requirements
Python 3.9+
Pillow
NumPy
Disclaimer

This project is intended for educational purposes and privacy awareness.

Only analyze images you own or have permission to examine.

Never rely on pixelation alone to protect sensitive information.

License

This project is licensed under the MIT License.

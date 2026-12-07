<h1 align="center">PeekingPixels</h1>

<p align="center"> <strong>Pixelation is not reliable text censorship.</strong> </p>

<p align="center"> An educational Python tool demonstrating why pixelation should not be trusted to hide sensitive text. </p>

<hr>

<h2>Features</h2>

<ul> <li>Pixelate digits, letters and special characters.</li> <li>Customize background and foreground colors.</li> <li>Choose different fonts.</li> <li>Configure pixelation grids.</li> <li>Analyze images against different grid configurations.</li> <li>Generate randomized pixelation puzzles.</li> <li>Experiment with messaging app-inspired themes.</li> </ul>

<h2>Installation</h2>

<h3>1. Clone the repository</h3>

```bash
git clone https://github.com/YOUR_USERNAME/PeekingPixels.git
cd PeekingPixels
```

<h3>3. Install dependencies</h3>

```bash
pip install -r requirements.txt
```

<h2>Usage</h2>

<h3>Start the interactive CLI</h3>

```bash
python3 PeekingPixels.py
```

<h3>Generate pixelated characters</h3>

```bash
python3 PeekingPixels.py --digits "HELLO123" --grid 2x4
```

<h3>Customize colors and fonts</h3>

```bash
python3 PeekingPixels.py --bg "#2f3a8c" --fg "#ffffff" --font "DejaVu Sans:bold"
```

<h3>Analyze an image</h3>

```bash
python3 PeekingPixels.py --image code.png --grids 2x4,3x6,4x8
```

<h3>List installed fonts</h3>

```bash
python3 PeekingPixels.py --list-fonts
```

<h3>View all available arguments</h3>

```bash
python3 PeekingPixels.py --help
```

<h2>Puzzle Generator</h2>

<p>PeekingPixels includes a puzzle generator with three difficulty levels:</p>

<ul> <li><strong>Easy</strong></li> <li><strong>Medium</strong></li> <li><strong>Hard</strong></li> </ul>

<p>Puzzles contain randomized text and messaging app-inspired designs.</p>

<h2>Why PeekingPixels?</h2>

<p> Pixelation is frequently used to hide sensitive information in screenshots and images. </p>

<p> However, pixelation does not necessarily remove the underlying information. Depending on the character, grid size, font and surrounding context, some text may remain recognizable or potentially reconstructable. </p>

<p> PeekingPixels demonstrates why pixelation should not be treated as a reliable security or privacy measure. </p>

<p> For genuinely sensitive information, completely remove or cover the original content before sharing an image. </p>

<h2>Requirements</h2>

<ul> <li>Python 3.9+</li> <li>Pillow</li> <li>NumPy</li> </ul>

<h2>Disclaimer</h2>

<p> This project is intended for educational purposes and privacy awareness. </p>

<p> Only analyze images you own or have permission to examine. </p>

<p> <strong>Never rely on pixelation alone to protect sensitive information.</strong> </p>

<h2>License</h2>

<p> This project is licensed under the <a href="LICENSE">MIT License</a>. </p>

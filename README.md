# Mandelbrot Sets

A Manim animation that visualizes the Mandelbrot set and zooms into a detail
near `c = -0.743643887 + 0.136895i`. The scene recomputes the fractal image as
the camera zooms so the detail remains visible.

## Requirements

- Python
- [Manim Community Edition](https://docs.manim.community/en/stable/installation.html)
- NumPy

Install the Python packages with:

```bash
python -m pip install manim numpy
```

Manim may also need system dependencies such as FFmpeg and LaTeX. See its
[installation guide](https://docs.manim.community/en/stable/installation.html)
for platform-specific instructions.

## Render

From this directory, render the Mandelbrot zoom animation:

```bash
manim -pql main.py MandelbrotScene
```

Render the title scene with:

```bash
manim -pql main.py Topic_Title
```

Use `-pqh` instead of `-pql` for a higher-quality render. Rendered files are
written under `media/`.

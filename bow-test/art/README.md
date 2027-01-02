# Bow test art

Pixel art, drawn from zero by our own scripts. No packs, no outside images.
One art pixel is 4 screen pixels at 1920x1080, so one screen is 480x270.

## For the game

- `sprites/`: characters, facing right, on a clear background. Flip for left.
  They stand on the bottom row, in the middle of the picture.
- `court/court-nofire.png`: the whole court, 1440x810 (3x3 screens), flames not drawn.
- `court/court-standing.png`: only the standing things, same size. Redraw a thing's
  `box` over a character who is behind it (character y is less than the thing's `base`).
- `court/court.json`: `solid` is what blocks walking (ellipses), `standing` is the
  boxes for drawing order, `flames` is where fire burns.
- `court/court-void.png`: white is where the ground has fallen away.
- `court/court-light.png`: light at 1/8 size. Red is fire, green is moonlight
  (value / 200). Use it to tint characters.
- `court/court.png`: the court with flames, to look at.
- `pictures/`: the three stills.

Not drawn yet: walking, attack, hit and death frames. Small has 3 running poses.

## To draw again

In `tools/`, with Python, numpy, scipy, numba and Pillow:

    python3 sprites.py && python3 world.py && python3 shot.py

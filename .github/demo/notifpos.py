"""Emulator helper: where the first notification card on the lock screen is, from a screenshot (uiautomator
cannot dump while the countdown notification updates every second). Prints 'bodyX bodyY chevronX chevronY',
or with 'action': 'x y' of the first action button (left side of the bottom strip of the expanded card).
(c) 2026 3Shamrocks Studio (Dave Markovich). All rights reserved."""
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert('RGB'); W, H = im.size
light = lambda p: sum(p) > 690   # the white card
x = W // 2; y = int(H * 0.15)
while y < H and not light(im.getpixel((x, y))): y += 2
top = y
while y < H and light(im.getpixel((x, y))) or (y < H and light(im.getpixel((int(W * 0.08), y)))): y += 2
bot = y
if len(sys.argv) > 2 and sys.argv[2] == 'action':
    # expanded in the shade: the red SOS icon marks the card; "Cancel, I'm OK" sits 263 px (420 dpi) below it
    red = None
    for yy in range(int(H * 0.1), int(H * 0.8), 3):
        for xx in range(60, 170, 4):
            r, g, b = im.getpixel((xx, yy))
            if r > 200 and g < 70 and b < 90: red = yy; break
        if red: break
    print(int(W * 0.27), (red or top) + 263 + 20)
else:
    mid = top + min(110, (bot - top) // 2)
    print(W // 2, mid, int(W * 0.89), mid)

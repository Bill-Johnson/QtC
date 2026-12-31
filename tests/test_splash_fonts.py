"""The "QtC" lettering in the icon must be full size whatever fonts exist.

macOS has none of the Linux / Windows font files make_splash.py asked for,
so the first .icns had ~10 px lettering at every icon size (PR #11).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import make_splash as S

fails = []
def check(label, cond, extra=""):
    print(("  ok   " if cond else "  FAIL ") + label + (f"  {extra}" if extra else ""))
    if not cond: fails.append(label)

real = S.ImageFont.truetype
asked = []

def no_fonts(name=None, *a, **k):
    """A computer with no named font. Pillow's own built-in one still loads."""
    if isinstance(name, str):
        asked.append(name)
        raise OSError("cannot open resource")
    return real(name, *a, **k)

def lettering_width(size):
    """Width of the lettering, as a share of the icon (left of the waves)."""
    img = S.make_icon(size).crop((0, 0, int(size * 0.70), size))
    px = img.load()
    xs = [x for x in range(img.width) for y in range(img.height)
          if px[x, y] == S.QTC_GREEN]
    return (max(xs) - min(xs)) / size if xs else 0

for size in (128, 256, 512):
    share = lettering_width(size)
    check(f"{size} px icon, this computer's fonts", share > 0.35, f"{share:.2f}")

S.ImageFont.truetype = no_fonts
try:
    for size in (128, 256, 512):
        # only the lettering's own font matters here, so measure it directly
        f = S.font("DejaVuSans-Bold.ttf", size=int(size * 0.26))
        box = f.getbbox("QtC")
        share = (box[2] - box[0]) / size
        check(f"{size} px icon, no fonts found", share > 0.35, f"{share:.2f}")
finally:
    S.ImageFont.truetype = real
check("macOS font name is tried", "Arial Bold.ttf" in asked)

print("FAILED: " + ", ".join(fails) if fails else "ALL PASS")
sys.exit(1 if fails else 0)

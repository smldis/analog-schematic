"""Generate the worked example using only files in this skill."""

from pathlib import Path
import sys
from draft import Sheet


def draw():
    sheet = Sheet(Path(__file__).resolve().parents[1] / "assets/pair.spi", 870, 630)
    wire = sheet.wire
    sheet.text(22, 25, "Differential stage", size=21)
    sheet.port("vdd", 385, 49, "t")
    sheet.port("vss", 505, 589, "b")
    wire((255, 80), (515, 80))
    wire((385, 49), (385, 80))
    wire((385, 560), (675, 560))
    wire((505, 560), (505, 589))

    # The inward-facing load gates share a short diode connection.
    a, b, g = sheet.mos("XM3", 255, 146, h=1)
    c, d, k = sheet.mos("XM4", 515, 146)
    wire(a, (255, 80))
    wire(c, (515, 80))
    wire(g, k)
    wire((355, 146), (355, 212), (255, 212))

    left, ls, lg = sheet.mos("XM1", 255, 340)
    right, rs, rg = sheet.mos("XM2", 515, 340, h=1)
    wire(b, left)
    wire(d, right)
    for name, pin, x, side in [("inp", lg, 135, "l"), ("inn", rg, 610, "r")]:
        wire(pin, (x, 340))
        sheet.port(name, x, 340, side)

    drain, src, gate = sheet.mos("XM5", 385, 480)
    wire(ls, (255, 405), (515, 405), rs)
    wire((385, 405), drain)
    wire(src, (385, 560))
    wire(gate, (255, 480))
    sheet.port("bias", 255, 480)
    wire((515, 245), (755, 245))
    sheet.port("out", 755, 245, "r")
    top, bottom = sheet.passive("XC1", 675, 410)
    wire(top, (675, 245))
    wire(bottom, (675, 560))
    return sheet


if __name__ == "__main__":
    draw().save(sys.argv[1] if len(sys.argv) > 1 else "pair.png")

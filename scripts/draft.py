"""Generic schematic drafting primitives. All dimensions in logical pixels."""

from PIL import Image, ImageDraw, ImageFont
from collections import defaultdict
from pathlib import Path
import os
from functools import lru_cache


@lru_cache(None)
def font(size):
    for face in filter(
        None,
        [
            os.getenv("SCHEMATIC_FONT"),
            "LiberationSans-Bold.ttf",
            "DejaVuSans-Bold.ttf",
            "Arial Bold.ttf",
        ],
    ):
        try:
            return ImageFont.truetype(face, 3 * size)
        except OSError:
            pass
    raise OSError("Install Liberation Sans or set SCHEMATIC_FONT to a bold TTF path")


def parse(path):
    """Read one flat SKY130 X-instance subcircuit. Fail closed on unknown records."""
    parts = {}
    ports = None
    ended = False
    lines = []
    for row in Path(path).read_text(encoding="utf-8").splitlines():
        row = row.split("$")[0].strip()
        if not row or row.startswith("*"):
            continue
        if row.startswith("+") and lines:
            lines[-1] += " " + row[1:]
        else:
            lines.append(row)
    for row in lines:
        name, *a = row.split()
        if name.lower() == ".subckt" and ports is None and len(a) > 1:
            ports = set(a[1:])
            if len(ports) != len(a) - 1 or "=" in row:
                raise ValueError("Invalid or parameterized port list")
        elif name.lower() == ".ends" and ports is not None and not ended:
            ended = True
        elif name.lower().startswith("x") and ports is not None and not ended:
            if name in parts:
                raise ValueError(f"Duplicate device {name}")
            i = next(
                (j for j, s in enumerate(a) if s.lower().startswith("sky130_fd_pr__")),
                0,
            )
            model = a[i].lower() if i else ""
            kind = model.split("__")[-1].split("_")[0]
            if i != {"nfet": 4, "pfet": 4, "res": 3, "cap": 2}.get(kind):
                raise ValueError(f"Unsupported device or pin count: {row}")
            parts[name] = a[:i], [model, *a[i + 1 :]]
        else:
            raise ValueError(f"Unexpected record: {row}")
    if not ended or not parts:
        raise ValueError("Expected one complete .subckt with devices")
    return ports, parts


class Sheet:
    def __init__(self, path, width, height):
        self.path = path
        self.im = Image.new("L", (width * 3, height * 3), 255)
        self.d = ImageDraw.Draw(self.im)
        self.parts = {}
        self.pins = defaultdict(list)
        self.lines = []
        self.ports = set()
        self.done = set()
        self.ports, self.parts = parse(path)
        self.supply_names = set()
        self.body_labels = set()

    def line(self, *points, w=4):
        self.d.line([(3 * x, 3 * y) for x, y in points], 0, w, joint="curve")

    def dot(self, x, y, r=4):
        self.d.ellipse(((x - r) * 3, (y - r) * 3, (x + r) * 3, (y + r) * 3), 0)

    def text(self, x, y, t, align="l", size=16):
        f = font(size)
        self.d.text((3 * x, 3 * y), t, fill=0, font=f, anchor=align + "m")

    def wire(self, *points):
        for a, b in zip(points, points[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise ValueError(f"Diagonal wire {a} to {b}")
            if a != b:
                self.lines.append((a, b))
                self.line(a, b)

    def port(self, name, x, y, side="l"):
        self.ports.remove(name)
        self.pins[x, y].append(name)
        dx, dy, align = {
            "l": (-8, 0, "r"),
            "r": (8, 0, "l"),
            "t": (0, -16, "m"),
            "b": (0, 16, "m"),
        }[side]
        self.text(x + dx, y + dy, name.upper(), align, 17)

    def group(self, name):
        ns, m = self.parts[name]
        matches = [k for k, v in self.parts.items() if v == (ns, m)]
        if name in self.done:
            raise ValueError(f"Already represented: {name}")
        self.done.update(matches)
        count = len(matches) * next(
            (int(s[2:]) for s in m if s.lower().startswith("m=")), 1
        )
        return ns, m[0], name[1:] + (" ×" + str(count) if count > 1 else "")

    def mos(self, name, x, y, h=-1, flip=False):
        (dr, g, s, b), m, t = self.group(name)
        if h not in (-1, 1):
            raise ValueError("Expected h=-1 or 1")
        if b != s:
            self.body_labels.add(b)
        p = "pfet" in m
        a = (x, y - 20)
        c = (x, y + 20)
        gate = (x + h * 40, y)
        top = p != flip
        for pt, n in zip([a, c, gate], [s if top else dr, dr if top else s, g]):
            self.pins[pt].append(n)
        for dy in [-20, 0, 20]:
            self.line((x, y + dy), (x + h * 24, y + dy))
            self.line((x + h * 24, y + dy - 6), (x + h * 24, y + dy + 6), w=7)
        self.line((x + h * 30, y - 21), (x + h * 30, y + 21))
        self.line(gate, (x + h * 30, y))
        tip, base = (3, 16) if p else (21, 8)
        self.d.polygon(
            [
                (3 * (x + h * i), 3 * (y + j))
                for i, j in [(tip, 0), (base, -6), (base, 6)]
            ],
            0,
        )
        align = "l" if h < 0 else "r"
        if b == s:
            self.line((x, y), a if top else c)
            self.dot(x, y - 20 if top else y + 20, 3)
            self.text(x - h * 10, y, t, align)
        else:
            self.line((x, y), (x - h * 8, y))
            self.text(x - h * 12, y, b.upper(), align, 12)
            self.text(x - h * 10, y - 20, t, align)
        if flip:
            self.text(x - h * 10, y + 20 if not top else y - 39, "S", align, 11)
        return a, c, gate

    def passive(self, name, x, y, horiz=False, reverse=False):
        ns, m, t = self.group(name)
        if len(ns) not in (2, 3):
            raise ValueError(f"Expected a passive: {name}")
        if len(ns) == 3:
            if ns[2] not in self.supply_names:
                raise ValueError(f"Unexpected substrate: {ns[2]}")
            self.body_labels.add(ns[2])
            self.text(
                x if horiz else x + 25,
                y + 22 if horiz else y + 18,
                "B=" + ns[2].upper(),
                "m" if horiz else "l",
                11,
            )

        def pt(i, j):
            return (x + j, y + i) if horiz else (x + i, y + j)

        ends = pt(0, -30), pt(0, 30)
        for q, n in zip(ends, ns[:2][::-1] if reverse else ns):
            self.pins[q].append(n)
        if "cap" in m:
            for j in [-1, 1]:
                self.line(pt(0, j * 30), pt(0, j * 5))
                self.line(pt(-17, j * 5), pt(17, j * 5), w=7)
        else:
            self.line(
                ends[0],
                pt(0, -24),
                *[pt(7 * (-1) ** i, -20 + i * 8) for i in range(6)],
                pt(0, 24),
                ends[1],
            )
        self.text(
            x if horiz else x + 25, y - 22 if horiz else y, t, "m" if horiz else "l"
        )
        return ends

    def save(self, path):
        points = set(self.pins) | {p for ab in self.lines for p in ab}
        root = {p: p for p in points}
        dirs = defaultdict(set)

        def get(p):
            while root[p] != p:
                p = root[p]
            return p

        for a, b in self.lines:
            for p in points:
                if all(min(i, j) <= k <= max(i, j) for i, j, k in zip(a, b, p)):
                    root[get(p)] = get(a)
                    for q in (a, b):
                        if p != q:
                            dirs[p].add(tuple((i > j) - (i < j) for i, j in zip(q, p)))
        groups = defaultdict(list)
        byname = defaultdict(set)
        for p, ns in self.pins.items():
            for n in ns:
                groups[get(p)].append((n, p))
                byname[n].add(get(p))
        for p in points:
            if len(dirs[p]) >= 3:
                self.dot(*p)
        faults = [
            ("short", v) for v in groups.values() if len(set(n for n, p in v)) > 1
        ]
        faults.extend(
            ("open", n, [groups[r] for r in rr])
            for n, rr in byname.items()
            if len(rr) > 1
        )
        faults.extend(
            ("loose", p) for p in points if len(dirs[p]) + len(self.pins[p]) < 2
        )
        faults.extend(("unresolved body", n) for n in self.body_labels - set(byname))
        faults.extend(
            ("outside sheet", p)
            for p in points
            if not (0 <= p[0] * 3 < self.im.width and 0 <= p[1] * 3 < self.im.height)
        )
        faults.extend(
            ("floating wire", r) for r in {get(p) for p in points} - set(groups)
        )
        if faults or self.ports or set(self.parts) - self.done:
            raise ValueError(
                f"Connectivity errors {faults}, missing ports {self.ports}, missing devices {set(self.parts)-self.done}"
            )
        self.im.resize(
            (self.im.width * 2 // 3, self.im.height * 2 // 3), Image.Resampling.LANCZOS
        ).save(path)
        print("verified", path, len(self.done), len(byname))

"""Tiny 5x7 bitmap font: turns <text class="px"> elements into pixel <rect>s.

GitHub serves README images with a CSP that blocks embedded fonts, so pixel
text has to be drawn as shapes to look the same everywhere.
"""
import html, re

G = {
 "A": ".###.#...##...#######...##...##...#", "B": "####.#...##...#####.#...##...#####.",
 "C": ".#####....#....#....#....#.....####", "D": "####.#...##...##...##...##...#####.",
 "E": "######....#....####.#....#....#####", "F": "######....#....####.#....#....#....",
 "G": ".#####....#....#.####...##...#.####", "H": "#...##...##...#######...##...##...#",
 "I": "#####..#....#....#....#....#..#####", "J": "..###...#....#....#.#..#.#..#..##..",
 "K": "#...##..#.#.#..##...#.#..#..#.#...#", "L": "#....#....#....#....#....#....#####",
 "M": "#...###.###.#.##.#.##...##...##...#", "N": "#...###..##.#.##..###...##...##...#",
 "O": ".###.#...##...##...##...##...#.###.", "P": "####.#...##...#####.#....#....#....",
 "Q": ".###.#...##...##...##.#.##..#..##.#", "R": "####.#...##...#####.#.#..#..#.#...#",
 "S": ".#####....#.....###.....#....#####.", "T": "#####..#....#....#....#....#....#..",
 "U": "#...##...##...##...##...##...#.###.", "V": "#...##...##...##...##...#.#.#...#..",
 "W": "#...##...##...##.#.##.#.###.###...#", "X": "#...##...#.#.#...#...#.#.#...##...#",
 "Y": "#...##...#.#.#...#....#....#....#..", "Z": "#####....#...#...#...#...#....#####",
 "0": ".###.#...##..###.#.###..##...#.###.", "1": "..#...##....#....#....#....#...###.",
 "2": ".###.#...#....#...#...#...#...#####", "3": "####.....#....#.###.....#....#####.",
 "4": "#...##...##...######....#....#....#", "5": "######....#....####.....#....#####.",
 "6": ".###.#....#....####.#...##...#.###.", "7": "#####....#...#...#....#....#....#..",
 "8": ".###.#...##...#.###.#...##...#.###.", "9": ".###.#...##...#.####....#....#.###.",
 " ": "." * 35, ">": "#.....#.....#.....#...#...#...#....", "/": "....#....#...#...#...#...#....#....",
 "&": ".##..#..#.#.#...#...#.#.##..#..##.#", "'": "..#....#...#.......................",
 ",": ".........................#...#.....", ".": "................................#..",
 "_": "..............................#####", "-": "...............#####...............",
 ":": "...........#..............#........", "!": "..#....#....#....#....#.........#..",
}


def draw(text, x, y, u, anchor="start"):
    """Pixel rects for text with baseline y. Returns (svg, width)."""
    text = text.upper()
    w = len(text) * 6 * u - u
    x0 = x - (w / 2 if anchor == "middle" else w if anchor == "end" else 0)
    out, top = [], y - 7 * u
    for i, ch in enumerate(text):
        g = G.get(ch, G[" "])
        for r in range(7):
            row, c = g[r*5:(r+1)*5], 0
            while c < 5:
                if row[c] == "#":
                    s = c
                    while c < 5 and row[c] == "#": c += 1
                    out.append(f'<rect x="{x0 + (i*6 + s)*u:g}" y="{top + r*u:g}" width="{(c-s)*u:g}" height="{u:g}"/>')
                else:
                    c += 1
    return "".join(out), w


def _attr(s, k, d=None):
    m = re.search(rf'{k}="([^"]*)"', s)
    return m.group(1) if m else d


def convert(svg):
    """Replace every <text class="px ..."> (with optional <tspan fill/class>) by pixel rects."""
    def one(m):
        attrs, body = m.group(1), m.group(2)
        cls = _attr(attrs, "class").replace("px", "").strip()
        style, fill = _attr(attrs, "style"), _attr(attrs, "fill", "#fff")
        u = float(_attr(attrs, "font-size", "16")) / 8
        x, y, anchor = float(_attr(attrs, "x")), float(_attr(attrs, "y")), _attr(attrs, "text-anchor", "start")
        parts = []
        for t in re.finditer(r'<tspan([^>]*)>(.*?)</tspan>|([^<]+)', body):
            if t.group(3) is not None:
                parts.append((fill, "", html.unescape(t.group(3))))
            else:
                parts.append((_attr(t.group(1), "fill", fill), _attr(t.group(1), "class", ""), html.unescape(t.group(2))))
        total = sum(len(p[2]) for p in parts) * 6 * u - u
        cx = x - (total / 2 if anchor == "middle" else total if anchor == "end" else 0)
        out = []
        for f, c, s in parts:
            rects, _ = draw(s, cx, y, u)
            out.append(f'<g fill="{f}"{f" class={chr(34)}{c}{chr(34)}" if c else ""}>{rects}</g>')
            cx += len(s) * 6 * u
        g_attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
        return f'<g{g_attrs} shape-rendering="crispEdges">{"".join(out)}</g>'
    return re.sub(r'<text (class="px[^"]*"[^>]*)>(.*?)</text>', one, svg, flags=re.S)

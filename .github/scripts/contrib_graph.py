"""Render assets/contrib.svg: a themed contribution heatmap + 30-day activity graph."""
import base64, json, os, sys, urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "SeeyaVhora")
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/contrib.svg"
FONT = "Consolas, 'JetBrains Mono', 'Courier New', monospace"
TTF = os.path.join(os.path.dirname(OUT) or ".", "Silkscreen.ttf")
F64 = base64.b64encode(open(TTF, "rb").read()).decode()
PINK, LAV, BLUE, BG, LINE = "#FF8FCF", "#B39DFF", "#7FB8FF", "#0D0B14", "#2A2340"


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}",
             "variables": {"u": USER}}
        req = urllib.request.Request("https://api.github.com/graphql", json.dumps(q).encode(),
                                     {"Authorization": f"bearer {token}", "Content-Type": "application/json"})
        weeks = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        return [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    req = urllib.request.Request(f"https://github-contributions-api.jogruber.de/v4/{USER}?y=last", headers={"User-Agent": "readme-graph"})
    return [(d["date"], d["count"]) for d in json.load(urllib.request.urlopen(req))["contributions"]]


def notch(x, y, w, h, n=10):
    p = [(x+n, y), (x+w-n, y), (x+w-n, y+n/2), (x+w-n/2, y+n/2), (x+w-n/2, y+n), (x+w, y+n), (x+w, y+h-n), (x+w-n/2, y+h-n),
         (x+w-n/2, y+h-n/2), (x+w-n, y+h-n/2), (x+w-n, y+h), (x+n, y+h), (x+n, y+h-n/2), (x+n/2, y+h-n/2), (x+n/2, y+h-n),
         (x, y+h-n), (x, y+n), (x+n/2, y+n), (x+n/2, y+n/2), (x+n, y+n/2)]
    return "M" + " L".join(f"{a:g},{b:g}" for a, b in p) + " Z"


days = sorted(fetch())
days = [d for d in days if d[0] <= date.today().isoformat()]
total = sum(c for _, c in days)

# ---- heatmap (last 53 weeks, Sunday-start columns) ----
first = date.fromisoformat(days[0][0])
pad = (first.weekday() + 1) % 7
cells = [None] * pad + days
mx = max([c for _, c in days] + [1])
levels = ["#1C1828", "#4B3A7A", "#7C5CE0", LAV, PINK]
def lvl(c):
    if c == 0: return levels[0]
    r = c / mx
    return levels[1] if r <= .25 else levels[2] if r <= .5 else levels[3] if r <= .75 else levels[4]

S, G, X0, Y0 = 13, 3, 52, 70
heat = []
for i, cell in enumerate(cells):
    if cell is None: continue
    wk, dw = divmod(i, 7)
    heat.append(f'<rect x="{X0 + wk*(S+G)}" y="{Y0 + dw*(S+G)}" width="{S}" height="{S}" fill="{lvl(cell[1])}"><title>{cell[0]}: {cell[1]}</title></rect>')
months, last = [], None
for i, cell in enumerate(cells):
    if cell is None or i % 7: continue
    m = date.fromisoformat(cell[0]).strftime("%b")
    if m != last:
        months.append(f'<text x="{X0 + (i//7)*(S+G)}" y="{Y0-10}" fill="#8E87A3" font-size="11">{m}</text>')
        last = m
dlabels = "".join(f'<text x="{X0-10}" y="{Y0 + r*(S+G) + 10}" text-anchor="end" fill="#8E87A3" font-size="10">{t}</text>' for r, t in [(1, "Mon"), (3, "Wed"), (5, "Fri")])
legend = "".join(f'<rect x="{760 + i*16}" y="198" width="12" height="12" fill="{c}"/>' for i, c in enumerate(levels))

# ---- 30-day line/area graph ----
recent = days[-30:]
GX, GY, GW, GH = 52, 262, 800, 150
rmax = max([c for _, c in recent] + [1])
pts = [(GX + i * GW / (len(recent) - 1), GY + GH - c / rmax * GH) for i, (_, c) in enumerate(recent)]
line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
area = f"M{GX},{GY+GH} L" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f" L{GX+GW},{GY+GH} Z"
grid = "".join(f'<line x1="{GX}" x2="{GX+GW}" y1="{GY + GH*k/4:.1f}" y2="{GY + GH*k/4:.1f}" stroke="{LINE}" stroke-dasharray="3 5"/>'
               f'<text x="{GX-10}" y="{GY + GH*k/4 + 4:.1f}" text-anchor="end" fill="#8E87A3" font-size="10">{round(rmax*(1-k/4))}</text>' for k in range(5))
dots = "".join(f'<rect x="{x-3.5:.1f}" y="{y-3.5:.1f}" width="7" height="7" fill="{BLUE}" stroke="{BG}" stroke-width="1.5"><title>{d}: {c}</title></rect>' for (x, y), (d, c) in zip(pts, recent))
xl = "".join(f'<text x="{pts[i][0]:.1f}" y="{GY+GH+20}" text-anchor="middle" fill="#8E87A3" font-size="10">{date.fromisoformat(recent[i][0]).strftime("%d %b")}</text>' for i in range(0, len(recent), 5))

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 466" width="100%" font-family="{FONT}" shape-rendering="crispEdges">
<defs>
<linearGradient id="g" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{PINK}"/><stop offset=".5" stop-color="{LAV}"/><stop offset="1" stop-color="{BLUE}"/></linearGradient>
<linearGradient id="a" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LAV}" stop-opacity=".45"/><stop offset="1" stop-color="{LAV}" stop-opacity="0"/></linearGradient>
<style>@font-face{{font-family:px;src:url(data:font/ttf;base64,{F64}) format('truetype')}}.px{{font-family:px,{FONT}}}.ln{{stroke-dasharray:3000;stroke-dashoffset:3000;animation:d 2.5s ease-out forwards}}@keyframes d{{to{{stroke-dashoffset:0}}}}</style>
</defs>
<path d="{notch(8, 8, 890, 456)}" fill="#3A2775"/><path d="{notch(2, 2, 890, 456)}" fill="{BG}" stroke="{LINE}" stroke-width="2"/>
<text class="px" x="30" y="36" fill="#fff" font-size="16">CONTRIBUTION GRAPH</text>
<text class="px" x="866" y="36" text-anchor="end" fill="{PINK}" font-size="12">SCORE {total:06d} / 1Y</text>
{''.join(months)}{dlabels}{''.join(heat)}
<text x="752" y="208" text-anchor="end" fill="#8E87A3" font-size="10">Less</text>{legend}<text x="844" y="208" fill="#8E87A3" font-size="10">More</text>
<text class="px" x="30" y="244" fill="{LAV}" font-size="12">LAST 30 DAYS</text>
{grid}
<path d="{area}" fill="url(#a)"/>
<polyline class="ln" points="{line}" fill="none" stroke="url(#g)" stroke-width="3" stroke-linejoin="miter" stroke-linecap="square"/>
{dots}{xl}
</svg>'''
os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
open(OUT, "w", encoding="utf-8").write(svg)
print(f"wrote {OUT}: {len(days)} days, {total} contributions")

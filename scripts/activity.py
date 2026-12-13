"""Builds assets/activity.svg: an animated line chart of weekly contributions (last 12 months)."""
import json, os, sys, urllib.request, datetime

def fetch(user, token):
    q = """query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{
      totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"l": user}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"])) for w in cal["weeks"]]
    return weeks, cal["totalContributions"]

def render(weeks, total, out):
    W, H, L, R, T, B = 880, 300, 50, 24, 70, 50
    pw, ph = W - L - R, H - T - B
    vals = [v for _, v in weeks]; n = len(vals); top = max(4, max(vals))
    top = top + (-top % 4)
    xs = [L + i * pw / (n - 1) for i in range(n)]
    ys = [T + ph - v / top * ph for v in vals]
    # smooth curve (Catmull-Rom -> cubic Bezier)
    d = f"M{xs[0]:.1f},{ys[0]:.1f}"
    for i in range(n - 1):
        x0, y0 = (xs[i-1], ys[i-1]) if i else (xs[i], ys[i])
        x3, y3 = (xs[i+2], ys[i+2]) if i + 2 < n else (xs[i+1], ys[i+1])
        c1 = (xs[i] + (xs[i+1] - x0) / 6, ys[i] + (ys[i+1] - y0) / 6)
        c2 = (xs[i+1] - (x3 - xs[i]) / 6, ys[i+1] - (y3 - ys[i]) / 6)
        c1y = min(max(c1[1], T), T + ph); c2y = min(max(c2[1], T), T + ph)
        d += f" C{c1[0]:.1f},{c1y:.1f} {c2[0]:.1f},{c2y:.1f} {xs[i+1]:.1f},{ys[i+1]:.1f}"
    area = d + f" L{xs[-1]:.1f},{T+ph} L{xs[0]:.1f},{T+ph} Z"
    grid = "".join(
        f'<line x1="{L}" x2="{W-R}" y1="{T+ph-k*ph/4:.1f}" y2="{T+ph-k*ph/4:.1f}" stroke="#21262d"/>'
        f'<text x="{L-10}" y="{T+ph-k*ph/4+4:.1f}" text-anchor="end" class="ax">{top*k//4}</text>' for k in range(5))
    months, prev = "", None
    for i, (date, _) in enumerate(weeks):
        m = datetime.date.fromisoformat(date).strftime("%b")
        if m != prev and i < n - 2:
            prev = m; months += f'<text x="{xs[i]:.1f}" y="{H-B+22}" text-anchor="middle" class="ax">{m}</text>'
    dots = "".join(
        f'<circle cx="{xs[i]:.1f}" cy="{ys[i]:.1f}" r="4" class="dot" style="animation-delay:{0.3+2.2*i/n:.2f}s"/>'
        for i, v in enumerate(vals) if v)
    best = max(vals)
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<style>
text{{font-family:'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif}}
.ax{{fill:#8b949e;font-size:12px}}
.line{{stroke-dasharray:1;stroke-dashoffset:1;animation:draw 2.5s ease-out .3s forwards}}
.area{{opacity:0;animation:fade 1s ease 2s forwards}}
.dot{{fill:#0d1117;stroke:#3fb950;stroke-width:2.5;opacity:0;animation:pop .4s ease forwards;transform-box:fill-box;transform-origin:center}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
@keyframes fade{{to{{opacity:1}}}}
@keyframes pop{{0%{{opacity:0;transform:scale(0)}}70%{{transform:scale(1.4)}}100%{{opacity:1;transform:scale(1)}}}}
</style>
<defs>
<linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="#58a6ff"/><stop offset=".5" stop-color="#d2a8ff"/><stop offset="1" stop-color="#3fb950"/></linearGradient>
<linearGradient id="ar" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#1f6feb" stop-opacity=".45"/><stop offset="1" stop-color="#1f6feb" stop-opacity="0"/></linearGradient>
</defs>
<rect width="{W}" height="{H}" rx="12" fill="#0d1117" stroke="#30363d"/>
<text x="{L}" y="36" fill="#58a6ff" font-size="18" font-weight="600">Contribution activity</text>
<text x="{L}" y="56" class="ax">Weekly contributions · last 12 months</text>
<text x="{W-R}" y="36" text-anchor="end" fill="#3fb950" font-size="18" font-weight="600">{total}</text>
<text x="{W-R}" y="56" text-anchor="end" class="ax">total · best week {best}</text>
{grid}{months}
<path d="{area}" fill="url(#ar)" class="area"/>
<path d="{d}" fill="none" stroke="url(#ln)" stroke-width="3" stroke-linecap="round" class="line" pathLength="1"/>
{dots}
</svg>'''
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w").write(svg)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        import random; random.seed(3); start = datetime.date(2025, 12, 14)
        wk = [((start + datetime.timedelta(weeks=i)).isoformat(), random.choice([0,0,0,1,2,5,8])) for i in range(53)]
        render(wk, sum(v for _, v in wk), sys.argv[2])
    else:
        w, t = fetch(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"])
        render(w, t, "assets/activity.svg")

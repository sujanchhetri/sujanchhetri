"""Refresh the "Latest projects" block in README.md from GitHub (pinned first, then recently pushed)."""
import json, os, re, urllib.request
from datetime import datetime, timezone

Q = """query($l:String!){user(login:$l){
  pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{...R}}}
  repositories(first:30,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{...R}}}}
fragment R on Repository{name description url homepageUrl stargazerCount pushedAt primaryLanguage{name}}"""
SKIP = {"sujanchhetri", "sujanchhetri.github.io"}
SITE = "https://sujan.najusdigital.com/"   # custom domain of the GitHub Pages sites
on_site = lambda u: re.sub(r"^https://sujanchhetri\.github\.io/", SITE, u or "", flags=re.I)
SERIES = ["site-status", "sysadmin-toolkit", "outage-timeline",
          "self-hosting-atlas", "linux-command-trainer", "ports-protocols-explorer"]

def gql(query, variables):
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["data"]

login = os.environ["USERNAME"]
user = gql(Q, {"l": login})["user"]

rows, seen = [], set()
for r in user["pinnedItems"]["nodes"] + user["repositories"]["nodes"]:
    if not r or r["name"] in seen or r["name"] in SKIP or r["name"] in SERIES:
        continue
    seen.add(r["name"])
    desc = (r["description"] or "").replace("|", "\\|")
    lang = (r["primaryLanguage"] or {}).get("name", "")
    live = f" · [live]({on_site(r['homepageUrl'])})" if r["homepageUrl"] else ""
    stars = f" ⭐{r['stargazerCount']}" if r["stargazerCount"] else ""
    rows.append(f"| [**{r['name']}**]({r['url']}){live} | {desc} | {lang}{stars} | {r['pushedAt'][:10]} |")
    if len(rows) == 6:
        break

today = datetime.now(timezone.utc).strftime("%d %b %Y")
block = ("<!-- PROJECTS:START -->\n| Project | What it is | Language | Updated |\n|---|---|---|---|\n"
         + "\n".join(rows) + f"\n\n<sub>Auto-updated daily by GitHub Actions · last run {today}</sub>\n<!-- PROJECTS:END -->")
# --- sysadmin site series ---
fields = "name description url homepageUrl isEmpty"
sq = "query($l:String!){" + "".join(f'r{i}:repository(owner:$l,name:"{n}"){{{fields}}} ' for i, n in enumerate(SERIES)) + "}"
sd = gql(sq, {"l": login}) or {}
srows = []
for i, name in enumerate(SERIES):
    r = sd.get(f"r{i}") or {}
    live = r and not r.get("isEmpty", True)
    site = on_site(r.get("homepageUrl")) or f"{SITE}{name}/"
    desc = (r.get("description") or "").replace("|", "\\|")
    status = "![](https://img.shields.io/badge/-live-3fb950?style=flat-square)" if live else "![](https://img.shields.io/badge/-coming_soon-30363d?style=flat-square)"
    link = f"[**{name}**]({site})" if live else f"**{name}**"
    srows.append(f"| {i+1} | {link} · [code](https://github.com/{login}/{name}) | {desc if live else ''} | {status} |")
sblock = ("<!-- SERIES:START -->\n| # | Site | What it does | Status |\n|---|---|---|---|\n" + "\n".join(srows)
          + f"\n\n<sub>Status checked daily by GitHub Actions · last run {today}</sub>\n<!-- SERIES:END -->")

readme = open("README.md").read()
readme = re.sub(r"<!-- SERIES:START -->.*?<!-- SERIES:END -->", lambda _: sblock, readme, flags=re.S)
readme = re.sub(r"<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->", lambda _: block, readme, flags=re.S)
open("README.md", "w").write(readme)
print(f"{len(rows)} projects written")

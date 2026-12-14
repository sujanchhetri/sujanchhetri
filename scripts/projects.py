"""Refresh the "Latest projects" block in README.md from GitHub (pinned first, then recently pushed)."""
import json, os, re, urllib.request
from datetime import datetime, timezone

Q = """query($l:String!){user(login:$l){
  pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{...R}}}
  repositories(first:12,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{...R}}}}
fragment R on Repository{name description url homepageUrl stargazerCount pushedAt primaryLanguage{name}}"""
SKIP = {"sujanchhetri", "sujanchhetri.github.io"}

req = urllib.request.Request("https://api.github.com/graphql",
    data=json.dumps({"query": Q, "variables": {"l": os.environ["USERNAME"]}}).encode(),
    headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
user = json.load(urllib.request.urlopen(req))["data"]["user"]

rows, seen = [], set()
for r in user["pinnedItems"]["nodes"] + user["repositories"]["nodes"]:
    if not r or r["name"] in seen or r["name"] in SKIP:
        continue
    seen.add(r["name"])
    desc = (r["description"] or "").replace("|", "\\|")
    lang = (r["primaryLanguage"] or {}).get("name", "")
    live = f" · [live]({r['homepageUrl']})" if r["homepageUrl"] else ""
    stars = f" ⭐{r['stargazerCount']}" if r["stargazerCount"] else ""
    rows.append(f"| [**{r['name']}**]({r['url']}){live} | {desc} | {lang}{stars} | {r['pushedAt'][:10]} |")
    if len(rows) == 6:
        break

today = datetime.now(timezone.utc).strftime("%d %b %Y")
block = ("<!-- PROJECTS:START -->\n| Project | What it is | Language | Updated |\n|---|---|---|---|\n"
         + "\n".join(rows) + f"\n\n<sub>Auto-updated daily by GitHub Actions · last run {today}</sub>\n<!-- PROJECTS:END -->")
readme = open("README.md").read()
readme = re.sub(r"<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->", lambda _: block, readme, flags=re.S)
open("README.md", "w").write(readme)
print(f"{len(rows)} projects written")

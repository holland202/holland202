"""Render profile-only SVGs from public commit tips and a pinned K10 record."""
import argparse
import json
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/observatory.json"
PROJECTS = [
    ("principia-artificialis", "Principia Artificialis", "Research program"),
    ("skn-v1-", "SKN-V1", "Swarm simulation"),
    ("sovereign-veritas", "Sovereign Veritas", "Authorization"),
    ("sovereign-memory-layer", "Memory Layer", "Offline memory"),
    ("veritas-science", "Veritas Science", "Scientific validation"),
    ("veritas-holo", "Veritas Holo", "Geometric reasoning"),
]
K10 = "ecd8a9590c4000159354bbc65aad72dd5baeb67d"
GREEN = "#34d399"
CYAN = "#67e8f9"
MUTED = "#a9bacb"
WHITE = "#e6edf3"

def validate(rows):
    if not isinstance(rows, list) or len(rows) != len(PROJECTS):
        raise ValueError("Wrong project count")
    for row, (name, _, _) in zip(rows, PROJECTS):
        if not isinstance(row, dict) or set(row) != {"repo", "sha"} or row["repo"] != name:
            raise ValueError("Unexpected repository")
        if not isinstance(row["sha"], str) or not re.fullmatch(r"[0-9a-f]{40}", row["sha"]):
            raise ValueError("Invalid commit SHA")
    return rows

def refresh(rows, opener=urllib.request.urlopen):
    validate(rows)
    result = []
    for row in rows:
        name = row["repo"]
        url = f"https://api.github.com/repos/holland202/{name}"
        headers = {"User-Agent": "holland202-observatory", "Accept": "application/vnd.github+json"}
        with opener(urllib.request.Request(url, headers=headers), timeout=15) as response:
            repo = json.load(response)
        if repo.get("private") is not False or repo.get("full_name") != f"holland202/{name}":
            raise ValueError("Not the expected public repository")
        with opener(urllib.request.Request(url + "/branches/main", headers=headers), timeout=15) as response:
            branch = json.load(response)
        if branch.get("name") != "main":
            raise ValueError("Not main")
        result.append({"repo": name, "sha": branch["commit"]["sha"]})
    return validate(result)

def txt(x, y, value, size=18, color=WHITE, weight=400, anchor="start"):
    return f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(value))}</text>'

def rect(x, y, w, h, fill="#121d29", stroke="#263c4a", rx=10):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}"/>'

def line(x1,y1,x2,y2,color="#36556a",width=1,dash=""):
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" stroke-dasharray="{dash or "none"}"/>'

def svg(title, desc, height, content):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="{height}" viewBox="0 0 640 {height}" role="img" aria-labelledby="title desc">'
            f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>'
            + rect(1,1,638,height-2,"#0d1117","#344252",16)
            + '<g font-family="system-ui, sans-serif">' + content + '</g></svg>\n')

def heading(tag,title,subtitle):
    return txt(24,31,tag,13,GREEN,700)+txt(24,64,title,29,WHITE,700)+txt(24,88,subtitle,14,MUTED)

def swarm(animated):
    content = heading("OBSERVATORY / SWARM","Eight searchers","Illustrative search paths • not an experimental replay")
    content += rect(24,110,592,280,"#0b1721","#244657")
    for x in range(44,617,24):
        content += line(x,110,x,390,"#193443")
    for y in range(126,390,24):
        content += line(24,y,616,y,"#193443")
    # Eight unique, deterministic paths; intentionally illustrative, not measured trajectories.
    paths=[[(62,145),(146,145),(146,215),(260,215)],
           [(215,140),(215,190),(310,190),(310,240)],
           [(390,140),(390,185),(350,185),(350,228)],
           [(568,146),(480,146),(480,230),(386,230)],
           [(570,350),(510,350),(510,280),(386,280)],
           [(400,360),(400,315),(350,315),(350,272)],
           [(210,360),(210,307),(290,307),(290,272)],
           [(64,350),(130,350),(130,275),(254,275)]]
    colors=[GREEN,CYAN,"#a78bfa","#fbbf24",GREEN,CYAN,"#a78bfa","#fbbf24"]
    for x,y in [(106,190),(260,160),(535,205),(460,315),(175,345),(88,280),(350,365),(580,260)]:
        content += f'<path d="M{x} {y-5} l5 5 -5 5 -5 -5z" fill="#fbbf24" opacity=".8"/>'
    for i,(points,color) in enumerate(zip(paths,colors),1):
        p=" ".join(f"{x},{y}" for x,y in points)
        x,y=points[0]
        content += f'<polyline points="{p}" fill="none" stroke="{color}" opacity=".65" stroke-width="2" stroke-dasharray="4 5"/>'
        content += f'<g class="agent" transform="translate({x} {y})"><circle r="13" fill="#101e2a" stroke="{color}" stroke-width="2"/>'+txt(0,4,str(i),11,color,700,"middle")
        if animated:
            # Relative path starts at origin; indefinite motion with a pause and return.
            rel=";".join(f"{px-x} {py-y}" for px,py in points + points[-2::-1])
            content += f'<animateTransform attributeName="transform" type="translate" additive="sum" values="{rel}" dur="{8+i%3}s" repeatCount="indefinite"/>'
        content += '</g>'
    content += rect(274,234,92,37,"#153327",GREEN,8)+txt(320,257,"SHARED MAP",12,GREEN,700,"middle")
    content += txt(25,417,"● Searcher     ◇ Example target     - - Illustrative search path",14,MUTED)
    content += txt(25,440,"Concept diagram; no hardware, target count or performance claim.",13,MUTED)
    return svg("Eight-searcher swarm","Eight numbered animated or static illustrative agents and sample target locations. Not a measured trajectory.",458,content)

def dashboard():
    c=heading("OBSERVATORY / EVIDENCE","When messages disappear","SKN K10 • 28 Dec 2026 • simulation only, self-tested")
    c+=txt(24,123,"Communication gain retained at 50% message loss",17,WHITE,600)
    for y,label,value,color in [(140,"Repeat until confirmed (ACK)",98,GREEN),(208,"Say each fact once",38,CYAN)]:
        c+=txt(24,y+17,label,16,WHITE,600)
        c+=rect(24,y+27,592,17,"#263645","none",5)
        c+=rect(24,y+27,592*value/100,17,color,"none",5)
        c+=txt(616,y+17,f"{value}%",19,color,700,"end")
    c+=rect(24,280,287,82)+rect(329,280,287,82)
    c+=txt(40,307,"40.50 / 80",25,GREEN,700)+txt(40,335,"Mean targets found with ACK",14,MUTED)
    c+=txt(345,307,"5 of 6",25,CYAN,700)+txt(345,335,"Predictions held; P3 refuted",14,MUTED)
    c+=txt(24,390,"Trade-off: at 80% loss ACK sent ~16× as many facts",16,"#fbbf24",600)
    c+=txt(24,411,"as ACK without loss. No radio, bandwidth or energy validation.",14,MUTED)
    c+=txt(24,438,"Gain = improvement over silence, relative to zero-loss gain.",13,MUTED)
    return svg("SKN K10 reported results","K10 recorded 98% and 38% communication gain retained at half message loss; 40.50 of 80 targets with ACK; 5 of 6 predictions held. P3 refuted. Self-tested simulation.",457,c)

def network(rows):
    validate(rows)
    c=heading("OBSERVATORY / PUBLIC NETWORK","Research constellation","Selected public repositories • links represent shared ownership")
    center=(320,302)
    positions=[(170,142),(470,142),(170,230),(470,230),(170,384),(470,384)]
    for x,y in positions:
        edge = x+136 if x<320 else x-136
        c+=line(edge,y,320,y,"#34586a",2)+line(320,y,320,center[1],"#34586a",2)
    for (x,y),(_,label,role),row in zip(positions,PROJECTS,rows):
        c+=rect(x-136,y-39,272,79)
        c+=txt(x,y-12,label,17,WHITE,700,"middle")
        c+=txt(x,y+7,role,13,MUTED,400,"middle")
        c+=txt(x,y+26,row["sha"][:12],14,CYAN,600,"middle")
    c+=rect(245,282,150,40,"#153327",GREEN,20)+txt(320,307,"holland202",18,GREEN,700,"middle")
    c+=txt(24,451,"12-character public main-branch tips • full hashes in data file",14,MUTED)
    c+=txt(24,473,"Not a dependency graph or a count of verified research.",14,MUTED)
    return svg("Public repository constellation","Six selected public repositories under holland202, with their main branch tip hashes.",492,c)

def architecture():
    c=heading("OBSERVATORY / COLLABORATION","Research under human direction","Conceptual roles • not an automated assurance guarantee")
    c+=rect(170,113,300,62,"#153327",GREEN)+txt(320,139,"Chad Holland",22,GREEN,700,"middle")+txt(320,159,"Scope, decisions and responsibility",14,MUTED,400,"middle")
    c+=line(320,175,320,190)+line(120,190,520,190)
    for x,label,role in [(120,"ChatGPT","Build / rerun / audit"),(320,"Claude / Duet","Design / challenge / test"),(520,"Copilot","Code review / checks")]:
        c+=line(x,190,x,208)+rect(x-94,208,188,68)+txt(x,237,label,18,WHITE,700,"middle")+txt(x,258,role,12,MUTED,400,"middle")+line(x,276,x,293)
    c+=line(120,293,520,293)+line(320,293,320,310)
    c+=rect(170,310,300,68,"#112d38",CYAN)+txt(320,338,"Public research records",20,CYAN,700,"middle")+txt(320,359,"Predictions • code • controls • results",14,MUTED,400,"middle")
    c+=txt(24,409,"AI review is not independent validation. Failures remain visible.",15,MUTED)
    return svg("AI collaboration architecture","Chad directs AI collaborators; roles are illustrative; public research records include failures and are not independent validation.",430,c)

def outputs(rows):
    return {"observatory-swarm.svg":swarm(True),"observatory-swarm-static.svg":swarm(False),
            "observatory-evidence.svg":dashboard(),"observatory-network.svg":network(rows),
            "observatory-collaboration.svg":architecture()}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["render","check","refresh"])
    args=parser.parse_args()
    rows=validate(json.loads(DATA.read_text()))
    if args.mode=="refresh":
        rows=refresh(rows)
    files={ROOT/"assets"/name:value for name,value in outputs(rows).items()}
    files[DATA]=json.dumps(rows,indent=2)+"\n"
    if args.mode=="check":
        for path,value in files.items():
            if path.read_text()!=value:
                raise SystemExit(f"Stale generated file: {path}")
    else:
        for path,value in files.items():
            path.write_text(value)

if __name__=="__main__":
    main()

"""Refresh the write-ups count and the latest write-ups table in README.md.

Reads the write-ups from a local checkout of theOnlyErroX-404/cve-writeups
(path given as the first argument). Each write-up lives in 2026/<slug>/README.md
(or another year folder) and starts with a <!-- meta ... --> block, where
"published:" is the day the write-up went live on the site.
"""
import pathlib
import re
import sys
from datetime import date

SITE = "https://theonlyerrox-404.github.io/cve-writeups"
LATEST = 10
CVE = re.compile(r"^CVE-\d{4}-\d{4,}$", re.I)

def meta(text):
    m = re.search(r"<!--\s*meta(.*?)-->", text, re.S)
    out = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                out[k.strip()] = v.strip()
    return out

def title(slug, m):
    if slug.upper().startswith("CVE-"):
        return f"{slug}: {m.get('product', '')}".rstrip(": ")
    return m.get("issue", slug).split(";")[0].strip()

def main():
    repo = pathlib.Path(sys.argv[1])
    items = []
    for f in repo.glob("[0-9][0-9][0-9][0-9]/*/README.md"):
        m = meta(f.read_text(encoding="utf-8"))
        pub = m.get("published")
        if not pub:
            continue
        slug, year = f.parent.name, f.parent.parent.name
        sort_id = slug if CVE.match(slug) else m.get("id", slug)
        items.append((pub, slug, year, title(slug, m), sort_id, m.get("reported", "")))
    # Same order as the site: the day it went live, then the date of its subject
    # (both newest first), then id descending, then folder.
    items.sort(key=lambda x: f"{x[2]}/{x[1]}")
    items.sort(key=lambda x: x[4], reverse=True)
    items.sort(key=lambda x: (x[0], x[5]), reverse=True)

    rows = ["| **Write-up** | **Published** |", "|---|---|"]
    for pub, slug, year, t, *_ in items[:LATEST]:
        d = date.fromisoformat(pub)
        t = t.replace("|", "\\|")
        rows.append(f"| [{t}]({SITE}/{year}/{slug}/) | {d.day} {d:%b %Y} |")

    readme = pathlib.Path("README.md")
    s = readme.read_text(encoding="utf-8")
    s = re.sub(r"<!--count-->.*?<!--/count-->", f"<!--count-->{len(items)}<!--/count-->", s)
    s = re.sub(r"<!--writeups:start-->.*?<!--writeups:end-->",
               "<!--writeups:start-->\n" + "\n".join(rows) + "\n<!--writeups:end-->", s, flags=re.S)
    readme.write_text(s, encoding="utf-8")

if __name__ == "__main__":
    main()

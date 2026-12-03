#!/usr/bin/env python3
"""Regenerate the "开源贡献" section of README.md from merged PRs
authored by USER into repositories they do not own.

Replaces the text between CONTRIB:START and CONTRIB:END markers.
Requires GITHUB_TOKEN (or GH_TOKEN) in the environment.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

USER = "rwjxrj"
START = "<!-- CONTRIB:START -->"
END = "<!-- CONTRIB:END -->"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def api(url):
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "contrib-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def collect():
    """Return {repo_full_name: [(pr_number, pr_url), ...]} for merged PRs."""
    query = f"is:pr is:merged author:{USER} -user:{USER}"
    repos = {}
    page = 1
    while True:
        url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
            {"q": query, "per_page": 100, "page": page}
        )
        data = api(url)
        items = data.get("items", [])
        for it in items:
            repo = it["repository_url"].split("/repos/", 1)[1]
            if repo.split("/", 1)[0].lower() == USER.lower():
                continue
            repos.setdefault(repo, []).append((it["number"], it["html_url"]))
        if page * 100 >= data.get("total_count", 0) or not items:
            break
        page += 1
    return repos


def render(repos):
    if not repos:
        return f"{START}\n> 目前还没有合并进他人仓库的 PR。\n{END}"
    rows = sorted(repos.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    lines = [
        START,
        "> 我被合并进他人仓库的 PR(自动统计,每日更新):",
        "",
        "| 项目 | 已合并 PR |",
        "| :-- | :-- |",
    ]
    for repo, prs in rows:
        links = "、".join(f"[#{n}]({u})" for n, u in sorted(prs))
        lines.append(f"| [{repo}](https://github.com/{repo}) | {len(prs)}({links}) |")
    lines.append(END)
    return "\n".join(lines)


def main():
    with open("README.md", encoding="utf-8") as f:
        content = f.read()
    if START not in content or END not in content:
        print("markers not found in README.md", file=sys.stderr)
        sys.exit(1)
    block = render(collect())
    new = re.sub(
        re.escape(START) + r".*?" + re.escape(END), block, content, flags=re.S
    )
    if new != content:
        with open("README.md", "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
        print("README updated")
    else:
        print("no change")


if __name__ == "__main__":
    main()

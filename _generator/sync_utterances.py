#!/usr/bin/env python3
"""拉取 utterances 评论数与正文，写入 github-comments.json。

本地：  python build/sync_utterances.py
CI：    python _generator/sync_utterances.py

utterances 以 issue-term=pathname 关联页面，每个评论页对应一个带 comment
标签的 Issue；Issue 正文含 /jctj2027/<slug>-pl.html，Issue 评论即真实用户评论。
只依赖标准库；Token 取 GITHUB_TOKEN / GH_TOKEN。
"""
import json
import os
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = os.environ.get("GITHUB_REPOSITORY", "jichangtuijian2027/jichangtuijian2027.github.io")
API = "https://api.github.com"
SLUG_RE = re.compile(r"jctj2027(?:/|%2[fF])([a-z0-9]+)-pl")
DATA_FILE = Path(__file__).resolve().parent / "github-comments.json"


def github_get(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "utterances-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_issues():
    issues, page = [], 1
    while True:
        batch = github_get(
            f"{API}/repos/{REPO}/issues?state=all&labels=comment"
            f"&per_page=100&page={page}"
        )
        if not batch:
            break
        issues.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return issues


def list_comments(number):
    rows, page = [], 1
    while True:
        batch = github_get(
            f"{API}/repos/{REPO}/issues/{number}/comments?per_page=100&page={page}"
        )
        if not batch:
            break
        rows.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return rows


def parse_time(iso):
    if not iso:
        return ""
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return iso


def main():
    pages = {}
    for issue in list_issues():
        if "pull_request" in issue:
            continue
        haystack = (issue.get("body") or "") + "\n" + (issue.get("title") or "")
        m = SLUG_RE.search(haystack)
        if not m:
            continue
        slug = m.group(1)
        item = pages.setdefault(slug, {"count": 0, "issues": [], "comments": []})
        item["issues"].append({
            "number": issue["number"],
            "url": issue["html_url"],
        })
        for c in list_comments(issue["number"]):
            user = (c.get("user") or {}).get("login", "github-user")
            item["comments"].append({
                "id": c["id"],
                "user": user,
                "time": parse_time(c.get("created_at")),
                "text": c.get("body") or "",
                "url": c.get("html_url", issue["html_url"]),
            })
        item["comments"].sort(key=lambda x: x["time"])
        item["count"] = len(item["comments"])

    pages = {slug: pages[slug] for slug in sorted(pages)}
    total = sum(v["count"] for v in pages.values())

    # 内容无变化时不重写，避免 updated 时间戳触发空提交
    if DATA_FILE.exists():
        try:
            old = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if old.get("pages") == pages:
                print(f"unchanged: {len(pages)} pages, {total} comments")
                return
        except (json.JSONDecodeError, OSError):
            pass

    data = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": REPO,
        "pages": pages,
    }
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"synced {len(pages)} pages, {total} comments -> {DATA_FILE}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"sync failed: {exc}", file=sys.stderr)
        sys.exit(1)

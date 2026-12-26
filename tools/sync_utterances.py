#!/usr/bin/env python3
"""统计 utterances 真实评论数，写入 comments-count.json。

本地运行：
    python build/sync_utterances.py
GitHub Actions：
    python tools/sync_utterances.py   # 由 build.py 拷贝进发布仓库

只依赖标准库。Token 取 GITHUB_TOKEN / GH_TOKEN；没有也能查公开仓库（限流较低）。
utterances 用 issue-term=pathname，每个评论页对应一个带 comment 标签的 Issue，
Issue 正文里含 /jctj2027/<slug>-pl.html，issue.comments 即真实评论条数。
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


def out_path() -> Path:
    here = Path(__file__).resolve().parent
    if here.name == "tools":  # CI：发布仓库根/tools/脚本
        return here.parent / "comments-count.json"
    return here.parent / "site" / "comments-count.json"


def github_get(url: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "comment-count-sync",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_comment_issues():
    issues = []
    page = 1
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


def main():
    counts = {}
    for issue in list_comment_issues():
        if "pull_request" in issue:
            continue
        body = issue.get("body") or ""
        m = SLUG_RE.search(body) or SLUG_RE.search(issue.get("title") or "")
        if not m:
            continue
        slug = m.group(1)
        item = counts.setdefault(slug, {"count": 0, "issues": []})
        item["count"] += int(issue.get("comments", 0))
        item["issues"].append({
            "number": issue["number"],
            "comments": int(issue.get("comments", 0)),
            "url": issue["html_url"],
        })

    comments = {slug: {"count": v["count"], "issues": v["issues"]}
                for slug, v in sorted(counts.items())}
    target = out_path()

    # 计数没变化时不重写文件，避免 updated 时间戳造成空提交
    if target.exists():
        try:
            old = json.loads(target.read_text(encoding="utf-8"))
            if old.get("comments") == comments:
                total = sum(v["count"] for v in comments.values())
                print(f"unchanged: {len(comments)} pages, {total} comments")
                return
        except (json.JSONDecodeError, OSError):
            pass

    data = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": REPO,
        "comments": comments,
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    total = sum(v["count"] for v in comments.values())
    print(f"synced {len(comments)} pages, {total} comments -> {target}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # 失败时不要覆盖旧 JSON
        print(f"sync failed: {exc}", file=sys.stderr)
        sys.exit(1)

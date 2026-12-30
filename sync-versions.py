#!/usr/bin/env python3
"""从 GitHub API 拉取各应用的最新版本与更新时间，生成 versions.json 静态快照。

用法：python sync-versions.py
可选环境变量 GITHUB_TOKEN 用于提高 API 限额（未设置时匿名 60 次/小时）。
"""
import json
import os
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = "ASlien"
API = "https://api.github.com"
TARGETS = [
    {"id": "gongfen", "repo": "ASlien.github.io", "mode": "path", "path": "pelvic-rhythm/index.html"},
    {"id": "starcheck", "repo": "starCheck", "mode": "release"},
    {"id": "cache-cleaner", "repo": "agent-cache-cleaner", "mode": "release"},
]


def get_json(url):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ASlien-Personal-App-Hub",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def fetch_target(t):
    repo = t["repo"]
    if t["mode"] == "path":
        data = get_json(f"{API}/repos/{OWNER}/{repo}/commits?path={t['path']}&per_page=1")
        if not data:
            raise RuntimeError(f"no commits for {repo}/{t['path']}")
        return {
            "version": "在线",
            "updatedAt": data[0]["commit"]["author"]["date"],
            "releaseUrl": None,
            "source": "commit",
        }
    try:
        data = get_json(f"{API}/repos/{OWNER}/{repo}/releases/latest")
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        data = get_json(f"{API}/repos/{OWNER}/{repo}/releases?per_page=1")
        data = data[0] if data else None
    if data:
        return {
            "version": data.get("tag_name") or data.get("name") or "latest",
            "updatedAt": data.get("published_at") or data.get("created_at"),
            "releaseUrl": data.get("html_url"),
            "source": "release",
        }
    tags = get_json(f"{API}/repos/{OWNER}/{repo}/tags?per_page=1")
    if tags:
        return {
            "version": tags[0]["name"],
            "updatedAt": None,
            "releaseUrl": None,
            "source": "tag",
        }
    return {"version": "latest", "updatedAt": None, "releaseUrl": None, "source": "repo"}


def main():
    apps = {}
    for t in TARGETS:
        try:
            apps[t["id"]] = fetch_target(t)
            print(f"[ok] {t['id']}: {apps[t['id']]['version']} @ {apps[t['id']]['updatedAt']}")
        except Exception as exc:
            print(f"[warn] {t['id']} failed: {exc}")
    out = {
        "syncedAt": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "apps": apps,
    }
    path = Path(__file__).resolve().parent / "versions.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()

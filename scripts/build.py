#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge public BitTorrent tracker lists into deduped, subscribe-ready files.

Reads sources.json, downloads every source, drops blacklisted entries and lines
that are not well-formed tracker URLs, dedupes case-insensitively while keeping
the curated order, then writes:

    best.txt     merged "best" trackers
    all.txt      merged "best" + full lists (always a superset of best.txt)
    best_ip.txt  merged IP-only "best" trackers (helps with poisoned DNS)
    all_ip.txt   every IP-only tracker (always a superset of best_ip.txt)
    stats.json   per-source counts and build timestamp
    README.md    regenerated usage page

Usage:
    python scripts/build.py
"""

from __future__ import annotations

import ipaddress
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "sources.json"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) tracker-list-builder/1.0"
SCHEMES = {"http", "https", "udp", "ws", "wss"}
URL_RE = re.compile(r"^(?:https?|udp|wss?)://[^\s/?#]+(?:/[^\s]*)?$", re.I)
CST = timezone(timedelta(hours=8), "Asia/Shanghai")
TIERS = ("best", "all", "best_ip")


def fetch(url: str, attempts: int = 3, timeout: int = 45) -> str:
    """Download a text resource, retrying a few times before giving up."""
    last = None
    for i in range(attempts):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": UA, "Accept": "text/plain, */*"}
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8-sig", "replace")
        except Exception as exc:  # noqa: BLE001 - recorded and retried
            last = exc
            if i + 1 < attempts:
                time.sleep(2 * (i + 1))
    raise RuntimeError("download failed: " + str(last))


def parse(text: str) -> list[str]:
    """Return every well-formed tracker URL in a text block, in file order."""
    out = []
    for raw in text.splitlines():
        line = raw.strip().strip('"').strip("'")
        if not line or line[0] in "#;!":
            continue
        if not URL_RE.match(line):
            continue
        try:
            parts = urlsplit(line)
        except ValueError:
            continue
        if parts.scheme.lower() not in SCHEMES or not parts.netloc:
            continue
        out.append(line)
    return out


def key_of(url: str) -> str:
    return url.casefold().rstrip("/")


def is_ip_host(url: str) -> bool:
    host = urlsplit(url).hostname or ""
    try:
        ipaddress.ip_address(host)
        return True
    except ValueError:
        return False


def write_list(path: Path, items: list[str]) -> None:
    path.write_text(
        "\n".join(items) + ("\n" if items else ""), encoding="utf-8", newline="\n"
    )


def build_readme(cfg: dict, counts: dict, sources: list[dict], stamp: str) -> str:
    repo = cfg["repo"]
    branch = cfg.get("branch", "main")
    raw = "https://raw.githubusercontent.com/" + repo + "/" + branch
    cdn = "https://cdn.jsdelivr.net/gh/" + repo + "@" + branch

    rows = [
        ("best.txt", "精选合并，日常用这个", counts["best"]),
        ("best_ip.txt", "精选里的纯 IP 条目（DNS 被污染时用）", counts["best_ip"]),
        ("all.txt", "全量合并", counts["all"]),
        ("all_ip.txt", "全部纯 IP 条目（含 best_ip）", counts["all_ip"]),
    ]
    table = ["| 文件 | 说明 | 条数 | GitHub Raw | jsDelivr |", "| --- | --- | ---: | --- | --- |"]
    for name, desc, n in rows:
        table.append(
            "| " + name + " | " + desc + " | " + str(n) + " | " + raw + "/" + name
            + " | " + cdn + "/" + name + " |"
        )

    src_rows = ["| 来源 | 链接 | 用途 |", "| --- | --- | --- |"]
    for s in sources:
        if "best" in s["tiers"]:
            mark = "精选 + 全量"
        elif "best_ip" in s["tiers"]:
            mark = "IP 精选"
        else:
            mark = "全量"
        state = str(s["fetched"]) + " 条" if s["ok"] else "拉取失败"
        src_rows.append("| " + s["name"] + " | " + s["url"] + " | " + mark + " · " + state + " |")

    return "\n".join(
        [
            "# Tracker Lists",
            "",
            "> 本文件由 scripts/build.py 自动生成，请勿直接修改。",
            "",
            "把 XIU2、ngosang、animeTrackerList、newTrackon 的精选与全量 Tracker 列表合并、去重后的订阅源。",
            "GitHub Actions 每天 04:00（Asia/Shanghai）自动重新抓取并提交。",
            "",
            "- 最后更新：" + stamp,
            "- 生成脚本：scripts/build.py（Python 标准库，无第三方依赖）",
            "- 去重规则：忽略大小写与末尾斜杠；剔除 XIU2 黑名单中的条目；只保留 http / https / udp / ws / wss 且带主机名的地址",
            "",
            "## 订阅地址",
            "",
            *table,
            "",
            "## 在 qBittorrent 中使用",
            "",
            "选项 → BitTorrent → 勾选「自动附加 URL 的 trackers 到新的下载」，网址一栏**只填一个**地址：",
            "",
            "    " + cdn + "/best.txt",
            "",
            "- 该设置只对之后新添加的种子生效；已有种子请用 右键 → 编辑 Tracker 或批量添加。",
            "- 国内直连 raw.githubusercontent.com 常常失败，优先用上面的 jsDelivr 地址。",
            "",
            "## 数据来源",
            "",
            *src_rows,
            "",
            "## 说明",
            "",
            "- GitHub Actions 的定时任务可能延迟几分钟到几十分钟，属于正常现象。",
            "- jsDelivr 对分支缓存约 12 小时；构建提交后 workflow 会调用 purge 接口主动刷新。",
            "- 上游列表本身会过期，本项目只做合并与去重，不保证每条 tracker 都可用。",
            "",
        ]
    )


def main() -> int:
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    branch = cfg.get("branch", "main")

    blacklist: set[str] = set()
    for src in cfg.get("blacklist", []):
        try:
            blacklist.update(key_of(u) for u in parse(fetch(src["url"])))
            print("[blacklist] " + src["name"] + ": ok")
        except Exception as exc:  # noqa: BLE001 - blacklist is optional
            print("[blacklist] " + src["name"] + ": skipped (" + str(exc) + ")")

    buckets: dict[str, dict[str, str]] = {t: {} for t in TIERS}
    report: list[dict] = []
    ok_count = 0
    best_total = sum(1 for s in cfg["sources"] if "best" in s["tiers"])
    best_failed = 0

    for src in cfg["sources"]:
        unknown = [t for t in src["tiers"] if t not in buckets]
        if unknown:
            print(
                "[config] " + src["name"] + ": unknown tier(s) " + ", ".join(unknown),
                file=sys.stderr,
            )
            return 1

        entry = {
            "name": src["name"],
            "url": src["url"],
            "tiers": src["tiers"],
            "fetched": 0,
            "ok": False,
        }
        try:
            urls = parse(fetch(src["url"]))
        except Exception as exc:  # noqa: BLE001 - one bad source must not stop the build
            entry["error"] = str(exc)
            if "best" in src["tiers"]:
                best_failed += 1
            print("[source] " + src["name"] + ": FAILED (" + str(exc) + ")")
            report.append(entry)
            continue

        kept = 0
        for url in urls:
            k = key_of(url)
            if k in blacklist:
                continue
            kept += 1
            for tier in src["tiers"]:
                buckets[tier].setdefault(k, url)

        entry.update(fetched=kept, ok=True)
        ok_count += 1
        report.append(entry)
        print("[source] " + src["name"] + ": " + str(len(urls)) + " lines, " + str(kept) + " kept")

    if ok_count == 0:
        print("no source could be downloaded, aborting", file=sys.stderr)
        return 1

    if best_total and best_failed == best_total:
        print("every best-tier source failed, aborting", file=sys.stderr)
        return 1

    best = list(buckets["best"].values())

    # all.txt must stay a superset of best.txt, even if a source forgets to
    # declare the "all" tier.
    merged_all = dict(buckets["best"])
    merged_all.update(buckets["all"])
    allx = list(merged_all.values())

    best_ip = [u for u in buckets["best_ip"].values() if is_ip_host(u)]

    # Same invariant for the IP variants: all_ip.txt contains best_ip.txt.
    merged_ip = {key_of(u): u for u in allx if is_ip_host(u)}
    for u in best_ip:
        merged_ip.setdefault(key_of(u), u)
    all_ip = list(merged_ip.values())

    if not best or not allx:
        print("empty result, aborting", file=sys.stderr)
        return 1

    write_list(ROOT / "best.txt", best)
    write_list(ROOT / "all.txt", allx)
    write_list(ROOT / "best_ip.txt", best_ip)
    write_list(ROOT / "all_ip.txt", all_ip)

    now = datetime.now(CST)
    stamp = now.strftime("%Y-%m-%d %H:%M UTC+8")
    counts = {
        "best": len(best),
        "all": len(allx),
        "best_ip": len(best_ip),
        "all_ip": len(all_ip),
    }

    stats = {
        "generatedAt": now.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "generatedAtUtc": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "branch": branch,
        "counts": counts,
        "sources": report,
    }
    (ROOT / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (ROOT / "README.md").write_text(
        build_readme(cfg, counts, report, stamp), encoding="utf-8", newline="\n"
    )

    for name, n in counts.items():
        print(name + ": " + str(n))
    return 0


if __name__ == "__main__":
    sys.exit(main())

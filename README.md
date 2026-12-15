# Tracker Lists

> 本文件由 scripts/build.py 自动生成，请勿直接修改。

把 XIU2、ngosang、animeTrackerList、newTrackon 的精选与全量 Tracker 列表合并、去重后的订阅源。
GitHub Actions 每天 04:00（Asia/Shanghai）自动重新抓取并提交。

- 最后更新：2026-12-15 22:54 UTC+8
- 生成脚本：scripts/build.py（Python 标准库，无第三方依赖）
- 去重规则：忽略大小写与末尾斜杠；剔除 XIU2 黑名单中的条目；只保留 http / https / udp / ws / wss 且带主机名的地址

## 订阅地址

| 文件 | 说明 | 条数 | GitHub Raw | jsDelivr |
| --- | --- | ---: | --- | --- |
| best.txt | 精选合并，日常用这个 | 114 | https://raw.githubusercontent.com/Sakura-Fubuki76/tracker/main/best.txt | https://cdn.jsdelivr.net/gh/Sakura-Fubuki76/tracker@main/best.txt |
| best_ip.txt | 精选里的纯 IP 条目（DNS 被污染时用） | 21 | https://raw.githubusercontent.com/Sakura-Fubuki76/tracker/main/best_ip.txt | https://cdn.jsdelivr.net/gh/Sakura-Fubuki76/tracker@main/best_ip.txt |
| all.txt | 全量合并 | 1183 | https://raw.githubusercontent.com/Sakura-Fubuki76/tracker/main/all.txt | https://cdn.jsdelivr.net/gh/Sakura-Fubuki76/tracker@main/all.txt |
| all_ip.txt | 全部纯 IP 条目（含 best_ip） | 257 | https://raw.githubusercontent.com/Sakura-Fubuki76/tracker/main/all_ip.txt | https://cdn.jsdelivr.net/gh/Sakura-Fubuki76/tracker@main/all_ip.txt |

## 在 qBittorrent 中使用

选项 → BitTorrent → 勾选「自动附加 URL 的 trackers 到新的下载」，网址一栏**只填一个**地址：

    https://cdn.jsdelivr.net/gh/Sakura-Fubuki76/tracker@main/best.txt

- 该设置只对之后新添加的种子生效；已有种子请用 右键 → 编辑 Tracker 或批量添加。
- 国内直连 raw.githubusercontent.com 常常失败，优先用上面的 jsDelivr 地址。

## 数据来源

| 来源 | 链接 | 用途 |
| --- | --- | --- |
| XIU2 best | https://raw.githubusercontent.com/XIU2/TrackersListCollection/master/best.txt | 精选 + 全量 · 87 条 |
| ngosang best | https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best.txt | 精选 + 全量 · 20 条 |
| animeTrackerList best | https://raw.githubusercontent.com/DeSireFire/animeTrackerList/master/AT_best.txt | 精选 + 全量 · 25 条 |
| ngosang best (IP) | https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best_ip.txt | IP 精选 · 20 条 |
| animeTrackerList best (IP) | https://raw.githubusercontent.com/DeSireFire/animeTrackerList/master/AT_best_ip.txt | IP 精选 · 1 条 |
| newTrackon stable | https://newtrackon.com/api/stable | 精选 + 全量 · 65 条 |
| XIU2 all | https://raw.githubusercontent.com/XIU2/TrackersListCollection/master/all.txt | 全量 · 146 条 |
| ngosang all | https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_all.txt | 全量 · 93 条 |
| animeTrackerList all | https://raw.githubusercontent.com/DeSireFire/animeTrackerList/master/AT_all.txt | 全量 · 1086 条 |

## 说明

- GitHub Actions 的定时任务可能延迟几分钟到几十分钟，属于正常现象。
- jsDelivr 对分支缓存约 12 小时；构建提交后 workflow 会调用 purge 接口主动刷新。
- 上游列表本身会过期，本项目只做合并与去重，不保证每条 tracker 都可用。

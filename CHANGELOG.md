# Changelog

## 1.2.0 — 2026-08-01

- 站点检测模块携带 `yh_sys.headers("bot")` 身份标识（`dctcbot` UA）
- 引入 `yh_sys.py`（本地复制），curl 检测用 `-A` 指定 UA、urllib 检测用请求头
- `install.sh` 部署时同步复制 `yh_sys.py`

## 1.1.2 — 2026-07-11

- 「系统负载」标题栏右侧显示版本号（如 V1.1.2）

## 1.1.1 — 2026-07-11

- Super+D「显示桌面」时面板保持可见（窗口类型 DOCK + 被最小化时自动恢复）

## 1.1.0 — 2026-07-11

- 正式建立语义化版本号（`VERSION` / `version.py`）
- 将托盘版收归 `/d/netfiles/python/dctc-sysmon-panel/` 为**唯一源码**（不再以坚果云为更新源）
- 系统托盘 CPU 全核占用指示器（底部绿条填充、a/b 双图标刷新）
- 设置窗口与启动日志显示版本号
- Mint：`start.sh` / 设置桌面项固定使用 `/usr/bin/python3`，避免 venv 无 `gi`

## 1.0.0 — 2026-06-30

- 悬浮面板初版：CPU/内存/硬盘/网络/显卡/站点/Top5/杂项/时钟

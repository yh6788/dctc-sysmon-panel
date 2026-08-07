# DCTC 系统监控面板

**当前版本：1.2.0**（见 `VERSION`）

Linux 桌面右侧悬浮系统监控面板（GTK3 + Cairo），适用于 Cinnamon / GNOME 等桌面环境。  
安装后常驻于 `~/.config/sysmon-panel/`，支持开机自启与系统托盘 CPU 指示器。

> **Mint 专机注意**：若 PATH 含 `/d/netfiles/python/.venv/bin`，`python3` 会指向 venv 且无 `gi` 模块。`start.sh` 与设置桌面项已固定用 `/usr/bin/python3`。

## 功能概览

### 悬浮面板

| 区块 | 内容 |
|------|------|
| **系统负载** | 全核 CPU 占用、温度、1/5/15 分钟负载、历史波浪图 |
| **内存** | 占用率与进度条 |
| **硬盘** | 系统盘 + Swap |
| **网络** | IP、上传/下载速度 |
| **显卡** | Intel 核显频率（可按机器路径调整 `sysmon.py` 内常量） |
| **站点检测** | curl → HTTP → ping，支持按站点配置代理；请求携带 `dctcbot` UA（`yh_sys.headers("bot")`） |
| **进程 Top5** | 实时 CPU 占用进程排行（单核 Irix %，同 `top` 默认） |
| **杂项** | 电池、WiFi 信号强度 |
| **时钟** | 日期与时间 |

### 系统托盘图标

任务栏右下角（系统托盘）显示 **CPU 全核占用** 指示器：

- **底部绿色填充**：高度随 CPU 占用率从 0% 升至 100% 变化
- **居中数字**：当前占用百分比；占用 ≥ 40% 时数字为白色，否则为深色
- **悬停提示**：`CPU 全核 xx%`
- **右键菜单**：显示/隐藏面板、打开设置、退出

刷新间隔与主面板 `refresh_seconds` 一致（默认 2 秒）。

> **说明**：托盘使用**全核总占用**（与面板「占用」相同算法），不是 Top5 的**单核 Irix %**。  
> 例如 4 核机器上仅 1 核跑满：托盘约 25%，Top5 中该进程可显示 ~100%。

## 依赖

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 curl iproute2 network-manager python3-cairo
```

| 包 | 用途 |
|----|------|
| `python3-gi` / `gir1.2-gtk-3.0` | GTK3 界面 |
| `gir1.2-ayatanaappindicator3-0.1` | Cinnamon 系统托盘 |
| `python3-cairo` | 托盘图标动态绘制 |
| `curl` / `iproute2` | 站点检测、网络信息 |
| `network-manager` | WiFi 信号（`nmcli`） |

## 安装

```bash
cd dctc-sysmon-panel
chmod +x install.sh start.sh
./install.sh
```

安装脚本会：

1. 复制程序到 `~/.config/sysmon-panel/`
2. 首次运行从 `config.json.example` 生成 `config.json`（已有配置则保留）
3. 写入开机自启与「DCTC系统监控设置」菜单项
4. 启动面板

源码目录与安装目录关系：

```
/d/netfiles/python/dctc-sysmon-panel/     ← 唯一源码（各机经 netfiles 更新）
~/.config/sysmon-panel/                   ← 实际运行（install.sh 同步）
```

修改源码后需重新执行 `./install.sh` 才会生效。查看版本：`cat VERSION` 或打开设置窗口标题。

> **勿再从坚果云改本项目。** 坚果云侧旧副本仅作迁移过渡，将来坚果云只作手机轻量上传渠道。

## 使用

| 操作 | 命令 / 方式 |
|------|-------------|
| 启动 / 重启 | `~/.config/sysmon-panel/start.sh` |
| 打开设置 | `/usr/bin/python3 ~/.config/sysmon-panel/settings.py` |
| 应用菜单 | 搜索 **DCTC系统监控设置** |
| 托盘 | 左键悬停看占用；右键打开菜单 |
| 开机自启 | `~/.config/autostart/sysmon-panel.desktop` |
| 版本号 | `cat ~/.config/sysmon-panel/VERSION` |

## 配置说明

配置文件：`~/.config/sysmon-panel/config.json`  
也可在设置界面修改，**保存后自动重启面板**。

### 面板与刷新

| 项 | 默认 | 说明 |
|----|------|------|
| `title` | 系统监控 | 面板标题 |
| `panel_width` | 300 | 面板宽度（px） |
| `panel_x` | -1 | 横坐标；-1 表示自动靠右 |
| `panel_y` | 60 | 纵坐标 |
| `refresh_seconds` | 2 | 主面板刷新（CPU、内存、网络、托盘等） |
| `disk_refresh_seconds` | 30 | 硬盘 / Swap 刷新 |
| `graph_samples` | 60 | CPU 波浪图采样点数 |

### 网络与站点

| 项 | 默认 | 说明 |
|----|------|------|
| `net_interface` | wlp4s0 | 网卡名（`ip link` 查看） |
| `ping_interval_seconds` | 60 | 站点检测间隔 |
| `ping_hosts` | 见 example | 站点列表 |
| `ping_proxies` | 见 example | 站点代理，如 `google.com=127.0.0.1:7890` |

### 显示开关

| 项 | 默认 | 说明 |
|----|------|------|
| `show_cpu` | true | 系统负载 + 波浪图 |
| `show_mem` | true | 内存 |
| `show_disk` | true | 硬盘 |
| `show_net` | true | 网络 |
| `show_gpu` | true | 显卡 |
| `show_ping` | true | 站点检测 |
| `show_top5` | true | 进程 Top5 |
| `show_misc` | true | 电池 + 无线 |
| `show_clock` | true | 时钟 |
| `show_tray` | true | 系统托盘 CPU 图标 |

### 其他

| 项 | 默认 | 说明 |
|----|------|------|
| `top5_count` | 5 | Top 进程数量 |
| `disk_root_path` | / | 系统盘路径 |

## CPU 占用算法

| 位置 | 方法 | 含义 |
|------|------|------|
| 面板「占用」 | `/proc/stat` 汇总行 | 全核 0–100%，100% = 所有逻辑 CPU 满载 |
| 托盘图标 | 同上（独立采样） | 与面板一致的全核占用 |
| Top5 进程 | `/proc/[pid]/stat` | 单核 Irix %，单线程跑满一核 ≈ 100% |

## 文件结构

```
dctc-sysmon-panel/
├── VERSION              # 语义化版本号（权威来源）
├── version.py           # 程序读取版本
├── yh_sys.py            # 公共工具（站点检测 UA 身份标识）
├── sysmon.py            # 主面板 + 托盘图标
├── settings.py          # 图形设置（标题栏显示版本）
├── config.py            # 配置读写
├── init_config.py       # 首次配置初始化
├── start.sh             # 后台启动（固定 /usr/bin/python3）
├── install.sh           # 安装到 ~/.config/sysmon-panel
├── config.json.example  # 配置模板
├── CHANGELOG.md         # 版本变更
├── desktop/             # .desktop 模板
└── README.md

~/.config/sysmon-panel/          # 安装后
├── config.json
├── sysmon.py / settings.py / …
├── sysmon.pid / sysmon.log
└── tray-icons/                  # 托盘 PNG（运行时自动生成）
    ├── cpu-tray-a.png
    └── cpu-tray-b.png
```

托盘图标采用 **a/b 双文件交替写入**，避免 Cinnamon / Ayatana 缓存同名 PNG 导致图标不刷新。

## 故障排查

### 托盘图标不显示

- 确认已安装 `gir1.2-ayatanaappindicator3-0.1`
- Cinnamon 托盘设置中允许显示应用指示器
- 配置中 `show_tray` 为 `true`

### 悬停显示 40% 但图标全白、绿条不变化

- 多为托盘缓存旧图标；重启：`~/.config/sysmon-panel/start.sh`
- 确认已安装最新版（重新 `./install.sh`）

### 修改源码后不生效

- 运行的是 `~/.config/sysmon-panel/`，不是源码目录；需重新 `install.sh`

### 查看日志

```bash
tail -f ~/.config/sysmon-panel/sysmon.log
```

## 卸载

```bash
kill "$(cat ~/.config/sysmon-panel/sysmon.pid)" 2>/dev/null || true
rm -rf ~/.config/sysmon-panel
rm -f ~/.config/autostart/sysmon-panel.desktop
rm -f ~/.local/share/applications/sysmon-settings.desktop
```

## 许可

MIT（可按需修改）

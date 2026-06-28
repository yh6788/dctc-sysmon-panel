# DCTC 系统监控面板

Linux 桌面右侧悬浮系统监控面板（GTK3），适用于 Cinnamon / GNOME 等桌面环境。

## 功能

- **系统负载**：CPU 占用、温度、1/5/15 分钟负载、波浪图
- **内存**：占用率与进度条
- **硬盘**：系统盘 + Swap
- **网络**：IP、上传/下载速度
- **显卡**：Intel 核显频率（可按机器路径调整）
- **站点检测**：curl → HTTP → ping，支持按站点配置代理
- **TOP5**：实时 CPU 占用进程排行
- **杂项**：电池、WiFi 信号强度
- **时钟**

## 依赖

```bash
sudo apt install python3-gi gir1.2-gtk-3.0 curl iproute2 network-manager
```

## 安装

```bash
git clone <你的仓库地址>
cd dctc-sysmon-panel
chmod +x install.sh start.sh
./install.sh
```

首次安装会从 `config.json.example` 生成 `~/.config/sysmon-panel/config.json`。

## 使用

| 操作 | 命令 |
|------|------|
| 启动/重启面板 | `~/.config/sysmon-panel/start.sh` |
| 打开设置 | `python3 ~/.config/sysmon-panel/settings.py` |
| 应用菜单 | 搜索 **DCTC系统监控设置** |

开机自启：`~/.config/autostart/sysmon-panel.desktop`

## 配置说明

配置文件：`~/.config/sysmon-panel/config.json`

| 项 | 说明 |
|----|------|
| `refresh_seconds` | 主面板刷新（CPU、内存、网络、TOP5 等） |
| `disk_refresh_seconds` | 硬盘/Swap 刷新 |
| `ping_interval_seconds` | 站点检测间隔 |
| `ping_hosts` | 站点列表 |
| `ping_proxies` | 站点代理，如 `google.com=127.0.0.1:7890` |
| `net_interface` | 网卡名，如 `wlp4s0` |

也可在设置界面中修改，保存后自动重启面板。

## 文件结构

```
dctc-sysmon-panel/
├── sysmon.py           # 主面板
├── settings.py         # 设置界面
├── config.py           # 配置模块
├── init_config.py      # 初始化配置
├── start.sh            # 启动脚本
├── install.sh          # 安装脚本
├── config.json.example # 配置模板
├── desktop/            # 桌面快捷方式模板
└── README.md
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

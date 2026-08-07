#!/usr/bin/env python3
"""GUI settings for the sysmon desktop panel."""

import os
import subprocess

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from config import CONFIG_PATH, DEFAULT_CONFIG, load_config, save_config
from version import APP_NAME, __version__

SETTINGS_CSS = b"""
.settings-window { padding: 4px; }
.settings-section {
    font-weight: bold;
    color: #2e7d32;
    margin-top: 8px;
}
"""


class SettingsWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title=f"{APP_NAME} · 设置  v{__version__}")
        self.set_default_size(520, 720)
        self.set_border_width(12)
        self.cfg = load_config()
        self._apply_css()
        self._build()
        self.connect("destroy", Gtk.main_quit)

    def _apply_css(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(SETTINGS_CSS)
        self.get_style_context().add_provider(
            provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def _spin(self, val, low, high, step=1):
        sb = Gtk.SpinButton.new_with_range(low, high, step)
        sb.set_value(val)
        return sb

    def _check(self, label, active):
        cb = Gtk.CheckButton(label=label)
        cb.set_active(active)
        return cb

    def _build(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.add(outer)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        outer.pack_start(scroll, True, True, 0)

        grid = Gtk.Grid()
        grid.set_column_spacing(12)
        grid.set_row_spacing(8)
        scroll.add(grid)
        row = 0

        def section(text):
            nonlocal row
            lbl = Gtk.Label(label=text)
            lbl.set_xalign(0)
            lbl.get_style_context().add_class("settings-section")
            grid.attach(lbl, 0, row, 2, 1)
            row += 1

        def add_row(label, widget):
            nonlocal row
            lbl = Gtk.Label(label=label)
            lbl.set_xalign(0)
            grid.attach(lbl, 0, row, 1, 1)
            grid.attach(widget, 1, row, 1, 1)
            row += 1

        section("面板位置")
        self.title_entry = Gtk.Entry()
        self.title_entry.set_text(str(self.cfg.get("title", "系统监控")))
        add_row("面板标题", self.title_entry)

        self.panel_width = self._spin(self.cfg.get("panel_width", 300), 220, 480, 10)
        add_row("面板宽度 (px)", self.panel_width)

        self.panel_x = self._spin(self.cfg.get("panel_x", -1), -1, 3840, 10)
        add_row("X 坐标 (-1=自动靠右)", self.panel_x)

        self.panel_y = self._spin(self.cfg.get("panel_y", 60), 0, 1200, 5)
        add_row("Y 坐标", self.panel_y)

        section("刷新频率")
        self.refresh_seconds = self._spin(self.cfg.get("refresh_seconds", 2), 1, 30, 1)
        add_row("主面板刷新 (秒)", self.refresh_seconds)
        refresh_hint = Gtk.Label(
            label="CPU、内存、网络、显卡、进程 Top5、杂项、时钟等"
        )
        refresh_hint.set_xalign(0)
        refresh_hint.set_line_wrap(True)
        grid.attach(refresh_hint, 1, row, 1, 1)
        row += 1

        self.disk_refresh = self._spin(self.cfg.get("disk_refresh_seconds", 30), 10, 600, 10)
        add_row("硬盘/交换 刷新 (秒)", self.disk_refresh)
        disk_hint = Gtk.Label(label="仅硬盘与交换分区区块")
        disk_hint.set_xalign(0)
        grid.attach(disk_hint, 1, row, 1, 1)
        row += 1

        section("站点连通检测")
        self.ping_interval = self._spin(self.cfg.get("ping_interval_seconds", 60), 15, 3600, 15)
        add_row("检测间隔 (秒)", self.ping_interval)
        ping_hint = Gtk.Label(label="面板「站点」标题与检测周期均使用此值")
        ping_hint.set_xalign(0)
        ping_hint.set_line_wrap(True)
        grid.attach(ping_hint, 1, row, 1, 1)
        row += 1

        self.ping_hosts = Gtk.TextView()
        self.ping_hosts.set_size_request(-1, 60)
        buf = self.ping_hosts.get_buffer()
        buf.set_text("\n".join(self.cfg.get("ping_hosts", [])))
        add_row("站点列表 (每行一个)", self.ping_hosts)

        self.ping_proxies = Gtk.TextView()
        self.ping_proxies.set_size_request(-1, 60)
        proxy_lines = [
            f"{host}={proxy}"
            for host, proxy in self.cfg.get("ping_proxies", {}).items()
        ]
        self.ping_proxies.get_buffer().set_text("\n".join(proxy_lines))
        add_row("站点代理 (可选)", self.ping_proxies)
        proxy_hint = Gtk.Label(
            label="每行：站点=代理地址，如 google.com=127.0.0.1:7890\n未列出的站点直连"
        )
        proxy_hint.set_xalign(0)
        proxy_hint.set_line_wrap(True)
        grid.attach(proxy_hint, 1, row, 1, 1)
        row += 1

        section("网络")
        self.net_if = Gtk.Entry()
        self.net_if.set_text(str(self.cfg.get("net_interface", "wlp4s0")))
        add_row("网卡名称", self.net_if)

        section("显示区块")
        checks_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.checks = {}
        for key, label in [
            ("show_cpu", "系统负载 + 波浪图"),
            ("show_mem", "内存"),
            ("show_disk", "硬盘（系统盘 + 交换分区）"),
            ("show_net", "网络"),
            ("show_gpu", "显卡"),
            ("show_ping", "站点 Ping"),
            ("show_top5", "CPU 进程 Top5（同 top，单核 %）"),
            ("show_misc", "杂项（电池 + 无线）"),
            ("show_clock", "时钟"),
            ("show_tray", "托盘图标（全核 CPU，底部绿条填充）"),
        ]:
            cb = self._check(label, self.cfg.get(key, True))
            self.checks[key] = cb
            checks_box.pack_start(cb, False, False, 0)
        add_row("", checks_box)

        section("高级")
        self.graph_samples = self._spin(self.cfg.get("graph_samples", 60), 20, 120, 10)
        add_row("波浪图采样点数", self.graph_samples)

        self.top5_count = self._spin(self.cfg.get("top5_count", 5), 3, 10, 1)
        add_row("Top 进程数量", self.top5_count)

        hint = Gtk.Label(
            label=(
                f"版本：{__version__}\n"
                f"配置文件：{CONFIG_PATH}\n"
                "保存后将自动重启监控面板。"
            )
        )
        hint.set_xalign(0)
        hint.set_line_wrap(True)
        grid.attach(hint, 0, row, 2, 1)
        row += 1

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        outer.pack_start(btn_box, False, False, 0)

        cancel = Gtk.Button(label="取消")
        cancel.connect("clicked", lambda *_: self.destroy())
        btn_box.pack_start(cancel, False, False, 0)

        save_btn = Gtk.Button(label="保存并应用")
        save_btn.get_style_context().add_class("suggested-action")
        save_btn.connect("clicked", self._on_save)
        btn_box.pack_start(save_btn, False, False, 0)

    def _textview_content(self, view):
        buf = view.get_buffer()
        return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)

    @staticmethod
    def _parse_proxies(text):
        proxies = {}
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            host, proxy = line.split("=", 1)
            host = host.strip()
            proxy = proxy.strip()
            if host and proxy:
                proxies[host] = proxy
        return proxies

    def _on_save(self, *_args):
        hosts = [
            line.strip()
            for line in self._textview_content(self.ping_hosts).splitlines()
            if line.strip()
        ]
        if not hosts:
            hosts = list(DEFAULT_CONFIG["ping_hosts"])

        ping_proxies = self._parse_proxies(self._textview_content(self.ping_proxies))

        new_cfg = dict(self.cfg)
        new_cfg.update(
            {
                "title": self.title_entry.get_text().strip() or "系统监控",
                "panel_width": int(self.panel_width.get_value()),
                "panel_x": int(self.panel_x.get_value()),
                "panel_y": int(self.panel_y.get_value()),
                "refresh_seconds": int(self.refresh_seconds.get_value()),
                "disk_refresh_seconds": int(self.disk_refresh.get_value()),
                "ping_interval_seconds": int(self.ping_interval.get_value()),
                "ping_hosts": hosts,
                "ping_proxies": ping_proxies,
                "net_interface": self.net_if.get_text().strip() or "wlp4s0",
                "graph_samples": int(self.graph_samples.get_value()),
                "top5_count": int(self.top5_count.get_value()),
            }
        )
        for key, cb in self.checks.items():
            new_cfg[key] = cb.get_active()

        save_config(new_cfg)
        start_sh = os.path.join(os.path.dirname(__file__), "start.sh")
        subprocess.Popen(["/bin/bash", start_sh], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.destroy()


def main():
    if not os.environ.get("DISPLAY"):
        os.environ["DISPLAY"] = ":0"
    win = SettingsWindow()
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()

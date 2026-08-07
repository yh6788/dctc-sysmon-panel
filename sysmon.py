#!/usr/bin/env python3
"""Desktop system monitor overlay for Cinnamon (GTK3 + Cairo)."""

import math
import os
import shutil
import subprocess
import threading
import time
import urllib.error
import urllib.request
from collections import deque

import cairo as pycairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk, cairo

from config import load_config, panel_position
from version import APP_NAME, __version__

import yh_sys

GRAPH_H = 46
TOP5_SKIP = {"ps", "ping", "bash", "sh", "sleep", "cat", "grep", "scrot", "python3"}
GPU_FREQ_PATH = "/sys/class/drm/card1-eDP-1/gt_cur_freq_mhz"
GPU_MAX_PATH = "/sys/class/drm/card1-eDP-1/gt_max_freq_mhz"
TEMP_PATHS = [
    "/sys/class/hwmon/hwmon8/temp1_input",
    "/sys/class/thermal/thermal_zone0/temp",
    "/sys/class/hwmon/hwmon7/temp1_input",
]

COLOR_BG = (0.04, 0.06, 0.04, 0.82)
COLOR_GRAPH_FILL = (0.0, 1.0, 0.255, 0.15)
COLOR_GRAPH_LINE = (0.0, 1.0, 0.255, 0.95)

PANEL_CSS = b"""
.sysmon-root { background-color: transparent; }
.sysmon-section {
    background-color: rgba(0, 18, 8, 0.72);
    border: 1px solid rgba(0, 255, 65, 0.4);
    border-radius: 5px;
    padding: 0;
    margin-bottom: 1px;
}
.sysmon-section-clock {
    background-color: rgba(0, 22, 10, 0.78);
    border: 1px solid rgba(0, 255, 65, 0.5);
    border-radius: 5px;
    padding: 0;
}
.sysmon-header-bar {
    background-color: rgba(0, 255, 65, 0.1);
    border-bottom: 1px solid rgba(0, 255, 65, 0.25);
    padding: 2px 8px;
}
.sysmon-body { padding: 4px 8px 5px 8px; }
.sysmon-body-clock { padding: 2px 8px 3px 8px; }
.sysmon-title {
    font-family: Monospace, monospace;
    font-size: 11px;
    font-weight: bold;
    color: #00ff41;
}
.sysmon-version {
    font-family: Monospace, monospace;
    font-size: 10px;
    font-weight: bold;
    color: rgba(0, 255, 65, 0.55);
}
.sysmon-value {
    font-family: Monospace, monospace;
    font-size: 11px;
    color: #99ffaa;
}
.sysmon-value-big {
    font-family: Monospace, monospace;
    font-size: 14px;
    font-weight: bold;
    color: #00ff41;
}
.sysmon-emphasis {
    font-family: Monospace, monospace;
    font-size: 13px;
    font-weight: bold;
    color: #99ffaa;
}
.sysmon-value-lg {
    font-family: Monospace, monospace;
    font-size: 15px;
    font-weight: bold;
    color: #99ffaa;
}
.sysmon-graph-bg {
    background-color: rgba(0, 0, 0, 0.35);
    border: 1px solid rgba(0, 255, 65, 0.18);
    border-radius: 3px;
}
.sysmon-top-row {
    font-family: Monospace, monospace;
    font-size: 12px;
    color: #99ffaa;
}
.sysmon-clock-time {
    font-family: Monospace, monospace;
    font-size: 32px;
    font-weight: bold;
    color: #00ff41;
}
.sysmon-clock-date {
    font-family: Monospace, monospace;
    font-size: 15px;
    color: #99ffaa;
}
progressbar.sysmon-bar trough {
    min-height: 5px;
    background-color: rgba(0, 40, 16, 0.7);
    border-radius: 3px;
}
progressbar.sysmon-bar progress {
    min-height: 5px;
    background-color: #00ff41;
    border-radius: 3px;
}
"""


def read_int(path, default=0):
    try:
        with open(path, encoding="utf-8") as fh:
            return int(fh.read().strip())
    except OSError:
        return default


def format_size(amount_bytes):
    if amount_bytes >= 1024 ** 3:
        return f"{amount_bytes / (1024 ** 3):.1f} GB"
    if amount_bytes >= 1024 ** 2:
        return f"{amount_bytes / (1024 ** 2):.0f} MB"
    return f"{amount_bytes / 1024:.0f} KB"


def format_bytes_per_sec(bps):
    if bps < 1024:
        return f"{bps:.0f} B/s"
    if bps < 1024 * 1024:
        return f"{bps / 1024:.1f} KB/s"
    return f"{bps / (1024 * 1024):.1f} MB/s"


def ping_section_title(interval_sec):
    return f"站点（每{int(interval_sec)}秒检测一次）"


def host_display_name(host, proxies):
    if host in (proxies or {}):
        return f"{host}（代理）"
    return host


def normalize_proxy(proxy):
    if not proxy:
        return None
    if "://" in proxy:
        return proxy
    return f"http://{proxy}"


def apply_css(widget, css_class):
    widget.get_style_context().add_class(css_class)
    return widget


def make_section(title, clock=False, trailing=None):
    frame = apply_css(Gtk.Frame(), "sysmon-section-clock" if clock else "sysmon-section")
    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
    frame.add(outer)
    header = apply_css(Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL), "sysmon-header-bar")
    title_lbl = apply_css(Gtk.Label(label=title), "sysmon-title")
    title_lbl.set_xalign(0)
    header.pack_start(title_lbl, False, False, 0)
    if trailing:
        trail_lbl = apply_css(Gtk.Label(label=trailing), "sysmon-version")
        trail_lbl.set_xalign(1.0)
        header.pack_end(trail_lbl, False, False, 0)
    outer.pack_start(header, False, False, 0)
    body = apply_css(
        Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2),
        "sysmon-body-clock" if clock else "sysmon-body",
    )
    outer.pack_start(body, True, True, 0)
    return frame, body


def make_value_label(initial=""):
    lbl = apply_css(Gtk.Label(label=initial), "sysmon-value")
    lbl.set_xalign(0)
    lbl.set_line_wrap(True)
    return lbl


def make_big_value_label(initial=""):
    lbl = apply_css(Gtk.Label(label=initial), "sysmon-value-big")
    lbl.set_xalign(0)
    return lbl


def make_progress_bar():
    bar = Gtk.ProgressBar()
    apply_css(bar, "sysmon-bar")
    bar.set_fraction(0)
    return bar


class WaveGraph(Gtk.DrawingArea):
    def __init__(self, history, height=GRAPH_H, max_v=100.0, line_color=None):
        super().__init__()
        self.history = history
        self.max_v = max_v
        self.line_color = line_color or COLOR_GRAPH_LINE
        self.set_size_request(-1, height)
        apply_css(self, "sysmon-graph-bg")
        self.connect("draw", self._on_draw)

    def _on_draw(self, _area, cr):
        alloc = self.get_allocation()
        w, h = alloc.width, alloc.height
        data = list(self.history)
        if len(data) < 2:
            return False
        max_v = max(self.max_v, max(data), 1.0)
        points = []
        step = (w - 8) / max(len(data) - 1, 1)
        base_y = h - 4
        top_pad = 6 if h < 40 else 12
        for i, v in enumerate(data):
            x = 4 + i * step
            y = base_y - (v / max_v) * (h - top_pad)
            points.append((x, y))
        fill = (*self.line_color[:3], 0.12)
        cr.set_source_rgba(*fill)
        cr.move_to(points[0][0], points[0][1])
        for x, y in points[1:]:
            cr.line_to(x, y)
        cr.line_to(points[-1][0], base_y)
        cr.line_to(points[0][0], base_y)
        cr.close_path()
        cr.fill()
        cr.set_source_rgba(*self.line_color)
        cr.set_line_width(1.6 if h < 40 else 2.0)
        cr.move_to(points[0][0], points[0][1])
        for x, y in points[1:]:
            cr.line_to(x, y)
        cr.stroke()
        return False


class Metrics:
    def __init__(self, cfg):
        self.cfg = cfg
        samples = int(cfg.get("graph_samples", 60))
        self.samples = samples
        self.net_if = cfg.get("net_interface", "wlp4s0")
        self.top5_count = int(cfg.get("top5_count", 5))
        self.cpu_history = deque([0.0] * samples, maxlen=samples)
        self._prev_cpu = None
        self._prev_system_cpu = None
        self._prev_net = None
        self._prev_net_ts = None
        self._prev_proc_cpu = None
        self._prev_proc_ts = None
        self._clk_tck = os.sysconf("SC_CLK_TCK")
        self.cpu_count = os.cpu_count() or 1

    def load_average(self):
        with open("/proc/loadavg", encoding="utf-8") as fh:
            parts = fh.read().split()
        return float(parts[0]), float(parts[1]), float(parts[2])

    def cpu_percent(self):
        with open("/proc/stat", encoding="utf-8") as fh:
            parts = fh.readline().split()[1:]
        values = list(map(int, parts))
        idle = values[3] + (values[4] if len(values) > 4 else 0)
        total = sum(values)
        if self._prev_cpu is None:
            self._prev_cpu = (total, idle)
            return 0.0
        prev_total, prev_idle = self._prev_cpu
        dt = total - prev_total
        di = idle - prev_idle
        self._prev_cpu = (total, idle)
        if dt <= 0:
            return self.cpu_history[-1] if self.cpu_history else 0.0
        usage = max(0.0, min(100.0, 100.0 * (1.0 - di / dt)))
        self.cpu_history.append(usage)
        return usage

    @staticmethod
    def _read_system_cpu_times():
        """Aggregate jiffies across all logical CPUs (the `cpu` line in /proc/stat)."""
        with open("/proc/stat", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("cpu "):
                    values = list(map(int, line.split()[1:]))
                    idle = values[3] + (values[4] if len(values) > 4 else 0)
                    return sum(values), idle
        return 0, 0

    def cpu_percent_system(self):
        """
        System-wide CPU usage (0-100% of all logical CPUs combined).
        Unlike top5/Irix per-process %, 100% means all threads are fully busy.
        """
        total, idle = self._read_system_cpu_times()
        if self._prev_system_cpu is None:
            self._prev_system_cpu = (total, idle)
            return 0.0
        prev_total, prev_idle = self._prev_system_cpu
        dt = total - prev_total
        di = idle - prev_idle
        self._prev_system_cpu = (total, idle)
        if dt <= 0:
            return 0.0
        return max(0.0, min(100.0, 100.0 * (1.0 - di / dt)))

    def memory(self):
        info = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                key, value = line.split(":", 1)
                info[key] = int(value.strip().split()[0])
        total = info.get("MemTotal", 1)
        avail = info.get("MemAvailable", info.get("MemFree", 0))
        used = total - avail
        return used / total * 100.0, used / (1024 * 1024), total / (1024 * 1024)

    def disks(self):
        root_path = self.cfg.get("disk_root_path", "/")
        root = shutil.disk_usage(root_path)
        root_pct = root.used / root.total * 100 if root.total else 0
        swap_info = {}
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if ":" not in line:
                    continue
                key, value = line.split(":", 1)
                if key in ("SwapTotal", "SwapFree"):
                    swap_info[key] = int(value.strip().split()[0])
        swap_total_kb = swap_info.get("SwapTotal", 0)
        swap_free_kb = swap_info.get("SwapFree", 0)
        swap_used_kb = swap_total_kb - swap_free_kb
        swap_pct = swap_used_kb / swap_total_kb * 100 if swap_total_kb else 0
        return (
            root_pct,
            root.used,
            root.total,
            swap_pct,
            swap_used_kb * 1024,
            swap_total_kb * 1024,
        )

    def battery(self):
        base = "/sys/class/power_supply"
        try:
            names = os.listdir(base)
        except OSError:
            return None
        for name in names:
            path = os.path.join(base, name)
            try:
                with open(os.path.join(path, "type"), encoding="utf-8") as fh:
                    if fh.read().strip() != "Battery":
                        continue
            except OSError:
                continue
            capacity = read_int(os.path.join(path, "capacity"), -1)
            status = "未知"
            try:
                with open(os.path.join(path, "status"), encoding="utf-8") as fh:
                    raw = fh.read().strip()
                status = {
                    "Charging": "充电中",
                    "Discharging": "放电中",
                    "Full": "已充满",
                    "Not charging": "未充电",
                }.get(raw, raw)
            except OSError:
                pass
            if capacity >= 0:
                return capacity, status
        return None

    def wifi_signal(self):
        iface = self.net_if
        if not os.path.isdir(f"/sys/class/net/{iface}/wireless"):
            return None
        try:
            out = subprocess.check_output(
                ["nmcli", "-t", "-f", "ACTIVE,SIGNAL", "dev", "wifi"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=3,
            )
            for line in out.strip().splitlines():
                parts = line.split(":")
                if len(parts) >= 2 and parts[0] == "yes":
                    return int(parts[1])
        except (subprocess.SubprocessError, OSError, ValueError):
            pass
        try:
            with open("/proc/net/wireless", encoding="utf-8") as fh:
                fh.readline()
                fh.readline()
                for line in fh:
                    if line.startswith(iface):
                        parts = line.split()
                        quality = float(parts[2].rstrip("."))
                        return int(min(100, quality / 70 * 100))
        except (OSError, ValueError, IndexError):
            pass
        return None

    def temperature(self):
        for path in TEMP_PATHS:
            val = read_int(path, -1)
            if val > 0:
                return val / 1000.0
        return None

    def network(self):
        rx = read_int(f"/sys/class/net/{self.net_if}/statistics/rx_bytes", 0)
        tx = read_int(f"/sys/class/net/{self.net_if}/statistics/tx_bytes", 0)
        now = time.time()
        ip = "-"
        try:
            ip = subprocess.check_output(
                ["ip", "-4", "-o", "addr", "show", self.net_if],
                text=True,
                stderr=subprocess.DEVNULL,
            ).split()[3].split("/")[0]
        except (OSError, subprocess.SubprocessError, IndexError):
            pass
        down = up = 0.0
        if self._prev_net is not None and self._prev_net_ts:
            dt = max(now - self._prev_net_ts, 0.001)
            prev_rx, prev_tx = self._prev_net
            down = max(0.0, (rx - prev_rx) / dt)
            up = max(0.0, (tx - prev_tx) / dt)
        self._prev_net = (rx, tx)
        self._prev_net_ts = now
        return ip, down, up

    def gpu(self):
        cur = read_int(GPU_FREQ_PATH, 0)
        mx = read_int(GPU_MAX_PATH, 0)
        if cur <= 0 or mx <= 0:
            return "Intel HD 620", 0.0
        return f"{cur} / {mx} MHz", cur / mx * 100.0

    def _snapshot_proc_cpu(self):
        snapshot = {}
        for entry in os.listdir("/proc"):
            if not entry.isdigit():
                continue
            pid = entry
            stat_path = f"/proc/{pid}/stat"
            comm_path = f"/proc/{pid}/comm"
            try:
                with open(stat_path, "rb") as fh:
                    data = fh.read()
                rp = data.rfind(b")")
                if rp < 0:
                    continue
                parts = data[rp + 2 :].split()
                ticks = int(parts[11]) + int(parts[12])
                with open(comm_path, encoding="utf-8") as fh:
                    comm = fh.read().strip()
                snapshot[pid] = (comm, ticks)
            except (OSError, ValueError, IndexError):
                continue
        return snapshot

    def top5_cpu(self):
        now = time.time()
        current = self._snapshot_proc_cpu()
        if self._prev_proc_cpu is None or self._prev_proc_ts is None:
            self._prev_proc_cpu = current
            self._prev_proc_ts = now
            return []

        dt = max(now - self._prev_proc_ts, 0.001)
        clk = self._clk_tck or 100
        rows = []
        for pid, (comm, ticks) in current.items():
            prev = self._prev_proc_cpu.get(pid)
            if not prev:
                continue
            delta = ticks - prev[1]
            if delta <= 0:
                continue
            # 与 top 默认（Irix 模式）一致：占单个逻辑 CPU 的百分比
            pct = delta / clk / dt * 100.0
            if pct <= 0.05:
                continue
            short = comm[:16]
            if short in TOP5_SKIP:
                continue
            rows.append((short, pct))

        self._prev_proc_cpu = current
        self._prev_proc_ts = now
        rows.sort(key=lambda item: item[1], reverse=True)
        return rows[: self.top5_count]


def make_emphasis_label(initial=""):
    lbl = apply_css(Gtk.Label(label=initial), "sysmon-emphasis")
    lbl.set_xalign(0)
    return lbl


def make_large_label(initial=""):
    lbl = apply_css(Gtk.Label(label=initial), "sysmon-value-lg")
    lbl.set_xalign(0)
    lbl.set_line_wrap(True)
    return lbl


class PingMonitor:
    """Site check: curl → HTTP → ping；支持按站点配置代理。"""

    def __init__(self, hosts, interval_sec, on_update, proxies=None):
        self.hosts = list(hosts)
        self.proxies = dict(proxies or {})
        self.interval_sec = max(15, int(interval_sec))
        self.on_update = on_update
        self.results = {h: {"ok": None, "ms": None, "text": "检测中…"} for h in self.hosts}
        self._lock = threading.Lock()
        threading.Thread(target=self._run_once, daemon=True).start()
        GLib.timeout_add_seconds(self.interval_sec, self._schedule)

    def _schedule(self):
        threading.Thread(target=self._run_once, daemon=True).start()
        return True

    def _check_curl(self, host, proxy=None):
        proxy_url = normalize_proxy(proxy)
        for scheme in ("https", "http"):
            url = f"{scheme}://{host}"
            cmd = [
                "/usr/bin/curl", "-o", "/dev/null", "-s",
                "-w", "%{http_code}", "-m", "10",
                "-A", yh_sys.headers("bot")["User-Agent"],
                url,
            ]
            if proxy_url:
                cmd[1:1] = ["--proxy", proxy_url]
            try:
                start = time.time()
                out = subprocess.check_output(
                    cmd, text=True, stderr=subprocess.DEVNULL, timeout=15,
                )
                code = int(out.strip() or "0")
                ms = (time.time() - start) * 1000
                if 0 < code < 500:
                    return {"ok": True, "ms": ms, "text": f"●  {ms:.0f} ms"}
            except (subprocess.SubprocessError, OSError, ValueError):
                continue
        return None

    def _check_http(self, host, proxy=None):
        proxy_url = normalize_proxy(proxy)
        headers = yh_sys.headers("bot")
        for url in (f"https://{host}", f"http://{host}"):
            try:
                start = time.time()
                req = urllib.request.Request(url, headers=headers)
                if proxy_url:
                    opener = urllib.request.build_opener(
                        urllib.request.ProxyHandler({"http": proxy_url, "https": proxy_url})
                    )
                    with opener.open(req, timeout=10) as resp:
                        resp.status
                else:
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        resp.status
                ms = (time.time() - start) * 1000
                return {"ok": True, "ms": ms, "text": f"●  {ms:.0f} ms"}
            except urllib.error.HTTPError as exc:
                if exc.code < 500:
                    ms = (time.time() - start) * 1000
                    return {"ok": True, "ms": ms, "text": f"●  {ms:.0f} ms"}
            except (urllib.error.URLError, OSError, ValueError):
                continue
        return None

    def _check_ping(self, host):
        try:
            start = time.time()
            subprocess.run(
                ["/bin/ping", "-c", "1", "-W", "3", host],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=8,
            )
            ms = (time.time() - start) * 1000
            return {"ok": True, "ms": ms, "text": f"●  {ms:.0f} ms"}
        except (subprocess.SubprocessError, OSError, ValueError):
            return None

    def _check_host(self, host, proxy=None):
        for fn in (self._check_curl, self._check_http):
            res = fn(host, proxy)
            if res:
                return res
        if not proxy:
            res = self._check_ping(host)
            if res:
                return res
        return {"ok": False, "ms": None, "text": "●  不可达"}

    def _run_once(self):
        for host in self.hosts:
            try:
                res = self._check_host(host, self.proxies.get(host))
            except Exception:
                res = {"ok": False, "ms": None, "text": "●  错误"}
            with self._lock:
                self.results[host] = res
            GLib.idle_add(self.on_update)

    def snapshot(self):
        with self._lock:
            return dict(self.results)


class Top5Row(Gtk.Label):
    def __init__(self):
        super().__init__()
        apply_css(self, "sysmon-top-row")
        self.set_xalign(0)

    def update(self, rank, name, pct):
        self.set_markup(
            f'<span font_family="monospace" size="13000">'
            f"{rank}. <b>{name}</b>  {pct:.1f}%</span>"
        )


def load_appindicator():
    try:
        gi.require_version("AyatanaAppIndicator3", "0.1")
        from gi.repository import AyatanaAppIndicator3

        return AyatanaAppIndicator3
    except ValueError:
        try:
            gi.require_version("AppIndicator3", "0.1")
            from gi.repository import AppIndicator3

            return AppIndicator3
        except ValueError:
            return None


class CpuTray:
    """System tray icon: bottom-up green fill by CPU usage."""

    ICON_SIZE = 32

    PLATE_BORDER = (0.25, 0.28, 0.32, 1.0)
    TROUGH = (0.98, 0.98, 0.99, 1.0)
    FILL_TOP = (0.35, 0.95, 0.50, 1.0)
    FILL_BOTTOM = (0.00, 0.75, 0.20, 1.0)
    TEXT_DARK = (0.02, 0.05, 0.08, 1.0)
    TEXT_LIGHT = (1.0, 1.0, 1.0, 1.0)

    def __init__(self, window, metrics):
        self.window = window
        self.metrics = metrics
        self.icon_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tray-icons")
        os.makedirs(self.icon_dir, exist_ok=True)
        self._icon_buf = 0
        self.AppIndicator = load_appindicator()
        self.indicator = None
        if not self.AppIndicator:
            return
        self.indicator = self.AppIndicator.Indicator.new(
            "dctc-sysmon-tray",
            "cpu-tray-a",
            self.AppIndicator.IndicatorCategory.APPLICATION_STATUS,
        )
        self.indicator.set_icon_theme_path(self.icon_dir)
        self.indicator.set_status(self.AppIndicator.IndicatorStatus.ACTIVE)
        self._build_menu()
        self.indicator.set_menu(self.menu)
        self.update(0.0)

    def _build_menu(self):
        self.menu = Gtk.Menu()
        self.toggle_item = Gtk.MenuItem(label="隐藏面板")
        self.toggle_item.connect("activate", self._on_toggle_panel)
        self.menu.append(self.toggle_item)

        settings = Gtk.MenuItem(label="打开设置")
        settings.connect("activate", self._on_settings)
        self.menu.append(settings)

        quit_item = Gtk.MenuItem(label="退出")
        quit_item.connect("activate", self._on_quit)
        self.menu.append(quit_item)
        self.menu.show_all()

    def _on_toggle_panel(self, *_args):
        if self.window.get_visible():
            self.window.hide()
            self.toggle_item.set_label("显示面板")
        else:
            self.window.show_all()
            self.toggle_item.set_label("隐藏面板")

    def _on_settings(self, *_args):
        settings_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.py")
        subprocess.Popen(
            ["python3", settings_py],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def _on_quit(self, *_args):
        Gtk.main_quit()

    @staticmethod
    def _rounded_rect(cr, x, y, w, h, radius):
        r = min(radius, w / 2, h / 2)
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()

    def _render_icon(self, cpu_pct):
        size = self.ICON_SIZE
        surface = pycairo.ImageSurface(pycairo.FORMAT_ARGB32, size, size)
        cr = pycairo.Context(surface)

        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()

        pad = 2
        ix = pad
        iy = pad
        iw = size - pad * 2
        ih = size - pad * 2
        inner_r = 4

        self._rounded_rect(cr, ix, iy, iw, ih, inner_r)
        cr.set_source_rgba(*self.TROUGH)
        cr.fill_preserve()
        cr.set_source_rgba(*self.PLATE_BORDER)
        cr.set_line_width(1.2)
        cr.stroke()

        usage = max(0.0, min(100.0, cpu_pct))
        fill_h = ih * (usage / 100.0)
        if fill_h >= 0.5:
            fill_y = iy + ih - fill_h
            self._rounded_rect(cr, ix, iy, iw, ih, inner_r)
            cr.clip()
            grad = pycairo.LinearGradient(ix, fill_y, ix, iy + ih)
            grad.add_color_stop_rgba(0, *self.FILL_TOP)
            grad.add_color_stop_rgba(1, *self.FILL_BOTTOM)
            cr.set_source(grad)
            cr.rectangle(ix, fill_y, iw, fill_h + 0.5)
            cr.fill()
            cr.reset_clip()

        text = f"{usage:.0f}"
        cr.select_font_face("Sans", pycairo.FONT_SLANT_NORMAL, pycairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(13 if usage < 100 else 10)
        extents = cr.text_extents(text)
        tx = ix + (iw - extents.width) / 2 - extents.x_bearing
        ty = iy + (ih + extents.height) / 2 - extents.y_bearing

        cr.set_source_rgba(0, 0, 0, 0.5)
        cr.move_to(tx + 0.6, ty + 0.6)
        cr.show_text(text)

        cr.set_source_rgba(*(self.TEXT_LIGHT if usage >= 40 else self.TEXT_DARK))
        cr.move_to(tx, ty)
        cr.show_text(text)

        return Gdk.pixbuf_get_from_surface(surface, 0, 0, size, size)

    def update(self, cpu_pct):
        if not self.indicator:
            return
        pixbuf = self._render_icon(cpu_pct)
        # Ayatana/Cinnamon 会缓存同名 PNG，交替文件名才能强制刷新
        self._icon_buf = 1 - self._icon_buf
        icon_name = "cpu-tray-a" if self._icon_buf == 0 else "cpu-tray-b"
        icon_path = os.path.join(self.icon_dir, f"{icon_name}.png")
        pixbuf.savev(icon_path, "png", [], [])
        self.indicator.set_icon(icon_name)
        self.indicator.set_title(f"CPU 全核 {cpu_pct:.0f}%")


class SysMonitor(Gtk.Window):
    def __init__(self):
        self.cfg = load_config()
        super().__init__(title=self.cfg.get("title", "系统监控"))
        self.ping_proxies = self.cfg.get("ping_proxies", {})
        self.metrics = Metrics(self.cfg)
        self._apply_global_css()
        self._sections = {}
        self._build_ui()
        self._place_window()
        if self.cfg.get("show_ping", True):
            self.ping = PingMonitor(
                self.cfg.get("ping_hosts", ["hqbsh.com", "hqbsh.net"]),
                self.cfg.get("ping_interval_seconds", 60),
                self._refresh_ping_labels,
                proxies=self.ping_proxies,
            )
        else:
            self.ping = None
        self.tray = None
        if self.cfg.get("show_tray", True):
            self.tray = CpuTray(self, self.metrics)
        self.refresh()
        GLib.timeout_add_seconds(int(self.cfg.get("refresh_seconds", 2)), self.refresh)
        if self.cfg.get("show_disk", True):
            self.refresh_disk()
            GLib.timeout_add_seconds(
                int(self.cfg.get("disk_refresh_seconds", 30)), self.refresh_disk
            )

    def refresh_disk(self, *_args):
        if not self.cfg.get("show_disk", True):
            return False
        root_pct, root_used, root_total, swap_pct, swap_used, swap_total = self.metrics.disks()
        self.lbl_disk_root.set_text(
            f"{root_pct:.0f}%  {format_size(root_used)}/{format_size(root_total)}"
        )
        if swap_total > 0:
            self.lbl_disk_swap.set_text(
                f"交换  {swap_pct:.0f}%  {format_size(swap_used)}/{format_size(swap_total)}"
            )
        else:
            self.lbl_disk_swap.set_text("交换  未配置")
        self.disk_bar.set_fraction(root_pct / 100.0)
        return True

    def _apply_global_css(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(PANEL_CSS)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(),
            provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

    def _place_window(self):
        self.set_decorated(False)
        self.set_accept_focus(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        # DOCK：Cinnamon Super+D「显示桌面」时通常不收起面板
        self.set_type_hint(Gdk.WindowTypeHint.DOCK)
        self.set_keep_below(True)
        self.stick()
        sw = Gdk.Screen.get_default().get_width()
        x, y, w = panel_position(self.cfg, sw)
        self.set_default_size(w, -1)
        self.move(x, y)
        visual = self.get_screen().get_rgba_visual()
        if visual:
            self.set_visual(visual)
        self.set_app_paintable(True)
        self.connect("draw", self._draw_bg)
        self.connect("window-state-event", self._on_window_state)

    def _on_window_state(self, _widget, event):
        """若仍被「显示桌面」最小化，立刻恢复显示。"""
        iconified = bool(event.new_window_state & Gdk.WindowState.ICONIFIED)
        if iconified:
            GLib.idle_add(self._restore_after_show_desktop)
        return False

    def _restore_after_show_desktop(self):
        self.deiconify()
        self.show()
        self.set_keep_below(True)
        self.stick()
        return False

    def _draw_bg(self, _widget, cr):
        alloc = self.get_allocation()
        cr.set_source_rgba(*COLOR_BG)
        cr.rectangle(0, 0, alloc.width, alloc.height)
        cr.fill()
        return False

    def _add_section(self, root, key, title, clock=False, trailing=None):
        if not self.cfg.get(key, True):
            return None
        frame, body = make_section(title, clock=clock, trailing=trailing)
        root.pack_start(frame, False, False, 0)
        self._sections[key] = (frame, body)
        return body

    def _build_ui(self):
        root = apply_css(Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3), "sysmon-root")
        root.set_margin_start(6)
        root.set_margin_end(6)
        root.set_margin_top(5)
        root.set_margin_bottom(5)
        self.add(root)

        cpu_body = self._add_section(
            root, "show_cpu", "系统负载", trailing=f"V{__version__}"
        )
        if cpu_body:
            self.lbl_cpu = make_big_value_label("占用  --%")
            cpu_body.pack_start(self.lbl_cpu, False, False, 0)
            self.lbl_load = make_large_label("负载  -- / -- / --")
            cpu_body.pack_start(self.lbl_load, False, False, 0)
            self.cpu_graph = WaveGraph(self.metrics.cpu_history)
            cpu_body.pack_start(self.cpu_graph, False, False, 0)

        mem_body = self._add_section(root, "show_mem", "内存")
        if mem_body:
            self.lbl_mem = make_large_label("--%")
            mem_body.pack_start(self.lbl_mem, False, False, 0)
            self.mem_bar = make_progress_bar()
            mem_body.pack_start(self.mem_bar, False, False, 0)

        disk_body = self._add_section(root, "show_disk", "硬盘")
        if disk_body:
            self.lbl_disk_root = make_large_label("--")
            disk_body.pack_start(self.lbl_disk_root, False, False, 0)
            self.lbl_disk_swap = make_large_label("交换  --")
            disk_body.pack_start(self.lbl_disk_swap, False, False, 0)
            self.disk_bar = make_progress_bar()
            disk_body.pack_start(self.disk_bar, False, False, 0)

        net_body = self._add_section(root, "show_net", "网络")
        if net_body:
            self.lbl_net_ip = make_large_label("--")
            net_body.pack_start(self.lbl_net_ip, False, False, 0)
            self.lbl_net_speed = make_large_label("▼ --  ▲ --")
            net_body.pack_start(self.lbl_net_speed, False, False, 0)

        gpu_body = self._add_section(root, "show_gpu", "显卡")
        if gpu_body:
            self.lbl_gpu = make_large_label("Intel HD 620")
            gpu_body.pack_start(self.lbl_gpu, False, False, 0)
            self.gpu_bar = make_progress_bar()
            gpu_body.pack_start(self.gpu_bar, False, False, 0)

        ping_interval = int(self.cfg.get("ping_interval_seconds", 60))
        ping_body = self._add_section(root, "show_ping", ping_section_title(ping_interval))
        if ping_body:
            self.ping_labels = {}
            self.ping_display_names = {}
            for host in self.cfg.get("ping_hosts", []):
                display = host_display_name(host, self.ping_proxies)
                self.ping_display_names[host] = display
                lbl = make_emphasis_label(f"{display}  检测中…")
                self.ping_labels[host] = lbl
                ping_body.pack_start(lbl, False, False, 0)

        top_body = self._add_section(root, "show_top5", "进程 Top5（同 top）")
        if top_body:
            self.top5_rows = [Top5Row() for _ in range(int(self.cfg.get("top5_count", 5)))]
            for row in self.top5_rows:
                top_body.pack_start(row, False, False, 0)

        misc_body = self._add_section(root, "show_misc", "杂项")
        if misc_body:
            self.lbl_battery = make_large_label("电池  --")
            misc_body.pack_start(self.lbl_battery, False, False, 0)
            self.lbl_wifi = make_large_label("无线  --")
            misc_body.pack_start(self.lbl_wifi, False, False, 0)

        clock_body = self._add_section(root, "show_clock", "时钟", clock=True)
        if clock_body:
            clock_body.set_margin_bottom(0)
            self.lbl_time = apply_css(Gtk.Label(), "sysmon-clock-time")
            self.lbl_time.set_xalign(1.0)
            self.lbl_time.set_margin_bottom(2)
            clock_body.pack_start(self.lbl_time, False, False, 0)
            self.lbl_date = apply_css(Gtk.Label(), "sysmon-clock-date")
            self.lbl_date.set_xalign(1.0)
            clock_body.pack_start(self.lbl_date, False, False, 0)

    def _refresh_ping_labels(self):
        if not getattr(self, "ping_labels", None) or not self.ping:
            return False
        snap = self.ping.snapshot()
        for host, lbl in self.ping_labels.items():
            res = snap.get(host, {"text": "检测中…", "ok": None})
            color = "#00ff41" if res.get("ok") else "#ff5555" if res.get("ok") is False else "#99ffaa"
            display = self.ping_display_names.get(host, host)
            lbl.set_markup(
                f'<span font_family="monospace" size="13000" weight="bold" foreground="{color}">'
                f"{display}  {res.get('text', '…')}</span>"
            )
        return False

    def refresh(self, *_args):
        cpu = None
        if self.cfg.get("show_cpu", True):
            cpu = self.metrics.cpu_percent()
            temp = self.metrics.temperature()
            load1, load5, load15 = self.metrics.load_average()
            cores = self.metrics.cpu_count
            if temp is not None:
                self.lbl_cpu.set_text(f"占用  {cpu:.0f}%    {temp:.1f}°C")
            else:
                self.lbl_cpu.set_text(f"占用  {cpu:.0f}%")
            self.lbl_load.set_text(
                f"负载  {load1:.1f} / {load5:.1f} / {load15:.1f}  ({cores}核)"
            )
            self.cpu_graph.queue_draw()

        if self.tray:
            tray_cpu = self.metrics.cpu_percent_system()
            self.tray.update(tray_cpu)

        if self.cfg.get("show_mem", True):
            mem_pct, mem_used, mem_total = self.metrics.memory()
            self.lbl_mem.set_text(f"{mem_pct:.0f}%  {mem_used:.1f}/{mem_total:.1f} GB")
            self.mem_bar.set_fraction(mem_pct / 100.0)

        if self.cfg.get("show_net", True):
            ip, down, up = self.metrics.network()
            self.lbl_net_ip.set_text(ip)
            self.lbl_net_speed.set_text(
                f"▼ {format_bytes_per_sec(down)}  ▲ {format_bytes_per_sec(up)}"
            )

        if self.cfg.get("show_top5", True):
            top = self.metrics.top5_cpu()
            for i, row in enumerate(self.top5_rows):
                if i < len(top):
                    name, pct = top[i]
                    row.update(i + 1, name, pct)
                    row.show()
                else:
                    row.hide()

        if self.cfg.get("show_gpu", True):
            gpu_txt, gpu_pct = self.metrics.gpu()
            self.lbl_gpu.set_text(f"{gpu_txt}  {gpu_pct:.0f}%")
            self.gpu_bar.set_fraction(gpu_pct / 100.0)

        if self.cfg.get("show_misc", True):
            bat = self.metrics.battery()
            if bat:
                capacity, status = bat
                self.lbl_battery.set_text(f"电池  {capacity}%  {status}")
                self.lbl_battery.show()
            else:
                self.lbl_battery.hide()
            wifi_pct = self.metrics.wifi_signal()
            if wifi_pct is not None:
                self.lbl_wifi.set_text(f"无线  {wifi_pct}%")
                self.lbl_wifi.show()
            else:
                self.lbl_wifi.hide()

        if self.cfg.get("show_clock", True):
            now = time.localtime()
            weekdays = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")
            self.lbl_time.set_text(time.strftime("%H:%M:%S", now))
            self.lbl_date.set_text(
                f"{time.strftime('%Y-%m-%d', now)}  {weekdays[now.tm_wday]}"
            )

        if self.ping:
            self._refresh_ping_labels()
        return True


def main():
    if not os.environ.get("DISPLAY"):
        os.environ["DISPLAY"] = ":0"
    print(f"{APP_NAME} v{__version__} starting", flush=True)
    win = SysMonitor()
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()

#!/Users/alessandrotegagni/.venvs/system_monitor/bin/python3
"""
Mac System Monitor Dashboard - VERSIONE COMPLETA (Migliorata)
Tutti i dati estraibili: CPU, Memory, Disk, Network, Processi, Temperatura, Batteria
"""

import psutil
import time
import subprocess
import os
from datetime import timedelta
from collections import defaultdict, deque
from rich.console import Console, Group
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.text import Text
from rich.live import Live
from rich.tree import Tree
from rich.columns import Columns
from rich.progress import Progress, TextColumn, BarColumn

console = Console()

# Buffer per storico grafici
CPU_HISTORY = deque(maxlen=60)
MEM_HISTORY = deque(maxlen=60)
NET_SENT_HISTORY = deque(maxlen=60)
NET_RECV_HISTORY = deque(maxlen=60)

# Per calcolo velocità network
PREV_NET_STATS = {'bytes_sent': 0, 'bytes_recv': 0, 'timestamp': 0}

def get_cpu_info():
    """Info CPU dettagliate"""
    cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
    cpu_freq = psutil.cpu_freq()
    load_avg = os.getloadavg() if hasattr(os, 'getloadavg') else (0, 0, 0)
    cpu_count = psutil.cpu_count()
    cpu_stats = psutil.cpu_stats()
    ctx_switches = getattr(cpu_stats, 'ctx_switches', 0)
    interrupts = getattr(cpu_stats, 'interrupts', 0)

    return {
        'per_cpu': cpu_percent,
        'total': sum(cpu_percent) / len(cpu_percent) if cpu_percent else 0,
        'freq_current': cpu_freq.current if cpu_freq else 0,
        'freq_max': cpu_freq.max if cpu_freq else 0,
        'load_1': load_avg[0],
        'load_5': load_avg[1],
        'load_15': load_avg[2],
        'cores': cpu_count,
        'ctx_switches': ctx_switches,
        'interrupts': interrupts
    }

def get_memory_detailed():
    """Memoria dettagliata"""
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()

    return {
        'total': mem.total / (1024**3),
        'available': mem.available / (1024**3),
        'used': mem.used / (1024**3),
        'free': mem.free / (1024**3),
        'percent': mem.percent,
        'active': getattr(mem, 'active', 0) / (1024**3),
        'inactive': getattr(mem, 'inactive', 0) / (1024**3),
        'wired': getattr(mem, 'wired', 0) / (1024**3),
        'cached': getattr(mem, 'cached', 0) / (1024**3),
        'buffers': getattr(mem, 'buffers', 0) / (1024**3),
        'swap_total': swap.total / (1024**3),
        'swap_used': swap.used / (1024**3),
        'swap_free': swap.free / (1024**3),
        'swap_percent': swap.percent
    }

def get_disk_info():
    """Info dischi e I/O"""
    disks = []
    io_counters = psutil.disk_io_counters(perdisk=False)

    for partition in psutil.disk_partitions():
        if partition.fstype:
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disks.append({
                    'device': partition.device,
                    'mountpoint': partition.mountpoint,
                    'fstype': partition.fstype,
                    'total': usage.total / (1024**3),
                    'used': usage.used / (1024**3),
                    'free': usage.free / (1024**3),
                    'percent': usage.percent
                })
            except:
                pass

    return {
        'partitions': disks,
        'io_read': io_counters.read_bytes / (1024**2) if io_counters else 0,
        'io_write': io_counters.write_bytes / (1024**2) if io_counters else 0,
        'io_read_count': io_counters.read_count if io_counters else 0,
        'io_write_count': io_counters.write_count if io_counters else 0
    }

def get_network_info():
    """Info network dettagliate con velocità"""
    global PREV_NET_STATS

    net_io = psutil.net_io_counters()
    try:
        net_connections = len(psutil.net_connections())
    except:
        net_connections = 0
    if_stats = psutil.net_if_stats()

    # Calcola velocità
    current_time = time.time()
    time_delta = current_time - PREV_NET_STATS['timestamp']

    upload_speed = 0
    download_speed = 0

    if PREV_NET_STATS['timestamp'] > 0 and time_delta > 0:
        upload_speed = (net_io.bytes_sent - PREV_NET_STATS['bytes_sent']) / time_delta / 1024  # KB/s
        download_speed = (net_io.bytes_recv - PREV_NET_STATS['bytes_recv']) / time_delta / 1024  # KB/s

    # Aggiorna storici
    NET_SENT_HISTORY.append(upload_speed)
    NET_RECV_HISTORY.append(download_speed)

    # Salva stato corrente
    PREV_NET_STATS = {
        'bytes_sent': net_io.bytes_sent,
        'bytes_recv': net_io.bytes_recv,
        'timestamp': current_time
    }

    interfaces = []
    for name, stats in if_stats.items():
        if 'lo' not in name and 'bridge' not in name and 'utun' not in name:
            interfaces.append({
                'name': name,
                'speed': stats.speed,
                'is_up': stats.isup
            })

    return {
        'bytes_sent': net_io.bytes_sent / (1024**2),
        'bytes_recv': net_io.bytes_recv / (1024**2),
        'packets_sent': net_io.packets_sent,
        'packets_recv': net_io.packets_recv,
        'err_in': net_io.errin,
        'err_out': net_io.errout,
        'drop_in': net_io.dropin,
        'drop_out': net_io.dropout,
        'connections': net_connections,
        'interfaces': interfaces,
        'upload_speed': upload_speed,
        'download_speed': download_speed
    }

def get_system_info():
    """Info sistema"""
    boot_time = psutil.boot_time()
    users = psutil.users()
    battery = None
    temps = None

    try:
        battery = psutil.sensors_battery()
    except:
        pass

    try:
        temps = psutil.sensors_temperatures()
    except:
        pass

    return {
        'boot_time': boot_time,
        'uptime': time.time() - boot_time,
        'users': len(users),
        'battery_percent': battery.percent if battery else None,
        'battery_plugged': battery.power_plugged if battery else None,
        'battery_secs_left': battery.secsleft if battery else None,
        'temperatures': temps
    }

def get_process_tree():
    """Albero processi con relazioni parent-child"""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'ppid', 'username', 'status', 'create_time', 'num_threads']):
        try:
            pinfo = proc.info
            if pinfo['name']:
                processes.append(pinfo)
        except:
            pass
    return sorted(processes, key=lambda x: x['cpu_percent'] or 0, reverse=True)[:15]

def get_sparkline(data, width=30):
    """Crea uno sparkline ASCII dai dati"""
    if not data:
        return "[dim]Nessun dato[/dim]"

    blocks = ['▁', '▂', '▃', '▄', '▅', '▆', '▇', '█']
    max_val = max(data) if max(data) > 0 else 1
    min_val = min(data)

    result = ""
    for val in data:
        if max_val == min_val:
            idx = 0
        else:
            idx = int((val / max_val) * (len(blocks) - 1))
            idx = min(idx, len(blocks) - 1)
        result += blocks[idx]

    return result

def create_cpu_detailed_panel(cpu_info):
    """Panel CPU dettagliato con grafico storico"""
    CPU_HISTORY.append(cpu_info['total'])

    # Core bars in formato 2 colonne
    core_count = len(cpu_info['per_cpu'])
    mid = (core_count + 1) // 2

    left_cores = []
    right_cores = []

    for i, core in enumerate(cpu_info['per_cpu']):
        bar_len = int(min(core, 100) / 5)
        bar = "█" * min(bar_len, 20) + "░" * (20 - min(bar_len, 20))
        color = "green" if core < 30 else "yellow" if core < 70 else "red"
        line = f"C{i:02d}:[{color}]{bar}[/{color}] {core:4.1f}%"

        if i < mid:
            left_cores.append(line)
        else:
            right_cores.append(line)

    # Allinea le colonne
    core_lines = []
    for i in range(max(len(left_cores), len(right_cores))):
        left = left_cores[i] if i < len(left_cores) else ""
        right = right_cores[i] if i < len(right_cores) else ""
        core_lines.append(f"{left:30} {right}")

    # Sparkline CPU
    spark = get_sparkline(list(CPU_HISTORY))

    # Media ultimi valori
    avg_recent = sum(list(CPU_HISTORY)[-5:]) / len(list(CPU_HISTORY)[-5:]) if len(CPU_HISTORY) >= 5 else cpu_info['total']

    content = f"""[bold]Totale:[/bold] {cpu_info['total']:5.1f}% | [bold]Media(5s):[/bold] {avg_recent:5.1f}% | [bold]Freq:[/bold] {cpu_info['freq_current']:.0f} MHz
[bold]Load:[/bold] {cpu_info['load_1']:.2f} {cpu_info['load_5']:.2f} {cpu_info['load_15']:.2f} | [bold]CtxSw:[/bold] {cpu_info['ctx_switches']:,} | [bold]IRQ:[/bold] {cpu_info['interrupts']:,}

{chr(10).join(core_lines)}

[dim]Storico (60s):[/dim] {spark}"""

    return Panel(content, title="[bold red]🔥 CPU Dettagliata[/bold red]", border_style="red")

def create_memory_detailed_panel(mem_info):
    """Panel memoria dettagliata con sparkline"""
    MEM_HISTORY.append(mem_info['percent'])

    bar_len = int(mem_info['percent'] / 4)
    bar = "█" * bar_len + "░" * (25 - bar_len)
    color = "green" if mem_info['percent'] < 60 else "yellow" if mem_info['percent'] < 80 else "red"

    # Calcola media memoria
    avg_mem = sum(list(MEM_HISTORY)[-10:]) / min(len(MEM_HISTORY), 10) if MEM_HISTORY else mem_info['percent']

    swap_bar_len = int(mem_info['swap_percent'] / 4) if mem_info['swap_total'] > 0 else 0
    swap_bar = "█" * swap_bar_len + "░" * (25 - swap_bar_len)

    # Sparkline memoria
    mem_spark = get_sparkline(list(MEM_HISTORY))

    content = f"""[bold]RAM {mem_info['percent']:5.1f}%[/bold] (media: {avg_mem:5.1f}%) [{color}]{bar}[/{color}]
Total: {mem_info['total']:5.1f} GB | Used: {mem_info['used']:5.1f} GB | Free: {mem_info['free']:5.1f} GB | Avail: {mem_info['available']:5.1f} GB

[dim]Breakdown:[/dim] Active:{mem_info['active']:4.1f}G | Inact:{mem_info['inactive']:4.1f}G | Wired:{mem_info['wired']:4.1f}G | Cache:{mem_info['cached']:4.1f}G

[bold]SWAP[/bold] {mem_info['swap_percent']:5.1f}% [yellow]{swap_bar}[/yellow] | Used: {mem_info['swap_used']:.1f}/{mem_info['swap_total']:.1f} GB

[dim]Storico (60s):[/dim] {mem_spark}"""

    return Panel(content, title="[bold blue]💾 Memoria Dettagliata[/bold blue]", border_style="blue")

def create_disk_panel(disk_info):
    """Panel dischi con I/O rate"""
    lines = [f"[bold]I/O Totale:[/bold] ↓ {disk_info['io_read']:,.0f} MB | ↑ {disk_info['io_write']:,.0f} MB"]
    lines.append(f"Ops: ↓ {disk_info['io_read_count']:,} | ↑ {disk_info['io_write_count']:,}\n")

    for part in disk_info['partitions'][:4]:
        bar_len = int(part['percent'] / 4)
        bar = "█" * bar_len + "░" * (25 - bar_len)
        color = "green" if part['percent'] < 70 else "yellow" if part['percent'] < 90 else "red"
        lines.append(f"[dim]{part['mountpoint'][:12]:12}[/dim] [{color}]{bar}[/{color}] {part['percent']:3.0f}% {part['used']:5.1f}/{part['total']:5.1f}G")

    return Panel("\n".join(lines), title="[bold cyan]💿 Dischi[/bold cyan]", border_style="cyan")

def create_network_panel(net_info):
    """Panel network con velocità in tempo reale"""
    # Sparklines per upload/download
    up_spark = get_sparkline(list(NET_SENT_HISTORY)[-30:]) if NET_SENT_HISTORY else ""
    down_spark = get_sparkline(list(NET_RECV_HISTORY)[-30:]) if NET_RECV_HISTORY else ""

    lines = [
        f"[bold green]↓ {net_info['download_speed']:7.1f} KB/s[/bold green]  [bold red]↑ {net_info['upload_speed']:7.1f} KB/s[/bold red]",
        f"[dim]↓ {down_spark}[/dim]",
        f"[dim]↑ {up_spark}[/dim]\n",
        f"[bold]Totale:[/bold] ↓ {net_info['bytes_recv']:,.1f} MB | ↑ {net_info['bytes_sent']:,.1f} MB",
        f"[bold]Pacchetti:[/bold] ↓ {net_info['packets_recv']:,} | ↑ {net_info['packets_sent']:,}",
        f"[bold]Err/Drop:[/bold] ↓ {net_info['err_in']}/{net_info['drop_in']} | ↑ {net_info['err_out']}/{net_info['drop_out']}"
    ]

    # Interfacce attive
    active_ifaces = [i for i in net_info['interfaces'] if i['is_up']][:3]
    if active_ifaces:
        lines.append("\n[dim]Interfacce:[/dim]")
        for iface in active_ifaces:
            speed = f"{iface['speed']}Mbps" if iface['speed'] else "Auto"
            lines.append(f"  [green]●[/green] {iface['name'][:10]:10} {speed}")

    return Panel("\n".join(lines), title="[bold green]🌐 Network[/bold green]", border_style="green")

def create_system_panel(sys_info):
    """Panel sistema (temp, battery, uptime)"""
    uptime_str = str(timedelta(seconds=int(sys_info['uptime'])))

    lines = [f"[bold]Uptime:[/bold] {uptime_str}", f"[bold]Utenti:[/bold] {sys_info['users']}\n"]

    # Batteria
    if sys_info['battery_percent'] is not None:
        batt_bar_len = int(sys_info['battery_percent'] / 4)
        batt_bar = "█" * batt_bar_len + "░" * (25 - batt_bar_len)
        plugged = "🔌" if sys_info['battery_plugged'] else "🔋"
        lines.append(f"[bold]Batteria:[/bold] {plugged} [{batt_bar}] {sys_info['battery_percent']:5.1f}%")
        if sys_info['battery_secs_left'] and sys_info['battery_secs_left'] != -1:
            batt_time = str(timedelta(seconds=int(sys_info['battery_secs_left'])))
            lines.append(f"  Rimasto: {batt_time}")
        lines.append("")

    # Temperature
    if sys_info['temperatures']:
        lines.append("[bold]Temperature:[/bold]")
        for name, entries in sys_info['temperatures'].items():
            for entry in entries:
                temp = entry.current if hasattr(entry, 'current') else entry
                if isinstance(temp, (int, float)):
                    color = "green" if temp < 60 else "yellow" if temp < 80 else "red"
                    lines.append(f"  [dim]{name[:12]:12}[/dim] [{color}]{temp:5.1f}°C[/{color}]")

    return Panel("\n".join(lines), title="[bold yellow]⚡ Sistema[/bold yellow]", border_style="yellow")

def create_process_tree_panel(processes):
    """Panel processi con albero"""
    table = Table(show_header=True, header_style="bold", box=None, padding=(0, 1))
    table.add_column("PID", justify="right", style="dim", width=7)
    table.add_column("USER", style="cyan", width=10)
    table.add_column("NAME", style="green", width=20)
    table.add_column("CPU%", justify="right", style="yellow", width=6)
    table.add_column("MEM%", justify="right", style="magenta", width=6)
    table.add_column("THR", justify="right", style="blue", width=4)
    table.add_column("TIME", style="dim", width=10)

    for proc in processes[:12]:
        runtime = time.time() - proc['create_time']
        uptime = str(timedelta(seconds=int(runtime)))
        cpu = proc['cpu_percent'] if proc['cpu_percent'] is not None else 0.0
        mem = proc['memory_percent'] if proc['memory_percent'] is not None else 0.0
        table.add_row(
            str(proc['pid']),
            str(proc['username'])[:9] if proc['username'] else "?",
            proc['name'][:18],
            f"{cpu:.1f}",
            f"{mem:.1f}",
            str(proc['num_threads']),
            uptime
        )

    return Panel(table, title="[bold magenta]📊 Top Processi[/bold magenta]", border_style="magenta")

def main():
    console.clear()
    console.print("[bold cyan]🖥️  Mac System Monitor - VERSIONE COMPLETA 🖥️[/bold cyan]", justify="center")
    console.print("[dim]CPU | Memoria | Disk | Network | Temperatura | Batteria | Processi[/dim]", justify="center")
    console.print("[dim]Premi Ctrl+C per uscire[/dim]\n", justify="center")

    layout = Layout()
    layout.split_column(
        Layout(name="top_row", ratio=1),
        Layout(name="middle_row", ratio=1),
        Layout(name="bottom_row", ratio=1)
    )

    layout["top_row"].split_row(
        Layout(name="cpu"),
        Layout(name="memory")
    )

    layout["middle_row"].split_row(
        Layout(name="disk"),
        Layout(name="network"),
        Layout(name="system")
    )

    layout["bottom_row"].update(Panel("Caricamento...", title="Processi"))

    try:
        with Live(layout, console=console, refresh_per_second=1, screen=False):
            while True:
                cpu_info = get_cpu_info()
                mem_info = get_memory_detailed()
                disk_info = get_disk_info()
                net_info = get_network_info()
                sys_info = get_system_info()
                processes = get_process_tree()

                layout["cpu"].update(create_cpu_detailed_panel(cpu_info))
                layout["memory"].update(create_memory_detailed_panel(mem_info))
                layout["disk"].update(create_disk_panel(disk_info))
                layout["network"].update(create_network_panel(net_info))
                layout["system"].update(create_system_panel(sys_info))
                layout["bottom_row"].update(create_process_tree_panel(processes))

                time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[dim]Monitor chiuso.[/dim]")

if __name__ == "__main__":
    main()

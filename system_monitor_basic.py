#!/Users/alessandrotegagni/.venvs/system_monitor/bin/python3
"""
Mac System Monitor Dashboard
Simula una visualizzazione 'top' migliorata con 4 aree
"""

import subprocess
import psutil
import time
from datetime import timedelta
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.layout import Layout
from rich.bar import Bar
from rich.text import Text
from rich.live import Live
from rich.progress import Progress, BarColumn, TextColumn
from collections import defaultdict
import random

console = Console()

def get_top_processes(n=10):
    """Recupera i processi principali per CPU"""
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'create_time']):
        try:
            pinfo = proc.info
            if pinfo['name'] and pinfo['cpu_percent'] is not None:
                processes.append(pinfo)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return sorted(processes, key=lambda x: x['cpu_percent'], reverse=True)[:n]

def get_memory_info():
    """Recupera informazioni memoria"""
    mem = psutil.virtual_memory()
    return {
        'total': mem.total / (1024**3),
        'used': mem.used / (1024**3),
        'free': mem.free / (1024**3),
        'percent': mem.percent,
        'cached': getattr(mem, 'cached', 0) / (1024**3),
        'buffers': getattr(mem, 'buffers', 0) / (1024**3)
    }

def categorize_service(name):
    """Categorizza il servizio per tipo"""
    categories = {
        'system': ['kernel', 'launchd', 'WindowServer', 'loginwindow', 'Dock', 'Finder'],
        'browser': ['Chrome', 'Safari', 'Firefox', 'Edge', 'Opera'],
        'development': ['Python', 'node', 'npm', 'Code', 'Cursor', 'docker'],
        'media': ['Spotify', 'Music', 'QuickTime', 'Photo'],
        'communication': ['Slack', 'Teams', 'Discord', 'Zoom', 'FaceTime'],
        'utility': ['top', 'htop', 'btop', 'Activity Monitor']
    }
    for cat, keywords in categories.items():
        if any(kw.lower() in name.lower() for kw in keywords):
            return cat
    return 'other'

def create_process_table(processes):
    """Area 1: Tabella processi minimale"""
    table = Table(show_header=True, header_style="bold cyan", box=None, padding=(0, 1))
    table.add_column("PID", justify="right", style="dim", width=6)
    table.add_column("Processo", style="green", width=20)
    table.add_column("CPU%", justify="right", style="yellow", width=6)
    table.add_column("MEM%", justify="right", style="magenta", width=6)

    for proc in processes[:8]:
        name = proc['name'][:18]
        table.add_row(
            str(proc['pid']),
            name,
            f"{proc['cpu_percent']:.1f}",
            f"{proc['memory_percent']:.1f}"
        )
    return Panel(table, title="[bold]Processi Attivi[/bold]", border_style="blue")

def create_cpu_chart(processes):
    """Area 2: Grafico CPU usage"""
    bars = []
    top_5 = processes[:5]

    for proc in top_5:
        name = proc['name'][:12]
        cpu = proc['cpu_percent']
        bar_width = int(cpu / 2)
        bar = "█" * min(bar_width, 25) + "░" * (25 - min(bar_width, 25))

        color = "green" if cpu < 10 else "yellow" if cpu < 50 else "red"
        bars.append(f"[{color}]{bar}[/{color}] {cpu:5.1f}% [dim]{name}[/dim]")

    content = "\n".join(bars) if bars else "[dim]Nessun processo attivo[/dim]"
    return Panel(content, title="[bold]Utilizzo CPU[/bold]", border_style="yellow")

def create_memory_chart():
    """Area 3: Grafico Memoria"""
    mem = get_memory_info()

    # Barra memoria usata
    used_bar_width = int(mem['percent'] / 4)
    used_bar = "█" * used_bar_width + "░" * (25 - used_bar_width)

    color = "green" if mem['percent'] < 60 else "yellow" if mem['percent'] < 80 else "red"

    content = f"""
[bold]RAM Totale:[/bold] {mem['total']:.1f} GB

[{color}]{used_bar}[/{color}] {mem['percent']}%

[green]■ Usata:[/green]  {mem['used']:.1f} GB
[blue]■ Libera:[/blue] {mem['free']:.1f} GB
[cyan]■ Cache:[/cyan]  {mem['cached']:.1f} GB
"""
    return Panel(content.strip(), title="[bold]Memoria[/bold]", border_style="magenta")

def create_service_timeline(processes):
    """Area 4: Timeline servizi per tipologia"""
    categories = defaultdict(list)

    for proc in processes:
        cat = categorize_service(proc['name'])
        try:
            p = psutil.Process(proc['pid'])
            runtime = time.time() - p.create_time()
            uptime = str(timedelta(seconds=int(runtime)))
            categories[cat].append((proc['name'], uptime))
        except:
            categories[cat].append((proc['name'], "N/A"))

    cat_colors = {
        'system': 'red',
        'browser': 'blue',
        'development': 'green',
        'media': 'magenta',
        'communication': 'yellow',
        'utility': 'cyan',
        'other': 'white'
    }

    lines = []
    for cat, procs in categories.items():
        color = cat_colors.get(cat, 'white')
        lines.append(f"\n[{color}]● {cat.upper()}[/{color}]")
        for name, uptime in procs[:2]:
            lines.append(f"  [dim]{name[:20]:20}[/dim] [cyan]{uptime}[/cyan]")

    return Panel("\n".join(lines), title="[bold]Servizi per Categoria[/bold]", border_style="green")

def main():
    layout = Layout()

    # Suddivisione in griglia 2x2
    layout.split_column(
        Layout(name="top", ratio=1),
        Layout(name="bottom", ratio=1)
    )
    layout["top"].split_row(
        Layout(name="processes"),
        Layout(name="cpu_chart")
    )
    layout["bottom"].split_row(
        Layout(name="memory"),
        Layout(name="timeline")
    )

    console.clear()
    console.print("[bold cyan]🖥️  Mac System Monitor Dashboard[/bold cyan]", justify="center")
    console.print("[dim]Premi Ctrl+C per uscire[/dim]\n", justify="center")

    try:
        with Live(layout, console=console, refresh_per_second=2, screen=False):
            while True:
                processes = get_top_processes()

                layout["processes"].update(create_process_table(processes))
                layout["cpu_chart"].update(create_cpu_chart(processes))
                layout["memory"].update(create_memory_chart())
                layout["timeline"].update(create_service_timeline(processes))

                time.sleep(1)
    except KeyboardInterrupt:
        console.print("\n[dim]Dashboard chiusa.[/dim]")

if __name__ == "__main__":
    main()

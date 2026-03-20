# 🖥️ Mac System Monitor

Un dashboard completo per monitorare il sistema macOS direttamente nel terminale, con grafici in tempo reale e tutti i dati del sistema.

## 📸 Screenshot

```
┌───────── 🔥 CPU Dettagliata ─────────┐┌─────── 💾 Memoria Dettagliata ───────┐
│ Totale: 16.7% | Media(5s): 16.7%    ││ RAM 78.9% (media: 78.9%)             │
│ Freq: 3204 MHz                      ││ ███████████████████░░░░░░            │
│ Load: 1.37 1.80 1.69 | CtxSw: 5,293 ││ Total: 8.0 GB | Used: 3.0 GB         │
│ Storico: ▂▃▅▇█▇▅▃▂▁▂▃▄▅▆▇█▇▅▃▂▁   ││                                      │
└─────────────────────────────────────┘└──────────────────────────────────────┘
┌────── 💿 Dischi ──────┐┌────── 🌐 Network ──────┐┌────── ⚡ Sistema ──────┐
│ I/O: ↓ 185,302 MB     ││ ↓ 45.2 KB/s ↑ 12.5    ││ Uptime: 8 days         │
│ Ops: ↓ 10,520,875     ││ Sparklines in tempo    ││ Batteria: 🔋 91%       │
└───────────────────────┘└────────────────────────┘└───────────────────────┘
```

## ✨ Funzionalità

- 🔥 **CPU**: Utilizzo per core, frequenza, load average, context switches, sparkline storico
- 💾 **Memoria**: RAM totale/usata/libera, breakdown dettagliato, SWAP, sparkline
- 💿 **Dischi**: I/O read/write, operazioni, usage per mount point
- 🌐 **Network**: Traffico totale, velocità upload/download in tempo reale, sparklines
- ⚡ **Sistema**: Uptime, utenti loggati, batteria (livello + tempo rimanente), temperature
- 📊 **Processi**: Top processi con CPU%, MEM%, thread count, uptime

## 🚀 Installazione

```bash
# Clona il repository
git clone https://github.com/alessandrotegagni/system_monitor.git
cd system_monitor

# Crea virtual environment
python3 -m venv venv
source venv/bin/activate

# Installa dipendenze
pip install -r requirements.txt

# Avvia il monitor
python system_monitor.py
```

## 📋 Requisiti

- Python 3.8+
- macOS (testato su macOS Sonoma/Sequoia)
- Librerie: `psutil`, `rich`

## 🎮 Utilizzo

### Versione Completa (consigliata)
```bash
python system_monitor.py
```

### Versione Base
```bash
python system_monitor_basic.py
```

**Controlli:**
- Premi `Ctrl+C` per uscire

## 🛠️ Caratteristiche Tecniche

- **Aggiornamento**: 1 secondo
- **Storico**: 60 secondi con sparklines
- **Velocità network**: Calcolata in tempo reale (KB/s)
- **Media**: Calcolate sui 5 secondi precedenti
- **Core CPU**: Visualizzazione per-core con barre colorate

## 📁 File

- `system_monitor.py` - Versione completa con tutti i dati
- `system_monitor_basic.py` - Versione base (4 aree)
- `requirements.txt` - Dipendenze Python

## 📝 License

MIT License - vedi [LICENSE](LICENSE)

## 🤝 Contributing

Pull requests sono benvenute! Per modifiche importanti, apri prima un issue.

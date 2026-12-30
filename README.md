# ares-network-monitor

Terminal-based network traffic monitor with state-driven visualization and anomaly detection, written in Python.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/IcaroLopes42/ares-network-monitor/actions/workflows/security-pipeline.yml/badge.svg)](https://github.com/IcaroLopes42/ares-network-monitor/actions)
[![Status](https://img.shields.io/badge/status-active_development-cyan.svg)](#roadmap)

> 🇧🇷 [Versão em português](./README.pt.md)

---

## What it does

Most network analyzers dump an infinite stream of packets to the terminal — unreadable by the time you blink. ARES takes a different approach: packets are captured in a background thread, aggregated per source IP in a shared state dictionary, and rendered as a tactical dashboard that tells you *what each host on your network is doing right now*.

On top of that state, the tool infers which application each host is talking to (via TLS SNI and DNS queries) and flags anomalous behavior like port-scanning or traffic floods.

## Status

**Active development · Sprint 3 of 5**

- ✅ **Sprint 1** — Core capture engine, per-IP state dictionary, CI/CD pipeline
- ✅ **Sprint 2** — Application fingerprinting via DNS and TLS SNI
  - ✅ DNS query extraction (closed Dec 2026)
  - ✅ TLS SNI extraction (closed Dec 2026)
  - ✅ Domain-to-app mapping (closed Dec 2026)
  - ✅ SNI over QUIC / HTTP/3 (closed Dec 2026)
- 🚧 **Sprint 3** — Async TUI dashboard with `rich`
- ⏳ **Sprint 4** — Anomaly detection (port-scan, flood), garbage collection
- ⏳ **Sprint 5** — Docker Compose, InfluxDB exporter, Grafana dashboards, Terraform

## Current output

Here is what `python ares.py` prints today. The engine captures packets in a background thread and emits a heartbeat every 100 packets showing the total processed and the number of unique source IPs tracked in the state dictionary.

![ARES current output](./docs/current-output.svg)

The per-packet log is gone — it's a deliberate architectural choice. The source of truth is the in-memory `estado_rede` dict, not the terminal scroll.

## Design target

The TUI below is the Sprint 3 target: a split-pane tactical dashboard rendered with `rich`. It is **not implemented yet**; it exists as a visual spec so the state schema and keybindings converge toward it as the sprints progress.

![ARES design target — not yet implemented](./docs/design-target.svg)

## Architecture

```
┌─────────────────────────┐
│  pyshark.LiveCapture    │   background Thread(daemon=True)
│  (TShark subprocess)    │   with asyncio.new_event_loop()
└────────────┬────────────┘
             │ packets
             ▼
┌─────────────────────────┐
│  atualizar_estado()     │   pure function, one packet in,
│  (ares.py)              │   state mutated in place
└────────────┬────────────┘
             │ reads
             ▼
┌─────────────────────────┐
│  estado_rede: dict      │   single source of truth
│  { ip: {                │   set() for dedup by design
│    total_pacotes,       │
│    portas_tcp,          │
│    portas_udp,          │
│    dns_queries,         │
│    snis,                │
│    ...                  │
│  }}                     │
└─────────────────────────┘
```

**Key decisions:**

- **State over logs.** The dict is the memory of the tool. Every future layer (TUI, alerts, Grafana exporter) reads from it; nothing re-processes packets.
- **`set()` for ports, destinations, and DNS queries.** Dedup is free and lookup is O(1) — exactly what port-scan detection will need in Sprint 4.
- **Normalization on ingest.** Ports stored as `int`, domain names lowercased with trailing dot stripped. One canonical form per value prevents `{"443", 443}` or `{"youtube.com", "youtube.com.", "YouTube.com"}` bugs.
- **Thread-isolated asyncio loop.** `pyshark` runs its own event loop inside the capture thread, so the main thread stays free for the future TUI renderer.
- **Separation of capture and presentation.** The core engine does not know a terminal exists. In Sprint 5 the same `estado_rede` feeds an InfluxDB exporter without touching the capture code.

## Stack

| Layer | Tools |
|---|---|
| Capture | `pyshark` (TShark wrapper) |
| State | Python stdlib (`dict`, `set`, `threading`, `asyncio`) |
| TUI *(Sprint 3)* | `rich` |
| Metrics *(Sprint 5)* | InfluxDB, Grafana |
| CI/CD | GitHub Actions, `flake8`, `bandit`, CodeQL, Dependabot |
| Infra *(Sprint 5)* | Docker, Terraform |

## Install

```bash
git clone https://github.com/IcaroLopes42/ares-network-monitor.git
cd ares-network-monitor
python -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

**TShark is required on the host.** Install it via the Wireshark package for your OS (`sudo apt install tshark` on Debian-derived distros, `brew install wireshark` on macOS, or the Wireshark installer on Windows).

## Run

```bash
# Windows (default interface: Wi-Fi)
python ares.py

# Linux: pass your interface (wlan0, eth0...)
sudo .venv/bin/python ares.py --interface wlan0
```

Packet capture requires elevated privileges (`sudo` on Linux/macOS, Administrator terminal on Windows).

The default interface, `Wi-Fi`, is the usual name on **Windows**. On Linux that name does not exist, so `--interface` (or `-i`) is required. Run `tshark -D` to list the available interfaces.

## Project structure

```
ares-network-monitor/
├── ares.py                    # entry point: capture + state
├── CLAUDE.md                  # project context for AI coding agents
├── requirements.txt
├── pytest.ini
├── tests/                     # unit tests (pytest)
├── docs/
│   ├── current-output.svg
│   └── design-target.svg
├── .github/
│   └── workflows/
│       └── security-pipeline.yml
├── SECURITY.md
└── LICENSE
```

## Development

The project uses Conventional Commits in Portuguese (type in English, description in pt-BR) and small, independently reviewable commits. Each issue breaks into 2–4 commits. CI must stay green on `main`; no `--no-verify` bypasses.

Full sprint breakdown lives in [GitHub Issues](https://github.com/IcaroLopes42/ares-network-monitor/issues) and [Milestones](https://github.com/IcaroLopes42/ares-network-monitor/milestones). Architectural context and decision history are in [CLAUDE.md](./CLAUDE.md).

## Security

See [SECURITY.md](./SECURITY.md) for the disclosure policy. ARES captures live network traffic; use it only on networks you own or are authorized to monitor.

## License

MIT — see [LICENSE](./LICENSE).

# CLAUDE.md — ARES Network Monitor

Project context for AI coding agents working on this repository.
Also useful for new human contributors.

**Repository:** https://github.com/IcaroLopes42/ares-network-monitor
**Owner:** Ícaro Lopes dos Santos Santana
**Status:** Active development, Sprint 2 of 5

---

## What ARES is

Terminal-based network traffic monitor and threat detection written in Python.
Captures packets via `pyshark`, aggregates them per source IP into a shared
in-memory state dictionary, and (future) renders a tactical dashboard with
`rich` plus Red Team / Blue Team style anomaly detection.

Not a log viewer. The core design principle is **state over logs**: packets
mutate a dict; the dict is the source of truth; every consumer (TUI, exporter,
alerts) reads the dict instead of reprocessing packets.

---

## Architecture

```
pyshark.LiveCapture        (background Thread, daemon=True)
         │                 (asyncio.new_event_loop() isolated per thread)
         ▼
atualizar_estado(pkt, estado)   (pure function, mutates in place)
         │
         ▼
estado_rede: dict[str, dict]    (single source of truth, in-memory)
```

### Current schema of `estado_rede`

```python
{
    "<ip_src>": {
        "total_pacotes": int,
        "portas_tcp_destino": set[int],
        "portas_udp_destino": set[int],
        "dns_queries": set[str],   # normalized: .rstrip(".").lower()
        "snis": set[str],          # normalized: .rstrip(".").lower()
        "apps": set[str],          # commercial app names mapped from dns/sni (#6)
    }
}
```

### Key technical decisions (do not override without discussion)

- **`set()` for ports and destinations**, not `list()`. Dedup is free, lookup is
  O(1), required for port-scan detection in Sprint 4.
- **Ports stored as `int`**, not string. pyshark returns them as string; convert
  at ingestion (`int(pacote.tcp.dstport)`) to prevent `{"443"} != {443}` bugs
  and to allow numeric sort/filter later.
- **Factory function (`registrar_ip_novo`) instead of `defaultdict`** for IP
  initialization. Makes the schema explicit at creation site; easier to audit.
- **`try/except AttributeError` instead of `hasattr`** for optional packet
  layers. More idiomatic in the pyshark community; `hasattr` internally does
  the same catch anyway.
- **`pass`, not `return`**, between protocol blocks inside `atualizar_estado`.
  TCP and UDP checks are independent; `return` after TCP would kill UDP
  processing for DNS-only (UDP) packets.
- **`estado` as function parameter**, not global reference. Enables unit
  testing with mock dicts without touching global state.
- **Thread safety:** no `Lock` yet. Deferred to Sprint 3 (issue #10) when the
  `rich` renderer thread actually starts reading concurrently. Adding a Lock now
  without a reader is over-engineering.
- **Interface hardcoded (`'Wi-Fi'`)** for now. CLI flag via `argparse` is
  queued as issue #9 (not a blocker for Sprint 2).

---

## Sprint roadmap

| Sprint | Scope | Status |
|---|---|---|
| 1 | Capture engine, state dict, CI/CD foundation | ✅ Done |
| 2 | Application fingerprinting via DNS and TLS SNI | 🚧 Current |
| 3 | Async TUI dashboard with `rich` | ⏳ |
| 4 | Anomaly detection (port-scan, flood), garbage collection | ⏳ |
| 5 | Docker Compose, InfluxDB exporter, Grafana dashboards, Terraform | ⏳ |

### Sprint 1 — completed issues

- **#1** — venv setup, `requirements.txt`, CI/CD pipeline on GitHub Actions
- **#2** — Async capture engine on isolated thread with `asyncio.new_event_loop()`
- **#3** — Per-IP state dictionary (closed by the three commits that built
  `registrar_ip_novo`, `atualizar_estado`, and loop integration)

### Sprint 2 — issues in flight

- **#5** — Extract DNS queries (`dns.qry_name`) — ✅ done
- **#8** — Accept IPv6 source in `atualizar_estado` (bug) — ✅ done
- **#4** — Extract Server Name Indication from TLS handshakes — ✅ done.
  Layer is `tls` (the `ssl` name was dropped in TShark 3.0; verified on
  TShark 4.2.5 + pyshark 0.6). Field arrives with original casing, so
  normalization is required.
- **#6** — Map technical domains to commercial app names (`googlevideo.com` → YouTube)
  — 🚧 **in progress**: the `apps` field is already in the schema; the mapping
  engine (`identificar_app`) and the call that populates `apps` are still to build.
- **#20** — Extract SNI over QUIC (HTTP/3) — ⏳ open. Current SNI extraction only
  covers TLS-over-TCP (`pacote.tls.handshake_extensions_server_name`); QUIC traffic
  carries it in `pacote.quic.tls_handshake_extensions_server_name`.

**Recommended order for Sprint 2:** #5 → #4 → #6. DNS is simpler (direct string
access), happens first in real browser traffic (DNS resolves before TLS
handshake), and gives quick wins. SNI is nested in TLS handshake extensions,
more fragile across pyshark versions. #6 depends on both.

### Deferred technical debt (now tracked as issues)

- **Issue #7:** pytest setup + unit tests for `atualizar_estado`.
  Core engine is small enough to test fully with `types.SimpleNamespace` mocks.
- **Issue #9:** CLI flag (`argparse`) for the interface, currently hardcoded to `'Wi-Fi'`.
- **Heartbeat print in `capturar_trafego`:** temporary debug output every 100
  packets. Removed as part of issue #14 (Sprint 3), when the TUI renders state
  continuously. Marked with `# TODO(sprint-3): remove heartbeat` in source.

### Backlog to portfolio-ready (open issues + milestones)

Scope agreed with the owner: ship through Sprint 4 (Sprint 5 infra is a bonus,
not required for the portfolio). Issues are grouped under GitHub milestones.

- **Finish Sprint 2:** #6 (app mapping), #20 (QUIC SNI), #7 (tests), #9 (CLI flag).
- **Milestone "Sprint 3 — TUI tática (rich)":** #10 (Lock / thread safety),
  #11 (TUI skeleton, 3 panes), #12 (IP table), #13 (IP detail pane),
  #14 (alerts bar + keybindings).
- **Milestone "Sprint 4 — Detecção de anomalias":** #15 (rule engine),
  #16 (port-scan), #17 (flood), #18 (suspicious DNS / DGA-exfil),
  #19 (garbage collection of idle IPs).

---

## Methodology (strict)

### Conventional Commits

Every commit uses the format `<type>: <description>` (`(closes #N)` when
applicable). Types we use: `feat`, `refactor`, `docs`, `test`, `fix`, `chore`,
`ci`.

**Commit message language: Brazilian Portuguese (pt-BR).** The commit *type*
(feat, refactor, docs, etc.) stays in English — that is the Conventional
Commits standard. Only the description after the colon is in Portuguese.
Issue titles, PR descriptions and inline code comments follow the same rule.
Do not switch to English mid-project; consistency across the git log matters
more than language choice.

Examples from the project's own history:

- `refactor: extrair estrutura do estado_rede`
- `feat: implementar atualizar_estado (closes #3)`
- `refactor: integrar estado_rede ao loop de captura`

A commit closes an issue only when the work implements its acceptance criteria.
Refactor commits that only prepare for a feature don't close the issue.

### Small commits

Never a monster commit. Each issue breaks into 2–4 commits where each one is
independently reviewable and testable in the REPL. If a commit touches more
than one logical concern, split it.

### Branching

Working on `main` directly for now (solo project, small repo). When a second
contributor joins, migrate to feature branches with PR review.

### Never bypass hooks

Never pass `--no-verify` to `git commit`. Never `-c commit.gpgsign=false`.
If a hook fails, fix the underlying issue (lint, formatting, test).

---

## CI/CD

GitHub Actions workflow at `.github/workflows/security-pipeline.yml`.

**Built from scratch, not scaffolded.** Includes:

- `flake8` (lint)
- `bandit` (SAST — Python security static analysis)
- CodeQL (deep semantic security analysis, GitHub's own engine)
- Dependabot (dependency vulnerability alerts)
- **Restricted permissions:** workflow explicitly declares `contents: read`,
  nothing more. Principle of least privilege applied to CI tokens.

**Rule:** `main` always stays green. Never push on top of red CI; fix the
breaking commit first. If CI breaks after a commit, revert or fix within the
same work session — don't stack commits on top.

---

## Stack reference

| Layer | Tool |
|---|---|
| Capture | `pyshark` (wrapper over TShark) |
| Async | `asyncio` on an isolated thread via `new_event_loop()` + `set_event_loop()` |
| State | Python stdlib (`dict`, `set`, `threading`) |
| TUI *(Sprint 3)* | `rich` |
| Metrics *(Sprint 5)* | InfluxDB, Grafana |
| CI/CD | GitHub Actions, `flake8`, `bandit`, CodeQL, Dependabot |
| Infra *(Sprint 5)* | Docker, Terraform |
| Language | Python 3.11+ |

### Development environment

- Windows 11 with VS Code (primary)
- Must stay cross-platform compatible with Linux (Arch, Kali, Debian)
- Virtualenv required: `.venv/` (gitignored)
- TShark must be installed on the host OS (Wireshark package)
- Packet capture requires elevated privileges (Administrator on Windows,
  `sudo` or capabilities on Linux)

---

## Code conventions

- **Snake_case** for variable and function names (Python standard).
- **Portuguese for domain-specific identifiers** (`estado_rede`,
  `atualizar_estado`, `registrar_ip_novo`) because the project domain and
  the owner's note-taking are in Portuguese. Keep this consistent.
- **English for technical identifiers** that come from library conventions
  (`total_pacotes` is a mix — acceptable; don't force translate library-side
  names).
- **Type hints** on function signatures (`estado: dict`, `ip: str`,
  `-> dict`, `-> None`). Not on every variable.
- **Short docstrings** on public functions (one line explaining purpose,
  not restating the signature).

---

## Testing approach

No pytest suite yet (debt tracked above). For now, manual REPL testing is the
standard before every commit:

```python
from ares import atualizar_estado, estado_rede
from types import SimpleNamespace
pkt = SimpleNamespace(
    ip=SimpleNamespace(src="192.168.0.42"),
    tcp=SimpleNamespace(dstport="443"),
)
atualizar_estado(pkt, estado_rede)
print(estado_rede)
# Expected: {'192.168.0.42': {'total_pacotes': 1, 'portas_tcp_destino': {443},
#            'portas_udp_destino': set(), 'dns_queries': set(), 'snis': set()}}
```

Each commit in a feature chain is REPL-tested by the author before pushing.

---

## Visual design target

The TUI target for Sprint 3 is a tactical dashboard (tactical modern palette:
dark background, cyan + amber accents, red for critical). Three-pane layout:

- Left pane (65%): sortable table of IPs with columns Source IP, App, Pkts,
  Ports, Rate, Last, Status
- Right pane (35%): selected IP details — throughput sparkline, ports chip
  row, recent destinations, first/last seen, avg/peak rate
- Bottom bar: active alerts timeline

Keybindings: `↑↓` navigate, `/` filter, `p` pause capture, `e` export
snapshot, `s` sort, `q` quit.

A design mockup SVG exists at `docs/design-target.svg` (banner says "DESIGN
PREVIEW · NOT YET IMPLEMENTED · TARGET FOR SPRINT 3" to prevent confusion).

Current state screenshot at `docs/current-output.svg`.

---

## Sprint 5 vision (keep in mind for architecture decisions now)

In Sprint 5 the same `estado_rede` dict will also feed an InfluxDB exporter
(time-series persistence) that drives Grafana dashboards for historical
analysis. The TUI stays as the "operator in field" view (SSH into a sensor
machine, see what's happening live); Grafana becomes the "strategic
dashboard" for management and historical trend analysis.

This dual-mode mirrors how real tools work (Zeek, Suricata, Elastic Security).

**Consequence for current design:** keep capture, state, and presentation
cleanly decoupled. The capture layer should know nothing about renderers or
exporters — they all consume `estado_rede`.

---

## Things not to do

- **Never put per-packet `print()` statements in the capture loop.** Violates
  the "state over logs" principle and will stall the capture loop on I/O.
  Debug through the state dict or the (temporary) 100-packet heartbeat.
- **Never divulge the pentest client's identity or technical findings**
  elsewhere in the codebase or commits. Keep that work compartmentalized.
- **Never `rm -rf` or `git reset --hard` without a stash first.** Even on
  small repos, preserving work-in-progress saves time when a destructive op
  turns out to be the wrong call.
- **Never skip CI (`--no-verify`) to "unblock" a push.** Fix the root cause
  instead.

---

## When starting a new session

1. Read this file first.
2. `git status` and `git log --oneline -5` to see where things are.
3. Check open issues and the current milestone on GitHub.
4. Ask the user which issue to work on if not stated.
5. Follow the Conventional Commits rule and the "small commits" rule.
6. REPL-test core engine changes before committing.
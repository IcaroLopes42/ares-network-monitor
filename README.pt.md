# ares-network-monitor

Monitor de tráfego de rede no terminal, com visualização baseada em estado e detecção de anomalias, escrito em Python.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![CI](https://github.com/IcaroLopes42/ares-network-monitor/actions/workflows/security-pipeline.yml/badge.svg)](https://github.com/IcaroLopes42/ares-network-monitor/actions)
[![Status](https://img.shields.io/badge/status-desenvolvimento_ativo-cyan.svg)](#roadmap)

> 🇺🇸 [English version](./README.md)

---

## O que faz

A maioria dos analisadores de rede joga uma cascata infinita de pacotes no terminal — ilegível em dois segundos. O ARES segue outra abordagem: pacotes são capturados numa thread em background, agregados por IP de origem em um dicionário de estado compartilhado, e renderizados como um dashboard tático que mostra *o que cada host da sua rede está fazendo agora*.

Em cima desse estado, a ferramenta identifica qual aplicação cada host está usando (via TLS SNI e queries DNS) e sinaliza comportamento anômalo como port-scan e flood de tráfego.

## Status

**Em desenvolvimento ativo · Sprint 3 de 5**

- ✅ **Sprint 1** — Motor de captura, dicionário de estado por IP, pipeline CI/CD
- ✅ **Sprint 2** — Identificação de aplicações via DNS e TLS SNI
  - ✅ Extração de queries DNS (fechada em dez/2026)
  - ✅ Extração de TLS SNI (fechada em dez/2026)
  - ✅ Mapeamento domínio → aplicação (fechado em dez/2026)
  - ✅ SNI sobre QUIC / HTTP/3 (fechado em dez/2026)
- 🚧 **Sprint 3** — Dashboard assíncrono no terminal com `rich`
- ⏳ **Sprint 4** — Detecção de anomalias (port-scan, flood), garbage collection
- ⏳ **Sprint 5** — Docker Compose, exportador InfluxDB, dashboards Grafana, Terraform

## Output atual

O que o `python ares.py` imprime hoje. O motor captura pacotes numa thread em background e emite um *heartbeat* a cada 100 pacotes mostrando o total processado e o número de IPs únicos rastreados no dicionário de estado.

![Output atual do ARES](./docs/current-output.svg)

O log por pacote não existe mais — é uma escolha arquitetural deliberada. A fonte da verdade é o dicionário `estado_rede` em memória, não o scroll do terminal.

## Alvo de design

A TUI abaixo é o alvo da Sprint 3: um dashboard tático com painéis divididos, renderizado com `rich`. **Ainda não está implementado**; existe como spec visual pra que o schema do estado e os atalhos convirjam nessa direção conforme as sprints avançam.

![ARES — alvo de design, ainda não implementado](./docs/design-target.svg)

## Arquitetura

```
┌─────────────────────────┐
│  pyshark.LiveCapture    │   Thread(daemon=True) em background
│  (subprocess TShark)    │   com asyncio.new_event_loop()
└────────────┬────────────┘
             │ pacotes
             ▼
┌─────────────────────────┐
│  atualizar_estado()     │   função pura: um pacote entra,
│  (ares.py)              │   estado é mutado em memória
└────────────┬────────────┘
             │ leitura
             ▼
┌─────────────────────────┐
│  estado_rede: dict      │   única fonte da verdade
│  { ip: {                │   set() pra dedup por design
│    total_pacotes,       │
│    portas_tcp,          │
│    portas_udp,          │
│    dns_queries,         │
│    ...                  │
│  }}                     │
└─────────────────────────┘
```

**Decisões principais:**

- **Estado, não log.** O dicionário é a memória da ferramenta. Toda camada futura (TUI, alertas, exportador Grafana) lê dele; ninguém reprocessa pacote.
- **`set()` pra portas, destinos e queries DNS.** Dedup de graça e busca em O(1) — exatamente o que a detecção de port-scan da Sprint 4 vai precisar.
- **Normalização no ingest.** Portas guardadas como `int`, nomes de domínio em minúsculo e sem ponto final. Uma forma canônica por valor evita bugs do tipo `{"443", 443}` ou `{"youtube.com", "youtube.com.", "YouTube.com"}`.
- **Event loop asyncio isolado na thread.** O `pyshark` roda o próprio event loop dentro da thread de captura, deixando a main thread livre pro renderizador da Sprint 3.
- **Separação captura/apresentação.** O core não sabe que terminal existe. Na Sprint 5, o mesmo `estado_rede` alimenta um exportador InfluxDB sem tocar no código de captura.

## Stack

| Camada | Ferramentas |
|---|---|
| Captura | `pyshark` (wrapper do TShark) |
| Estado | Python stdlib (`dict`, `set`, `threading`, `asyncio`) |
| TUI *(Sprint 3)* | `rich` |
| Métricas *(Sprint 5)* | InfluxDB, Grafana |
| CI/CD | GitHub Actions, `flake8`, `bandit`, CodeQL, Dependabot |
| Infra *(Sprint 5)* | Docker, Terraform |

## Instalação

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

**TShark precisa estar instalado no host.** Instala via pacote do Wireshark da sua distro (`sudo apt install tshark` em distros Debian, `brew install wireshark` no macOS, ou instalador do Wireshark no Windows).

## Execução

```bash
# Windows (interface padrão: Wi-Fi)
python ares.py

# Linux: informe a sua interface (wlan0, eth0...)
sudo .venv/bin/python ares.py --interface wlan0
```

Captura de pacotes exige privilégios elevados (`sudo` no Linux/macOS, terminal como Administrador no Windows).

A interface padrão, `Wi-Fi`, é o nome comum no **Windows**. No Linux esse nome não existe, então é preciso passar `--interface` (ou `-i`). Para listar as interfaces disponíveis, rode `tshark -D`.

## Estrutura do projeto

```
ares-network-monitor/
├── ares.py                    # entrypoint: captura + estado
├── CLAUDE.md                  # contexto do projeto para agentes de IA
├── requirements.txt
├── pytest.ini
├── tests/                     # testes unitários (pytest)
├── docs/
│   ├── current-output.svg
│   └── design-target.svg
├── .github/
│   └── workflows/
│       └── security-pipeline.yml
├── SECURITY.md
└── LICENSE
```

## Desenvolvimento

O projeto usa Conventional Commits em português (tipo em inglês, descrição em pt-BR) e commits pequenos, revisáveis de forma independente. Cada issue se divide em 2–4 commits. O CI precisa continuar verde no `main`; sem `--no-verify`.

Detalhamento completo das sprints vive nas [Issues](https://github.com/IcaroLopes42/ares-network-monitor/issues) e [Milestones](https://github.com/IcaroLopes42/ares-network-monitor/milestones) do GitHub. Contexto arquitetural e histórico de decisões ficam no [CLAUDE.md](./CLAUDE.md).

## Segurança

Consulte [SECURITY.md](./SECURITY.md) para a política de disclosure. O ARES captura tráfego de rede ao vivo; use apenas em redes que você possui ou está autorizado a monitorar.

## Licença

MIT — veja [LICENSE](./LICENSE).

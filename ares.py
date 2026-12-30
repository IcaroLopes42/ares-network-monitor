import argparse
import pyshark
import asyncio
import threading
import time

INTERFACE = 'Wi-Fi'
estado_rede: dict = {}

# sufixo de domínio → nome comercial do app
ASSINATURAS_APPS: dict[str, str] = {
    "googlevideo.com": "YouTube",
    "youtube.com": "YouTube",
    "ytimg.com": "YouTube",
    "nflxvideo.net": "Netflix",
    "netflix.com": "Netflix",
    "whatsapp.net": "WhatsApp",
    "whatsapp.com": "WhatsApp",
    "spotify.com": "Spotify",
    "scdn.co": "Spotify",
    "discord.com": "Discord",
    "discordapp.com": "Discord",
    "instagram.com": "Instagram",
    "cdninstagram.com": "Instagram",
    "github.com": "GitHub",
}


def identificar_app(dominio: str) -> str | None:
    "Retorna o app cuja assinatura casa com um sufixo do domínio, ou None"
    rotulos = dominio.rstrip(".").lower().split(".")
    # do mais específico ao mais genérico; corta só em '.', nunca no meio
    for i in range(len(rotulos)):
        app = ASSINATURAS_APPS.get(".".join(rotulos[i:]))
        if app:
            return app
    return None

def registrar_ip_novo(ip: str) -> dict:
    "Retorna o schema inicial do estado para um IP recem visto"
    return {"total_pacotes": 0,
             "portas_tcp_destino": set(), 
             "portas_udp_destino": set(),
             "dns_queries": set(),
             "snis": set(),
             "apps": set()
             }

def registrar_app(dominio: str, registro: dict) -> None:
    "Adiciona a apps o app do domínio, se houver assinatura"
    app = identificar_app(dominio)
    if app:
        registro["apps"].add(app)

def atualizar_estado(pacote, estado: dict) -> None:
    try:
        ip = pacote.ip.src
    except AttributeError:
        try:
            ip = pacote.ipv6.src
        except AttributeError:
            return  # ← sem camada IPv4 nem IPv6 (ex.: ARP), ignora

    if ip not in estado:
        estado[ip] = registrar_ip_novo(ip)
    estado[ip]["total_pacotes"] += 1

    try:
        estado[ip]["portas_tcp_destino"].add(int(pacote.tcp.dstport))
    except AttributeError:
        pass  # ← pacote sem camada TCP, segue em frente

    try:
        estado[ip]["portas_udp_destino"].add(int(pacote.udp.dstport))
    except AttributeError:
        pass  # ← pacote sem camada UDP, segue em frente

    try:
        dns = pacote.dns
        # só consultas: respostas têm o resolvedor como ip.src
        # flags_response vem como '0'/'1' ou 'False'/'True' conforme o TShark
        if str(dns.flags_response).lower() not in ("1", "true"):
            dominio = dns.qry_name.rstrip(".").lower()
            estado[ip]["dns_queries"].add(dominio)
            registrar_app(dominio, estado[ip])
    except AttributeError:
        pass  # ← pacote sem camada DNS (ou sem qry_name), segue em frente

    try:
        # server_name só existe no Client Hello, então ip.src é o cliente
        sni = pacote.tls.handshake_extensions_server_name
        dominio = sni.rstrip(".").lower()
        estado[ip]["snis"].add(dominio)
        registrar_app(dominio, estado[ip])
    except AttributeError:
        pass  # ← pacote sem camada TLS (ou sem SNI), segue em frente

    try:
        # QUIC (HTTP/3) embute o TLS na própria camada; não há pacote.tls
        sni = pacote.quic.tls_handshake_extensions_server_name
        dominio = sni.rstrip(".").lower()
        estado[ip]["snis"].add(dominio)
        registrar_app(dominio, estado[ip])
    except AttributeError:
        pass  # ← pacote sem camada QUIC (ou sem SNI), segue em frente

def capturar_trafego(interface):

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    print(f"[*] Iniciando motor de captura na interface: {interface}...")
    captura = pyshark.LiveCapture(interface=interface)
    contador_pacotes = 0
    
    for pacote in captura.sniff_continuously():
        atualizar_estado(pacote, estado_rede)
        contador_pacotes += 1
        # TODO(sprint-3): remover heartbeat ao integrar dashboard rich
        if contador_pacotes % 100 == 0:
            print(f"[ARES] {contador_pacotes} pacotes processados · {len(estado_rede)} IPs únicos")

def ler_argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    "Lê as opções da linha de comando"
    parser = argparse.ArgumentParser(
        description="ARES: monitor de tráfego de rede no terminal.",
        add_help=False,  # o -h padrão do argparse sai em inglês
    )
    opcoes = parser.add_argument_group("opções")
    opcoes.add_argument("-h", "--help", action="help", help="mostra esta ajuda e sai")
    opcoes.add_argument(
        "-i", "--interface",
        default=INTERFACE,
        metavar="NOME",
        help="interface de captura (padrão: %(default)s, nome comum no Windows). "
             "No Linux, informe a sua: wlan0, eth0... Para listar: tshark -D",
    )
    return parser.parse_args(argv)

if __name__ == '__main__':
    argumentos = ler_argumentos()

    # Configura e inicia a Thread em background
    thread_captura = threading.Thread(
        target=capturar_trafego, 
        args=(argumentos.interface,), 
        daemon=True
    )
    thread_captura.start()

    # Mantém o script principal vivo sem consumir CPU
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[*] Encerrando o ARES.")
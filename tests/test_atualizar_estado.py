import pytest

from ares import atualizar_estado

IP = "192.168.0.42"


def registro(**campos) -> dict:
    "Registro esperado para um IP: um pacote e sets vazios, salvo o informado"
    return {
        "total_pacotes": 1,
        "portas_tcp_destino": set(),
        "portas_udp_destino": set(),
        "dns_queries": set(),
        "snis": set(),
        "apps": set(),
        **campos,
    }


# --- IP e portas ---

def test_ip_novo_tcp_grava_porta_como_int(estado, criar_pacote):
    atualizar_estado(criar_pacote(tcp="443"), estado)
    assert estado == {IP: registro(portas_tcp_destino={443})}


def test_ip_novo_udp_grava_porta_como_int(estado, criar_pacote):
    atualizar_estado(criar_pacote(udp="53"), estado)
    assert estado == {IP: registro(portas_udp_destino={53})}


def test_mesma_porta_duas_vezes_gera_uma_entrada(estado, criar_pacote):
    atualizar_estado(criar_pacote(tcp="443"), estado)
    atualizar_estado(criar_pacote(tcp="443"), estado)
    assert estado == {IP: registro(total_pacotes=2, portas_tcp_destino={443})}


def test_pacote_so_com_ip_apenas_conta(estado, criar_pacote):
    atualizar_estado(criar_pacote(), estado)
    assert estado == {IP: registro()}


def test_origem_ipv6(estado, criar_pacote):
    atualizar_estado(criar_pacote(ipv6="fe80::1", tcp="443", sni="github.com"), estado)
    assert estado == {"fe80::1": registro(
        portas_tcp_destino={443}, snis={"github.com"}, apps={"GitHub"})}


def test_pacote_sem_camada_ip_e_ignorado(estado, criar_pacote):
    atualizar_estado(criar_pacote(ip=None), estado)
    assert estado == {}


def test_ips_diferentes_nao_misturam_dados(estado, criar_pacote):
    atualizar_estado(criar_pacote(ip="10.0.0.1", sni="github.com"), estado)
    atualizar_estado(criar_pacote(ip="10.0.0.2", sni="netflix.com"), estado)
    assert estado == {
        "10.0.0.1": registro(snis={"github.com"}, apps={"GitHub"}),
        "10.0.0.2": registro(snis={"netflix.com"}, apps={"Netflix"}),
    }


# --- DNS ---

@pytest.mark.parametrize("flag", ["0", "False"])
def test_consulta_dns_normaliza_e_identifica_app(estado, criar_pacote, flag):
    pacote = criar_pacote(udp="53", dns="RR3.GoogleVideo.com.", resposta=flag)
    atualizar_estado(pacote, estado)
    assert estado == {IP: registro(
        portas_udp_destino={53}, dns_queries={"rr3.googlevideo.com"}, apps={"YouTube"})}


@pytest.mark.parametrize("flag", ["1", "True"])
def test_resposta_dns_nao_grava_dominio_nem_app(estado, criar_pacote, flag):
    pacote = criar_pacote(udp="53", dns="youtube.com", resposta=flag)
    atualizar_estado(pacote, estado)
    assert estado == {IP: registro(portas_udp_destino={53})}


def test_dns_sem_qry_name_nao_quebra(estado, criar_pacote):
    pacote = criar_pacote(udp="53", dns="youtube.com")
    del pacote.dns.qry_name
    atualizar_estado(pacote, estado)
    assert estado == {IP: registro(portas_udp_destino={53})}


# --- SNI ---

def test_sni_normaliza_e_identifica_app(estado, criar_pacote):
    atualizar_estado(criar_pacote(tcp="443", sni="Web.WhatsApp.com."), estado)
    assert estado == {IP: registro(
        portas_tcp_destino={443}, snis={"web.whatsapp.com"}, apps={"WhatsApp"})}


def test_tls_sem_sni_nao_quebra(estado, criar_pacote):
    pacote = criar_pacote(tcp="443", sni="github.com")
    del pacote.tls.handshake_extensions_server_name
    atualizar_estado(pacote, estado)
    assert estado == {IP: registro(portas_tcp_destino={443})}


# --- SNI sobre QUIC ---

def test_quic_normaliza_e_identifica_app(estado, criar_pacote):
    atualizar_estado(criar_pacote(udp="443", quic="WWW.YouTube.com."), estado)
    assert estado == {IP: registro(
        portas_udp_destino={443}, snis={"www.youtube.com"}, apps={"YouTube"})}


def test_quic_com_origem_ipv6(estado, criar_pacote):
    pacote = criar_pacote(ipv6="2001:db8::1", udp="443", quic="www.youtube.com")
    atualizar_estado(pacote, estado)
    assert estado == {"2001:db8::1": registro(
        portas_udp_destino={443}, snis={"www.youtube.com"}, apps={"YouTube"})}


def test_quic_sem_sni_nao_quebra(estado, criar_pacote):
    pacote = criar_pacote(udp="443", quic="www.youtube.com")
    del pacote.quic.tls_handshake_extensions_server_name
    atualizar_estado(pacote, estado)
    assert estado == {IP: registro(portas_udp_destino={443})}


def test_quic_dominio_parecido_fica_cru_e_sem_app(estado, criar_pacote):
    atualizar_estado(criar_pacote(udp="443", quic="evilgooglevideo.com"), estado)
    assert estado == {IP: registro(
        portas_udp_destino={443}, snis={"evilgooglevideo.com"})}


def test_mesmo_dominio_por_tls_e_quic_gera_uma_entrada(estado, criar_pacote):
    atualizar_estado(criar_pacote(tcp="443", sni="www.youtube.com"), estado)
    atualizar_estado(criar_pacote(udp="443", quic="www.youtube.com"), estado)
    assert estado == {IP: registro(
        total_pacotes=2,
        portas_tcp_destino={443},
        portas_udp_destino={443},
        snis={"www.youtube.com"},
        apps={"YouTube"},
    )}


# --- DNS + SNI ---

def test_mesmo_app_por_dns_e_sni_gera_uma_entrada(estado, criar_pacote):
    atualizar_estado(criar_pacote(dns="www.youtube.com"), estado)
    atualizar_estado(criar_pacote(sni="rr3.googlevideo.com"), estado)
    assert estado == {IP: registro(
        total_pacotes=2,
        dns_queries={"www.youtube.com"},
        snis={"rr3.googlevideo.com"},
        apps={"YouTube"},
    )}


def test_dominio_parecido_fica_cru_e_sem_app(estado, criar_pacote):
    atualizar_estado(criar_pacote(dns="evilgooglevideo.com"), estado)
    atualizar_estado(criar_pacote(sni="evilgooglevideo.com"), estado)
    assert estado == {IP: registro(
        total_pacotes=2,
        dns_queries={"evilgooglevideo.com"},
        snis={"evilgooglevideo.com"},
    )}

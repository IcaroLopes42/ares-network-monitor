from types import SimpleNamespace

import pytest

IP_PADRAO = "192.168.0.42"


@pytest.fixture
def estado() -> dict:
    "Estado vazio e isolado por teste, sem tocar no estado_rede global"
    return {}


@pytest.fixture
def criar_pacote():
    "Factory de pacotes falsos; camada não pedida gera AttributeError, como no pyshark"
    def _criar(ip=IP_PADRAO, ipv6=None, tcp=None, udp=None,
               dns=None, resposta="0", sni=None):
        pacote = SimpleNamespace()
        if ipv6 is not None:
            pacote.ipv6 = SimpleNamespace(src=ipv6)
        elif ip is not None:
            pacote.ip = SimpleNamespace(src=ip)
        if tcp is not None:
            pacote.tcp = SimpleNamespace(dstport=tcp)
        if udp is not None:
            pacote.udp = SimpleNamespace(dstport=udp)
        if dns is not None:
            pacote.dns = SimpleNamespace(qry_name=dns, flags_response=resposta)
        if sni is not None:
            pacote.tls = SimpleNamespace(handshake_extensions_server_name=sni)
        return pacote
    return _criar

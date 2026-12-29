import pytest

from ares import identificar_app


@pytest.mark.parametrize("dominio, app", [
    ("googlevideo.com", "YouTube"),
    ("rr3---sn.googlevideo.com", "YouTube"),
    ("web.whatsapp.com", "WhatsApp"),
    ("RR3.GoogleVideo.com", "YouTube"),
    ("googlevideo.com.", "YouTube"),
])
def test_dominio_com_assinatura(dominio, app):
    assert identificar_app(dominio) == app


@pytest.mark.parametrize("dominio", [
    "evilgooglevideo.com",       # sufixo textual, mas fora da fronteira de rótulo
    "googlevideo.com.evil.net",  # assinatura como prefixo, não sufixo
    "example.com",
    "com",
    "",
    ".",
])
def test_dominio_sem_assinatura(dominio):
    assert identificar_app(dominio) is None

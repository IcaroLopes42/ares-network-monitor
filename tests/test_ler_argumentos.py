import pytest

from ares import ler_argumentos


def test_sem_flag_usa_wifi():
    assert ler_argumentos([]).interface == "Wi-Fi"


@pytest.mark.parametrize("flag", ["-i", "--interface"])
def test_flag_define_interface(flag):
    assert ler_argumentos([flag, "wlan0"]).interface == "wlan0"


def test_help_explica_padrao_do_windows_e_linux(capsys, monkeypatch):
    monkeypatch.setenv("COLUMNS", "200")  # evita quebra de linha dentro de "Wi-Fi"
    with pytest.raises(SystemExit) as saida:
        ler_argumentos(["--help"])
    ajuda = capsys.readouterr().out
    assert saida.value.code == 0
    for trecho in ("Wi-Fi", "Windows", "Linux", "wlan0"):
        assert trecho in ajuda

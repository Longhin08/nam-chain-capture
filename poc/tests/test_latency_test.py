import importlib
import sys

import numpy as np
import pytest

from tools.latency_test import (
    channels_for,
    estimate_delays,
    make_click,
    mode_label,
    parse_device,
    summarize,
)


def test_make_click():
    click = make_click(48000)
    assert click.dtype == np.float32
    assert click.ndim == 1
    peaks = np.flatnonzero(click > 0.05)
    assert len(peaks) == 10
    assert np.count_nonzero(click) == 10
    assert np.allclose(click[peaks], 0.8)
    assert np.all(np.diff(peaks) == 24000)


def test_estimate_delays_atraso_480_amostras():
    sent = make_click(48000)
    recorded = np.concatenate([np.zeros(480, dtype=np.float32), sent])
    delays = estimate_delays(sent, recorded, 48000)
    assert len(delays) == 10
    assert all(abs(d - 10.0) <= 0.05 for d in delays)


def test_estimate_delays_com_ruido_e_atraso_240_amostras():
    rng = np.random.default_rng(0)
    sent = make_click(48000)
    recorded = np.concatenate([np.zeros(240, dtype=np.float32), sent])
    recorded = recorded + rng.normal(0, 0.01, recorded.shape).astype(np.float32)
    delays = estimate_delays(sent, recorded, 48000)
    assert len(delays) == 10
    assert all(abs(d - 5.0) <= 0.05 for d in delays)


def test_estimate_delays_gravacao_zerada():
    sent = make_click(48000)
    assert estimate_delays(sent, np.zeros_like(sent), 48000) == []


def test_summarize():
    assert summarize([5, 6, 7]) == {"n": 3, "min": 5, "median": 6, "max": 7}


def test_summarize_vazio_levanta_value_error():
    with pytest.raises(ValueError):
        summarize([])


def test_import_nao_importa_sounddevice(monkeypatch):
    sys.modules.pop("tools.latency_test", None)
    monkeypatch.setitem(sys.modules, "sounddevice", None)
    module = importlib.import_module("tools.latency_test")
    assert module is not None


def test_parse_device():
    assert parse_device("21,17") == (21, 17)
    assert parse_device("17") == 17
    assert parse_device(None) is None
    assert parse_device("") is None


def test_parse_device_invalido():
    for text in ("a,b", "1,2,3", "1,"):
        with pytest.raises(ValueError):
            parse_device(text)


def test_channels_for_dois_dispositivos():
    assert channels_for(
        {"max_input_channels": 2, "max_output_channels": 0},
        {"max_input_channels": 0, "max_output_channels": 2},
    ) == (2, 2)


def test_channels_for_limita_em_dois():
    assert channels_for(
        {"max_input_channels": 1, "max_output_channels": 0},
        {"max_input_channels": 0, "max_output_channels": 8},
    ) == (1, 2)


def test_channels_for_sem_canais():
    with pytest.raises(ValueError, match="entrada"):
        channels_for(
            {"max_input_channels": 0, "max_output_channels": 0},
            {"max_input_channels": 0, "max_output_channels": 2},
        )
    with pytest.raises(ValueError, match="saída"):
        channels_for(
            {"max_input_channels": 2, "max_output_channels": 0},
            {"max_input_channels": 0, "max_output_channels": 0},
        )


def test_mode_label():
    assert mode_label("shared") == "Padrão (shared)"
    assert mode_label("exclusive") == "Rápido (exclusive)"
    assert mode_label("asio") == "Mínimo (ASIO) (asio)"
    with pytest.raises(ValueError):
        mode_label("x")

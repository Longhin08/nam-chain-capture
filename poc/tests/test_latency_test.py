import importlib
import sys

import numpy as np
import pytest

from tools.latency_test import (
    estimate_delays,
    make_click,
    mode_label,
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


def test_mode_label():
    assert mode_label("shared") == "Padrão (shared)"
    assert mode_label("exclusive") == "Rápido (exclusive)"
    assert mode_label("asio") == "Mínimo (ASIO) (asio)"
    with pytest.raises(ValueError):
        mode_label("x")

import importlib
import sys

import numpy as np
import pytest

from tools.latency_test import (
    channels_for,
    estimate_delays,
    make_click,
    mode_label,
    noise_floor_rms,
    parse_device,
    pick_samplerate,
    summarize,
)


def _inicios_de_rajada(sinal, sr):
    acima = np.flatnonzero(np.abs(sinal) > 0)
    inicios = []
    ultimo = -1
    for idx in acima:
        idx = int(idx)
        if not inicios or idx - ultimo > int(0.01 * sr):
            inicios.append(idx)
        ultimo = idx
    return inicios


def test_make_click():
    sr = 48000
    click = make_click(sr)
    assert click.dtype == np.float32
    assert click.ndim == 1
    assert len(click) == int(round(sr * (0.5 + 10 * 0.5)))
    assert np.max(np.abs(click)) <= 0.8 + 1e-6
    assert np.all(click[: int(0.5 * sr)] == 0)
    inicios = _inicios_de_rajada(click, sr)
    assert len(inicios) == 10
    for i, inicio in enumerate(inicios):
        esperado = int(round(sr * (0.5 + i * 0.5)))
        assert abs(inicio - esperado) <= 2
    assert np.array_equal(click, make_click(sr))


def test_estimate_delays_480_amostras_com_ruido():
    sr = 48000
    rng = np.random.default_rng(1)
    sent = make_click(sr)
    recorded = np.concatenate([np.zeros(480, dtype=np.float32), sent])
    recorded = (recorded + rng.normal(0, 0.1, recorded.shape)).astype(np.float32)
    delays = estimate_delays(sent, recorded, sr)
    assert len(delays) == 10
    assert all(abs(atraso - 10.0) <= 0.1 for atraso, _ in delays)


def test_estimate_delays_240_amostras_com_tom_60hz():
    sr = 48000
    sent = make_click(sr)
    recorded = np.concatenate([np.zeros(240, dtype=np.float32), sent])
    t = np.arange(len(recorded)) / float(sr)
    recorded = (recorded + 0.3 * np.sin(2 * np.pi * 60 * t)).astype(np.float32)
    delays = estimate_delays(sent, recorded, sr)
    assert len(delays) == 10
    assert all(abs(atraso - 5.0) <= 0.1 for atraso, _ in delays)


def test_estimate_delays_so_ruido():
    sr = 48000
    rng = np.random.default_rng(2)
    sent = make_click(sr)
    recorded = rng.normal(0, 0.1, len(sent)).astype(np.float32)
    assert estimate_delays(sent, recorded, sr) == []


def test_noise_floor_rms():
    sr = 48000
    rng = np.random.default_rng(3)
    sent = make_click(sr)
    recorded = (sent + rng.normal(0, 0.02, len(sent))).astype(np.float32)
    assert noise_floor_rms(recorded, sr) == pytest.approx(0.02, rel=0.1)


def test_pick_samplerate():
    assert pick_samplerate(
        "shared",
        {"default_samplerate": 44100.0},
        {"default_samplerate": 48000.0},
    ) == 48000
    assert pick_samplerate(
        "exclusive",
        {"default_samplerate": 44100.0},
        {"default_samplerate": 44100.0},
    ) == 44100
    with pytest.raises(ValueError, match="taxas diferentes"):
        pick_samplerate(
            "exclusive",
            {"default_samplerate": 44100.0},
            {"default_samplerate": 48000.0},
        )


def test_summarize():
    assert summarize([(5.0, 10.0), (6.0, 12.0), (7.0, 9.0)]) == {
        "n": 3,
        "min": 5.0,
        "median": 6.0,
        "max": 7.0,
        "confianca_min": 9.0,
    }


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

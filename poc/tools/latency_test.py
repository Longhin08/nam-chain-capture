import argparse
import sys
import time

import numpy as np
from scipy.signal import correlate

MODE_LABELS = {"shared": "Padrão", "exclusive": "Rápido", "asio": "Mínimo (ASIO)"}

CLICK_DURATION_S = 0.02
CLICK_F_START = 1000.0
CLICK_F_END = 8000.0
CLICK_AMPLITUDE = 0.8


def make_click(sr, n_clicks=10, gap_s=0.5, lead_s=0.5):
    total = int(round(sr * (lead_s + n_clicks * gap_s)))
    click = np.zeros(total, dtype=np.float32)
    duration = int(round(sr * CLICK_DURATION_S))
    t = np.arange(duration) / float(sr)
    phase = 2 * np.pi * (
        CLICK_F_START * t
        + (CLICK_F_END - CLICK_F_START) * t * t / (2 * CLICK_DURATION_S)
    )
    burst = CLICK_AMPLITUDE * np.sin(phase) * np.hanning(duration)
    for i in range(n_clicks):
        start = int(round(sr * (lead_s + i * gap_s)))
        end = min(total, start + duration)
        click[start:end] = burst[: end - start]
    return click


def noise_floor_rms(recorded, sr, lead_s=0.5):
    recorded = np.asarray(recorded, dtype=np.float32)
    start = int(round(sr * 0.05))
    end = int(round(sr * lead_s))
    window = recorded[start:end]
    if len(window) == 0:
        return 0.0
    return float(np.sqrt(np.mean(np.square(window))))


def estimate_delays(sent, recorded, sr, gap_s=0.5):
    sent = np.asarray(sent, dtype=np.float32)
    recorded = np.asarray(recorded, dtype=np.float32)
    above = np.flatnonzero(np.abs(sent) > 0.05)
    if len(above) == 0:
        return []
    merge = int(round(sr * 0.05))
    groups = []
    start = prev = int(above[0])
    for idx in above[1:]:
        idx = int(idx)
        if idx > prev + merge:
            groups.append((start, prev))
            start = idx
        prev = idx
    groups.append((start, prev))

    gap = int(round(sr * gap_s))
    delays = []
    for group_start, group_end in groups:
        pos = group_start
        while pos > 0 and sent[pos - 1] != 0:
            pos -= 1
        end = group_end
        while end + 1 < len(sent) and sent[end + 1] != 0:
            end += 1
        template = sent[pos : end + 1]
        window = recorded[pos : min(len(recorded), pos + gap)]
        if len(template) == 0 or len(window) < len(template):
            continue
        corr = correlate(window, template, mode="valid")
        peak = float(np.max(corr))
        confianca = peak / (float(np.median(np.abs(corr))) + 1e-9)
        if confianca < 8:
            continue
        atraso = int(np.argmax(corr)) * 1000.0 / sr
        delays.append((atraso, confianca))
    return delays


def summarize(delays):
    if len(delays) == 0:
        raise ValueError("nenhum atraso medido")
    values = sorted(float(atraso) for atraso, _ in delays)
    confiancas = [float(confianca) for _, confianca in delays]
    n = len(values)
    mid = n // 2
    if n % 2:
        median = values[mid]
    else:
        median = (values[mid - 1] + values[mid]) / 2.0
    return {
        "n": n,
        "min": values[0],
        "median": median,
        "max": values[-1],
        "confianca_min": min(confiancas),
    }


def pick_samplerate(mode, in_info, out_info, default=48000):
    if mode == "exclusive":
        in_rate = int(in_info["default_samplerate"])
        out_rate = int(out_info["default_samplerate"])
        if in_rate != out_rate:
            raise ValueError("entrada e saída com taxas diferentes")
        return in_rate
    return default


def mode_label(mode):
    if mode not in MODE_LABELS:
        raise ValueError(f"modo desconhecido: {mode}")
    return f"{MODE_LABELS[mode]} ({mode})"


def parse_device(text):
    if text is None or not str(text).strip():
        return None
    parts = [p.strip() for p in str(text).split(",")]
    if len(parts) == 1 and parts[0]:
        try:
            return int(parts[0])
        except ValueError:
            pass
    elif len(parts) == 2 and parts[0] and parts[1]:
        try:
            return (int(parts[0]), int(parts[1]))
        except ValueError:
            pass
    raise ValueError("--device: use N ou ENTRADA,SAÍDA")


def channels_for(in_info, out_info):
    n_in = min(2, in_info["max_input_channels"])
    n_out = min(2, out_info["max_output_channels"])
    if n_in <= 0:
        raise ValueError("dispositivo sem canais de entrada")
    if n_out <= 0:
        raise ValueError("dispositivo sem canais de saída")
    return n_in, n_out


def _asio_device(sd, device):
    hostapis = sd.query_hostapis()
    asio_host = None
    for i, host in enumerate(hostapis):
        if "ASIO" in str(host.get("name", "")).upper():
            asio_host = i
            break
    if asio_host is None:
        return device
    devices = sd.query_devices()
    if device is not None:
        try:
            info = devices[device]
        except (IndexError, TypeError):
            info = None
        if info is not None and info.get("hostapi") == asio_host:
            return device
        if info is not None:
            for d in devices:
                if d.get("hostapi") == asio_host and d.get("name") == info.get("name"):
                    return d["index"]
    for d in devices:
        if (
            d.get("hostapi") == asio_host
            and d.get("max_input_channels", 0) > 0
            and d.get("max_output_channels", 0) > 0
        ):
            return d["index"]
    return device


def run(mode, device, buffer, default_sr=48000):
    import sounddevice as sd

    extra_settings = None
    dev = device
    if mode in ("shared", "exclusive"):
        extra_settings = sd.WasapiSettings(
            exclusive=(mode == "exclusive"),
            auto_convert=(mode == "shared"),
        )
    elif mode == "asio":
        if isinstance(device, tuple):
            raise ValueError("ASIO usa um dispositivo só")
        dev = _asio_device(sd, device)
    else:
        raise ValueError(f"modo desconhecido: {mode}")

    if isinstance(dev, tuple):
        in_dev, out_dev = dev
    elif dev is None:
        in_dev, out_dev = sd.default.device
    else:
        in_dev = out_dev = dev
    in_info = sd.query_devices(in_dev)
    out_info = sd.query_devices(out_dev)
    channels = channels_for(in_info, out_info)
    sr = pick_samplerate(mode, in_info, out_info, default_sr)

    sent = make_click(sr)
    recorded = np.zeros_like(sent)
    pos = [0]

    def callback(indata, outdata, frames, time_info, status):
        start = pos[0]
        if start >= len(sent):
            outdata.fill(0)
            return
        end = min(start + frames, len(sent))
        n = end - start
        outdata.fill(0)
        outdata[:n, 0] = sent[start:end]
        recorded[start:end] = indata[:n, 0]
        pos[0] = end

    with sd.Stream(
        samplerate=sr,
        blocksize=buffer,
        latency="low",
        device=dev,
        channels=channels,
        dtype="float32",
        extra_settings=extra_settings,
        callback=callback,
    ):
        while pos[0] < len(sent):
            time.sleep(0.01)

    return sent, recorded, sr


def _list_devices(sd):
    hosts = sd.query_hostapis()
    devices = sd.query_devices()
    for i, host in enumerate(hosts):
        name = str(host.get("name", ""))
        upper = name.upper()
        if "WASAPI" not in upper and "ASIO" not in upper:
            continue
        print(f"host: {name} (índice {i})")
        for d in devices:
            if d.get("hostapi") != i:
                continue
            low_in = d.get("default_low_input_latency", 0.0)
            low_out = d.get("default_low_output_latency", 0.0)
            print(
                f"  [{d.get('index')}] {d.get('name')}  "
                f"canais {d.get('max_input_channels')} in / "
                f"{d.get('max_output_channels')} out  "
                f"buffers mínimos reportados: low in {low_in:.4f}s, "
                f"low out {low_out:.4f}s"
            )
    print(
        "Aparelho USB aparece em dois dispositivos (entrada e saída): "
        "use `--device ENTRADA,SAÍDA`."
    )


def main():
    import sounddevice as sd

    parser = argparse.ArgumentParser(
        description="Mede o atraso de ida e volta (saída + entrada) do aparelho."
    )
    parser.add_argument("--list", action="store_true", help="lista dispositivos WASAPI e ASIO")
    parser.add_argument(
        "--device",
        default=None,
        help="índice do dispositivo ou ENTRADA,SAÍDA",
    )
    parser.add_argument(
        "--buffers",
        default="64,128,256,480",
        help="tamanhos de bloco separados por vírgula",
    )
    parser.add_argument(
        "--modes",
        default="shared,exclusive,asio",
        help="modos separados por vírgula",
    )
    args = parser.parse_args()

    if args.list:
        _list_devices(sd)
        return

    try:
        device = parse_device(args.device)
    except ValueError as exc:
        print(str(exc))
        sys.exit(2)

    host_names = [str(h.get("name", "")).upper() for h in sd.query_hostapis()]
    has_asio = any("ASIO" in n for n in host_names)
    buffers = [int(b.strip()) for b in args.buffers.split(",") if b.strip()]
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]

    for mode in modes:
        if mode == "asio" and not has_asio:
            print("sem driver ASIO instalado")
            continue
        try:
            label = mode_label(mode)
        except ValueError as exc:
            print(str(exc))
            continue
        for buffer in buffers:
            try:
                sent, recorded, sr = run(mode, device, buffer)
            except Exception as exc:
                print(f"{label}  {buffer}  recusado: {exc}")
                continue
            noise = noise_floor_rms(recorded, sr)
            print(f"  ruído antes do 1º clique: RMS {noise:.4f}")
            try:
                delays = estimate_delays(sent, recorded, sr)
                s = summarize(delays)
                linha = (
                    f"{label}  {buffer}  {sr} Hz  "
                    f"{s['min']:.2f} / {s['median']:.2f} / {s['max']:.2f} (ms)  "
                    f"confiança mín {s['confianca_min']:.1f}  n={s['n']} de 10"
                )
                if s["n"] < 5:
                    linha += "  (medida pouco confiável)"
                print(linha)
            except ValueError:
                print(f"{label}  {buffer}  {sr} Hz  sem rajada confiável")

    print(
        "Compartilhado mede o que o PortAudio entrega; `IAudioClient3` "
        "(buffer pequeno no compartilhado) não é testado aqui. "
        "Veja a seção Limites da spec 005."
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""Gera uma trilha instrumental ORIGINAL (sem amostras nem material de terceiros) para vídeos curtos.

Sintetizada por código (numpy): bateria leve, baixo, teclado e melodia simples, 100 BPM por padrão.
O resultado não vem de nenhum banco de músicas: é novo a cada parâmetro e dedicado ao domínio
público (CC0) pelo autor do código. Mesmo assim, OUÇA antes de usar: gosto e qualidade são seus.

  python musica_sintetica.py --saida trilha.wav [--bpm 100] [--duracao 22] [--semente 7]
"""
import argparse
import math
import random
import wave

import numpy as np

SR = 48000


def nota(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def env(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na:
        e[:na] = np.linspace(0, 1, na)
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def tom(freq, dur, tipo="sin", a=0.005, r=0.08, decai=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if tipo == "tri":
        w = 2 / math.pi * np.arcsin(np.sin(2 * math.pi * freq * t))
    else:
        w = np.sin(2 * math.pi * freq * t) + 0.25 * np.sin(4 * math.pi * freq * t) + 0.08 * np.sin(6 * math.pi * freq * t)
    return w * env(n, a, r) * np.exp(-decai * t)


def gerar(bpm, duracao, semente):
    rnd = random.Random(semente)
    beat = 60.0 / bpm
    n = int(duracao * SR)
    L, R = np.zeros(n), np.zeros(n)

    def put(sinal, t, vol=1.0, pan=0.0):
        i = int(t * SR)
        if i >= n:
            return
        seg = sinal[: n - i] * vol
        L[i:i + len(seg)] += seg * (1 - max(0, pan))
        R[i:i + len(seg)] += seg * (1 + min(0, pan))

    acordes = [(60, 64, 67, 36), (55, 59, 62, 43), (57, 60, 64, 45), (53, 57, 60, 41)]   # C G Am F
    penta = [72, 74, 76, 79, 81]                                                           # C pentatônica
    motivo = [0, 2, 4, 2, 3, 2, 1, 0]                                                      # índices na escala
    kick_n = int(0.2 * SR)
    tk = np.arange(kick_n) / SR
    kick = np.sin(2 * math.pi * (45 * tk + 80 * (1 - np.exp(-30 * tk)) / 30)) * np.exp(-14 * tk)
    ruido = np.random.RandomState(semente).randn(n)
    total_beats = int(duracao / beat)
    for b in range(total_beats):
        t = b * beat
        compasso, tempo = divmod(b, 4)
        ac = acordes[compasso % 4]
        suave = 0.45 if compasso == 0 else 1.0            # primeiro compasso mais suave
        if tempo in (0, 2) and compasso > 0:
            put(kick, t, 0.55 * suave)
        if tempo in (1, 3) and compasso > 0:             # estalo leve no 2 e 4
            seg = ruido[int(t * SR): int(t * SR) + int(0.09 * SR)] * np.exp(-40 * np.arange(int(0.09 * SR)) / SR)
            put(np.convolve(seg, [0.5, -0.5], "same"), t, 0.22)
        for meio in (0, 1):                               # chimbal em colcheias
            th = t + meio * beat / 2
            i = int(th * SR)
            seg = ruido[i:i + int(0.03 * SR)] * np.exp(-120 * np.arange(len(ruido[i:i + int(0.03 * SR)])) / SR)
            put(np.diff(np.concatenate([[0], seg])), th, 0.12 * suave, pan=0.3)
        if tempo in (0, 2):                               # baixo
            put(tom(nota(ac[3]), beat * 0.9, "tri", 0.01, 0.1), t, 0.30 * suave)
        if tempo == 3:
            put(tom(nota(ac[3] + 7), beat * 0.45, "tri", 0.01, 0.1), t + beat / 2, 0.20 * suave)
        for meio in (0, 1):                               # teclado nas contratempos
            if (tempo + meio) % 2 == 1 or tempo in (0,):
                tt = t + meio * beat / 2
                if meio == 1 or tempo == 0:
                    for k, m in enumerate(ac[:3]):
                        put(tom(nota(m + 12), beat * 0.5, "sin", 0.004, 0.15, decai=4), tt, 0.085 * suave, pan=-0.25 + 0.25 * k)
        if compasso >= 1 and tempo in (0, 1, 2, 3):       # melodia simples (2 notas por tempo, alternando)
            idx = motivo[(b * 2) % len(motivo)]
            put(tom(nota(penta[idx % 5]), beat * 0.45, "tri", 0.01, 0.12, decai=2), t, 0.11, pan=0.2)
            if tempo % 2 == 1:
                idx2 = motivo[(b * 2 + 1) % len(motivo)]
                put(tom(nota(penta[idx2 % 5]), beat * 0.4, "tri", 0.01, 0.12, decai=2), t + beat / 2, 0.09, pan=0.2)
    # eco curto para dar espaço
    atraso = int(beat * 0.75 * SR)
    L[atraso:] += 0.18 * L[:-atraso]
    d2 = atraso * 2 // 3
    R[d2:] += 0.18 * R[:-d2]
    # filtro passa-baixa suave (média móvel) para tirar aspereza
    k = np.ones(3) / 3
    L, R = np.convolve(L, k, "same"), np.convolve(R, k, "same")
    pico = max(np.abs(L).max(), np.abs(R).max(), 1e-9)
    L, R = L / pico * 0.7, R / pico * 0.7
    return np.stack([L, R], axis=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--bpm", type=float, default=100)
    ap.add_argument("--duracao", type=float, default=22)
    ap.add_argument("--semente", type=int, default=7)
    a = ap.parse_args()
    if not 60 <= a.bpm <= 180 or not 5 <= a.duracao <= 120:
        raise SystemExit("ERRO: use --bpm 60 a 180 e --duracao 5 a 120.")
    audio = gerar(a.bpm, a.duracao, a.semente)
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(a.saida, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print("Trilha original gerada: %s (%.0f BPM, %.0f s). Ouça antes de usar." % (a.saida, a.bpm, a.duracao))


if __name__ == "__main__":
    main()

#!/usr/bin/env python
"""Coloca texto na tela (faixa superior) com tempos definidos num JSON.

Uso:
  python texto_tela.py --video entrada.mp4 --textos textos.json --saida saida.mp4

textos.json, por exemplo:
  [
    {"inicio": 0.0, "fim": 3.0, "texto": "If you can't do this now, how will you do it at 70?"},
    {"inicio": 3.0, "fim": 8.0, "texto": "1. Both knees"}
  ]

Regras de layout (ver padroes.md):
  - Texto no topo (y ~ 180, logo abaixo da faixa de UI), fundo preto semitransparente, letra branca.
  - Tamanho 60 px em 1080 de largura (legível no celular), quebra automática de linha.
  - Um texto por vez: os tempos não podem se sobrepor.
  - Não cobre a faixa de UI do app (topo 150 px e base 400 px ficam livres).

Testado com ffmpeg 9.1 e fonte Arial (C:/Windows/Fonts/arial.ttf).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap

sys.stdout.reconfigure(encoding="utf-8")

FONTE_ORIG = "C:/Windows/Fonts/arial.ttf"  # copiada para a pasta temporária (sem dois-pontos no filtro)


def validar(itens):
    itens = sorted(itens, key=lambda x: x["inicio"])
    for i, it in enumerate(itens):
        if it["fim"] <= it["inicio"]:
            raise SystemExit("Tempo inválido: %r" % it)
        if i and it["inicio"] < itens[i - 1]["fim"]:
            raise SystemExit("Textos se sobrepõem: %r e %r" % (itens[i - 1], it))
    return itens


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--textos", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--tamanho", type=int, default=60)
    ap.add_argument("--y", type=int, default=180)
    ap.add_argument("--largura-linha", type=int, default=26, help="caracteres por linha antes de quebrar")
    args = ap.parse_args()

    itens = validar(json.load(open(args.textos, encoding="utf-8")))
    tmp = tempfile.mkdtemp(prefix="txt_")
    shutil.copy(FONTE_ORIG, os.path.join(tmp, "fonte.ttf"))
    filtros = []
    for i, it in enumerate(itens):
        arq = os.path.join(tmp, "t%02d.txt" % i)
        open(arq, "w", encoding="utf-8").write("\n".join(textwrap.wrap(it["texto"], args.largura_linha)))
        filtros.append(
            "drawtext=fontfile=%s:textfile=%s:fontsize=%d:fontcolor=white:"
            "box=1:boxcolor=black@0.55:boxborderw=24:line_spacing=4:"
            "x=(w-text_w)/2:y=%d:enable='between(t,%.2f,%.2f)'"
            % ("fonte.ttf", os.path.basename(arq), args.tamanho, args.y, it["inicio"], it["fim"])
        )
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", args.video,
           "-vf", ",".join(filtros) if filtros else "null",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "copy", "-movflags", "+faststart", args.saida]
    cmd[cmd.index("-i") + 1] = os.path.abspath(args.video)
    cmd[-1] = os.path.abspath(args.saida)
    r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("ERRO no ffmpeg:", r.stderr[-800:])
        sys.exit(1)
    print("OK — texto aplicado em %d trechos: %s" % (len(itens), args.saida))


if __name__ == "__main__":
    main()

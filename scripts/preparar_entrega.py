#!/usr/bin/env python
"""COMPATIBILIDADE: interface antiga da Moves Method. Repassa para `ugc.py entregar`.

Uso antigo (continua valendo):
  python preparar_entrega.py --raw bruto.mp4 --brief 2 --nivel 3 [--textos textos.json]
  python preparar_entrega.py --raw bruto.mp4 --brief 3 --confirmo-verdade
  python preparar_entrega.py --raw bruto.mp4 --brief 4 --confirmo-alegacao
  python preparar_entrega.py --raw bruto.mp4 --brief 5 --confirmo-verdade --idade 45

Novidade: para qualquer campanha use `python scripts/ugc.py entregar --perfil <id> ...`.
Esta camada só traduz as flags antigas; não tem regra própria.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ugc.cli import main  # noqa: E402


def traduzir(argv):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--brief")
    ap.add_argument("--nivel")
    ap.add_argument("--idade")
    ap.add_argument("--confirmo-verdade", action="store_true")
    ap.add_argument("--confirmo-alegacao", action="store_true")
    ap.add_argument("--sem-aparar", action="store_true")
    novo, resto = ap.parse_known_args(argv)
    out = ["entregar", "--perfil", "movesmethod"]
    if novo.brief:
        out += ["--brief", novo.brief]
    if novo.nivel:
        out += ["--param", "nivel=" + novo.nivel]
    if novo.idade:
        out += ["--param", "idade=" + novo.idade]
    if novo.confirmo_verdade:
        out += ["--confirmo", "verdade"]
    if novo.confirmo_alegacao:
        out += ["--confirmo", "alegacao"]
    # --sem-aparar era o padrão inverso: agora o corte automático é opt-in e conservador.
    return out + resto


if __name__ == "__main__":
    sys.exit(main(traduzir(sys.argv[1:])))

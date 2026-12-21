#!/usr/bin/env python
"""COMPATIBILIDADE: aplica texto na tela num vídeo já pronto, com validação.

  python texto_tela.py --video entrada.mp4 --textos textos.json --saida saida.mp4 [--formato 9:16]

textos.json: [{"inicio": 0.0, "fim": 3.0, "texto": "..."}]  (tempos contam no vídeo de entrada)
Valida tempos, sobreposição, 2 linhas no máximo e área segura (ver ugc/textos.py).
"""
import argparse
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ugc import textos as T  # noqa: E402
from ugc.util import ErroUsuario, sonda  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--textos", required=True)
    ap.add_argument("--saida", required=True)
    ap.add_argument("--formato", default="9:16", choices=sorted(T.SAIDAS))
    ap.add_argument("--fonte")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="txt_")
    try:
        sd = sonda(a.video)
        lay = T.layout(a.formato)
        cartoes, avisos = T.validar(T.carregar(a.textos), sd["duracao"], lay)
        T.aplicar_em_video(a.video, cartoes, lay, a.saida, tmp, a.fonte)
        for av in avisos:
            print("AVISO:", av)
        print("OK — texto aplicado em %d trechos: %s" % (len(cartoes), a.saida))
    except ErroUsuario as e:
        print("ERRO:", e, file=sys.stderr)
        sys.exit(2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()

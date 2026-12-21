"""Texto na tela: validação (tempos, linhas, área segura) e desenho com drawtext.

Os tempos de textos.json contam a partir do início do vídeo JÁ CORTADO (versão final).
"""
import json
import math
import os
import shutil
import textwrap

from .util import ErroUsuario, achar_fonte, ffmpeg

# largura, altura, tamanho padrão da fonte, faixa vertical segura para texto (y_min, y_max)
SAIDAS = {
    "9:16": {"w": 1080, "h": 1920, "tamanho": 60, "y_min": 180, "y_max": 600},
    "4:5": {"w": 1080, "h": 1350, "tamanho": 56, "y_min": 120, "y_max": 480},
    "1:1": {"w": 1080, "h": 1080, "tamanho": 56, "y_min": 90, "y_max": 400},
    "16:9": {"w": 1920, "h": 1080, "tamanho": 54, "y_min": 60, "y_max": 300},
}
TAMANHO_MIN = 44          # o texto reduz até aqui para caber em 2 linhas
LINHAS_MAX = 2
BORDA = 24                # folga da caixa preta
ESPACO_LINHA = 4
MARGEM_LATERAL = 72
FATOR_LARGURA = 0.56      # largura média de um caractere = fator * tamanho da fonte (Arial Bold, conservador)
LEITURA_MIN_S = 1.5       # abaixo disso, avisa que fica difícil de ler


def layout(formato, estilo="caixa", tamanho=None):
    """estilo 'caixa' = fundo preto semitransparente; 'contorno' = texto branco com contorno e sombra (sem caixa)."""
    if formato not in SAIDAS:
        raise ErroUsuario("Formato de saída desconhecido: %s" % formato)
    if estilo not in ("caixa", "contorno"):
        raise ErroUsuario("Estilo de texto desconhecido: %s (use caixa ou contorno)." % estilo)
    lay = dict(SAIDAS[formato], formato=formato, estilo=estilo)
    if tamanho is not None:
        if not 30 <= tamanho <= 120:
            raise ErroUsuario("--tamanho-texto precisa estar entre 30 e 120.")
        lay["tamanho"] = int(tamanho)
    lay["borda"] = BORDA if estilo == "caixa" else 0
    lay["margem"] = MARGEM_LATERAL if estilo == "caixa" else 48
    return lay


def _largura_linha(lay, tamanho):
    return max(8, int((lay["w"] - 2 * lay["margem"] - 2 * lay["borda"]) / (tamanho * FATOR_LARGURA)))


def quebrar(texto, lay, tamanho):
    return textwrap.wrap(texto, _largura_linha(lay, tamanho), break_long_words=False, break_on_hyphens=False)


def altura_caixa(n_linhas, tamanho, borda=BORDA):
    return n_linhas * tamanho + (n_linhas - 1) * ESPACO_LINHA + 2 * borda


def ajustar(texto, lay):
    """Escolhe o maior tamanho (do padrão até TAMANHO_MIN) que cabe em LINHAS_MAX linhas.
    Devolve (tamanho, linhas) ou levanta ErroUsuario se nem o mínimo serve."""
    for tam in range(lay["tamanho"], TAMANHO_MIN - 1, -2):
        linhas = quebrar(texto, lay, tam)
        if 0 < len(linhas) <= LINHAS_MAX and all(len(l) <= _largura_linha(lay, tam) for l in linhas):
            return tam, linhas
    raise ErroUsuario("Texto longo demais para caber em %d linhas na tela (mín. %d px): %r. Encurte o texto."
                      % (LINHAS_MAX, TAMANHO_MIN, texto))


def carregar(caminho):
    if not os.path.isfile(caminho):
        raise ErroUsuario("Arquivo de textos não encontrado: %s" % caminho)
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except ValueError as e:
        raise ErroUsuario("textos.json não é um JSON válido: %s" % e)


def validar(itens, duracao_final, lay):
    """Valida a lista de cartões. Devolve (cartoes_normalizados, avisos). Levanta ErroUsuario
    com TODOS os problemas encontrados."""
    erros, avisos = [], []
    if not isinstance(itens, list) or not itens:
        raise ErroUsuario("textos.json precisa ser uma lista não vazia de cartões "
                          "[{\"inicio\": 0, \"fim\": 3, \"texto\": \"...\"}].")
    norm = []
    for i, it in enumerate(itens, 1):
        nome = "cartão %d" % i
        if not isinstance(it, dict):
            erros.append("%s: precisa ser um objeto" % nome)
            continue
        faltam = [k for k in ("inicio", "fim", "texto") if k not in it]
        if faltam:
            erros.append("%s: campos obrigatórios ausentes: %s" % (nome, ", ".join(faltam)))
            continue
        ini, fim, txt = it["inicio"], it["fim"], it["texto"]
        if isinstance(ini, bool) or isinstance(fim, bool) or not all(isinstance(x, (int, float)) for x in (ini, fim)) \
                or not all(math.isfinite(x) for x in (ini, fim)):
            erros.append("%s: 'inicio' e 'fim' precisam ser números (segundos)" % nome)
            continue
        if not isinstance(txt, str) or not txt.strip():
            erros.append("%s: texto vazio" % nome)
            continue
        txt = " ".join(txt.split())
        if ini < 0:
            erros.append("%s: início negativo (%.2f)" % (nome, ini))
        if fim <= ini:
            erros.append("%s: o fim (%.2f) precisa ser maior que o início (%.2f)" % (nome, fim, ini))
        if fim > duracao_final + 0.05:
            erros.append("%s: termina em %.2f s, mas o vídeo final tem %.2f s (os tempos contam no vídeo já cortado)"
                         % (nome, fim, duracao_final))
        if ini >= duracao_final:
            erros.append("%s: começa em %.2f s, depois do fim do vídeo (%.2f s)" % (nome, ini, duracao_final))
        try:
            tam, linhas = ajustar(txt, lay)
        except ErroUsuario as e:
            erros.append("%s: %s" % (nome, e))
            continue
        y = it.get("y", lay["y_min"])
        if not isinstance(y, (int, float)) or isinstance(y, bool):
            erros.append("%s: 'y' precisa ser número" % nome)
            continue
        alt = altura_caixa(len(linhas), tam, lay["borda"])
        if y < lay["y_min"] or y + alt > lay["y_max"]:
            erros.append("%s: a caixa de texto ocuparia y %d–%d, fora da área segura (y %d–%d)"
                         % (nome, y, y + alt, lay["y_min"], lay["y_max"]))
        if fim - ini < LEITURA_MIN_S:
            avisos.append("%s fica só %.1f s na tela; pode ser rápido demais para ler." % (nome, fim - ini))
        if tam < lay["tamanho"]:
            avisos.append("%s foi reduzido de %d para %d px para caber em %d linhas." % (nome, lay["tamanho"], tam, LINHAS_MAX))
        norm.append({"inicio": float(ini), "fim": float(fim), "texto": txt, "y": int(y),
                     "tamanho": tam, "linhas": linhas, "altura": alt})
    ordem = sorted(norm, key=lambda c: c["inicio"])
    for a, b in zip(ordem, ordem[1:]):
        if b["inicio"] < a["fim"] - 1e-6:
            erros.append("textos se sobrepõem: %r (%.2f–%.2f) e %r (%.2f–%.2f)"
                         % (a["texto"], a["inicio"], a["fim"], b["texto"], b["inicio"], b["fim"]))
    if erros:
        raise ErroUsuario("textos.json inválido:\n- " + "\n- ".join(erros))
    return ordem, avisos


def preparar_filtros(cartoes, lay, tmp, fonte=None):
    """Grava os arquivos de texto em `tmp` e devolve a cadeia drawtext (nomes relativos a `tmp`).
    O ffmpeg precisa rodar com cwd=tmp (evita o problema do 'C:' no filtro, no Windows)."""
    shutil.copy(achar_fonte(fonte), os.path.join(tmp, "fonte.ttf"))
    filtros = []
    for i, c in enumerate(cartoes):
        arq = "t%02d.txt" % i
        with open(os.path.join(tmp, arq), "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(c["linhas"]))
        if lay["estilo"] == "contorno":
            estilo = ("borderw=%d:bordercolor=black@0.95:shadowcolor=black@0.6:shadowx=3:shadowy=3"
                      % max(3, c["tamanho"] // 14))
            y = c["y"]
        else:
            estilo = "box=1:boxcolor=black@0.55:boxborderw=%d" % BORDA
            y = c["y"] + BORDA
        filtros.append(
            "drawtext=fontfile=fonte.ttf:textfile=%s:expansion=none:fontsize=%d:fontcolor=white:%s:line_spacing=%d:"
            "x=(w-text_w)/2:y=%d:enable='between(t,%.3f,%.3f)'"
            % (arq, c["tamanho"], estilo, ESPACO_LINHA, y, c["inicio"], c["fim"]))
    return ",".join(filtros)


def aplicar_em_video(entrada, cartoes, lay, saida, tmp, fonte=None, crf=20):
    """Usa só no CLI de compatibilidade (texto_tela.py)."""
    os.makedirs(tmp, exist_ok=True)
    filtro = preparar_filtros(cartoes, lay, tmp, fonte)
    ffmpeg(["-i", os.path.abspath(entrada), "-vf", filtro, "-c:v", "libx264", "-preset", "medium",
            "-crf", str(crf), "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
            os.path.abspath(saida)], cwd=tmp)

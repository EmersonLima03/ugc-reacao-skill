"""Roteiro de gravação, esqueleto de textos, ficha de briefing, perfil novo e verificação do ambiente."""
import json
import os
import re
import shutil
import sys

from . import perfil as P
from .util import RAIZ, ErroUsuario, achar_fonte, run, sonda


def _alvo(brief):
    return (brief["min"] + brief["max"]) / 2.0


def _cartoes(p, brief, params):
    if not brief.get("cartoes"):
        return None, None
    try:
        esperados, _ = P.cartoes_esperados(p, brief, params, {})
        return esperados, None
    except ErroUsuario as e:
        return None, str(e)


def roteiro(ref, chave, formato, params, falando):
    p = P.carregar(ref)
    chave, brief = P.escolher_brief(p, chave)
    fmts = P.formatos()
    fid = formato or brief.get("formato")
    fmt = fmts.get(fid)
    alvo = _alvo(brief)
    saida = ["# Roteiro de gravação — %s · brief %s (%s)" % (p["marca"], chave, brief.get("titulo", "")), "",
             "Duração final: %s a %s s (alvo ~%.0f s). **Grave 5 a 10 s a mais no começo e no fim.**" % (brief["min"], brief["max"], alvo),
             "Formato: %s%s" % (fmt["nome"] if fmt else "livre", "" if not fmt else " · fala: " + fmt["fala"]), ""]
    if p.get("seguranca_pratica"):
        saida += ["**Segurança:** " + p["seguranca_pratica"], ""]
    esperados, erro = _cartoes(p, brief, params)
    if esperados:
        saida += ["## Cenas (cartões do perfil, na ordem)", "", "| Tempo aprox. | O que fazer | Texto na tela (EN) | Tradução (PT) |", "|---|---|---|---|"]
        n = len(esperados)
        fixo = 3.0
        resto = max(1.0, alvo - 2 * fixo)
        meio = resto / max(1, n - 2) if n > 2 else resto
        t = 0.0
        for k, e in enumerate(esperados):
            d = fixo if k in (0, n - 1) else meio
            fim = min(alvo, t + d)
            acao = "Mostre a ação deste cartão" if not e["cta"] else "Pose final parada, olhando para a câmera"
            if k == 0:
                acao = "Posição inicial, parado, olhando para a câmera"
            saida.append("| %.0f–%.0f s | %s | %s | %s |" % (t, fim, acao, e["en"], e["pt"]))
            t = fim
        saida += ["", "Se não conseguir ou doer, PARE ali, mantenha o momento no vídeo e vá para o cartão final. "
                  "`nivel` (legenda) = último número concluído; `tentado` = último que aparece no vídeo."]
    else:
        if erro:
            saida += ["> Atenção: %s" % erro, ""]
        if fmt:
            saida += ["## Cenas do formato (adapte ao brief)", "", "| Tempo aprox. | O que mostrar | Texto na tela | %s |" % ("Fala" if falando else "(sem fala)"), "|---|---|---|---|"]
            t = 0.0
            for c in fmt["estrutura"]:
                d = alvo * c["pct"] / 100.0
                saida.append("| %.0f–%.0f s | %s | %s | %s |" % (t, t + d, c["mostrar"], c["tela"], c["fala"] if falando else "—"))
                t += d
        else:
            saida.append("Este brief não define cenas; escolha um formato com --formato (veja `ugc.py formatos`).")
        for k in ("cartoes_sugeridos",):
            if brief.get(k):
                saida += ["", "### Textos sugeridos no perfil (NÃO validados: brief incompleto)"]
                for c in brief[k]:
                    saida.append("- %s" % c["en"])
    if p.get("cta_final", {}).get("en"):
        saida += ["", "**Fim obrigatório (texto na tela):** %s" % p["cta_final"]["en"]]
    if fmt and fmt["fala"] in ("opcional", "sim"):
        saida += ["", "**Versão falando / sem falar:** %s" % (
            "a fala é obrigatória neste formato." if fmt["fala"] == "sim" else
            "este formato aceita as duas. Se o brief aceitar texto na tela, não é preciso falar (ainda menos em inglês).")]
    if fmt:
        saida += ["", "## Cuidados"] + ["- " + c for c in fmt["cuidados"]]
    for a in brief.get("avisos", []):
        saida.append("- " + a)
    saida += ["", "## Antes de gravar", "- Celular na vertical, 1080p, 30 fps, parado.", "- Corpo/produto inteiro no quadro, espaço livre no topo para o texto.",
              "- Música: " + (p.get("musica") or {}).get("regra", "só com direito de uso confirmado; sem música também vale."),
              "- Não copie fala, legenda, música ou história de outro criador. Referência serve só para estrutura."]
    return "\n".join(saida) + "\n"


def textos_modelo(ref, chave, params, duracao, estilo="caixa"):
    p = P.carregar(ref)
    chave, brief = P.escolher_brief(p, chave)
    esperados, erro = _cartoes(p, brief, params)
    if erro:
        raise ErroUsuario(erro)
    if not esperados:
        raise ErroUsuario("Este brief não tem cartões obrigatórios no perfil. Escreva o textos.json à mão "
                          "([{\"inicio\":0,\"fim\":3,\"texto\":\"...\"}]).")
    dur = duracao or _alvo(brief)
    n = len(esperados)
    fixo = 3.0
    meio = (dur - 2 * fixo) / (n - 2) if n > 2 else 0
    t, itens = 0.0, []
    for k, e in enumerate(esperados):
        d = fixo if k in (0, n - 1) else meio
        ini, fim = round(t, 2), round(t + d, 2)
        if estilo == "referencia":
            # papéis do estilo referência: cartão com rótulo vira rótulo (topo) + instrução (embaixo)
            if e.get("rotulo"):
                itens.append({"inicio": ini, "fim": fim, "papel": "rotulo", "texto": e["rotulo"]})
                itens.append({"inicio": ini, "fim": fim, "papel": "instrucao", "texto": e["en"]})
            else:
                papel = "final" if (e.get("cta") or e.get("id") == "comentario") else "abertura"
                itens.append({"inicio": ini, "fim": fim, "papel": papel, "texto": e["en"]})
        else:
            itens.append({"inicio": ini, "fim": fim, "texto": e["en"]})
        t += d
    return itens


def perfil_novo(id_, aqui):
    if not P.RE_ID.match(id_ or ""):
        raise ErroUsuario("Id inválido: use letras minúsculas, números, - e _ (até 40).")
    modelo = os.path.join(RAIZ, "campanhas", "_modelo")
    if aqui:
        destino = os.path.join(RAIZ, "campanhas", id_)
    else:
        destino = os.path.join(os.path.expanduser("~"), ".ugc-reacao", "campanhas", id_)
    if os.path.exists(destino):
        raise ErroUsuario("Já existe: %s (nada foi sobrescrito)." % destino)
    os.makedirs(destino)
    with open(os.path.join(modelo, "perfil.json"), encoding="utf-8") as f:
        d = json.load(f)
    d["id"] = id_
    with open(os.path.join(destino, "perfil.json"), "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    shutil.copy(os.path.join(modelo, "ficha.template.md"), os.path.join(destino, "ficha.md"))
    return destino


def ficha_nova(id_):
    p = P.carregar(id_)
    destino = os.path.join(p["_pasta"], "ficha.md")
    if os.path.exists(destino):
        raise ErroUsuario("A ficha já existe: %s (nada foi sobrescrito)." % destino)
    shutil.copy(os.path.join(RAIZ, "campanhas", "_modelo", "ficha.template.md"), destino)
    return destino


def listar_formatos():
    return ["%-30s fala: %-8s %s" % (k, v["fala"], v["nome"]) for k, v in P.formatos().items()]


def verificar():
    linhas, ok = [], True

    def item(nome, bom, detalhe, critico=True):
        nonlocal ok
        if not bom and critico:
            ok = False
        linhas.append("[%s] %s — %s" % ("ok" if bom else ("FALTA" if critico else "opcional"), nome, detalhe))
    v = sys.version_info
    item("Python 3.9+", v >= (3, 9), "%d.%d.%d" % v[:3])
    for prog in ("ffmpeg", "ffprobe"):
        try:
            r = run([prog, "-version"])
            item(prog, r.returncode == 0, (r.stdout.splitlines() or ["?"])[0][:70])
        except ErroUsuario:
            item(prog, False, "não está no PATH (instale o FFmpeg)")
    try:
        r = run(["ffmpeg", "-hide_banner", "-filters"])
        for filt in ("drawtext", "loudnorm", "subtitles", "freezedetect", "sidechaincompress", "afftdn"):
            item("filtro " + filt, re.search(r"\b%s\b" % filt, r.stdout) is not None,
                 "disponível" if re.search(r"\b%s\b" % filt, r.stdout) else "ausente neste ffmpeg (compile com libass/freetype)",
                 critico=filt in ("drawtext", "loudnorm"))
    except ErroUsuario:
        pass
    try:
        item("fonte para texto na tela", True, achar_fonte())
    except ErroUsuario as e:
        item("fonte para texto na tela", False, str(e))
    cs = [os.path.join(os.path.expanduser("~"), ".claude", "skills", "cut-silences"), os.path.join(os.path.dirname(RAIZ), "cut-silences")]
    achou = next((c for c in cs if os.path.isdir(c)), None)
    item("skill cut-silences (opcional)", bool(achou),
         achou or "ausente: sem ela, esperas no MEIO do vídeo não são cortadas automaticamente. "
                  "Use `ugc.py sugerir-cortes` e descreva os cortes em --cortes.", critico=False)
    return ok, linhas


def sugerir_cortes(raw):
    from .entrega import detectar_inatividade
    sd = sonda(raw)
    congelado, silencio = detectar_inatividade(raw, sd)
    saida = ["Vídeo: %.1f s · %s" % (sd["duracao"], "com áudio" if sd["tem_audio"] else "sem áudio"), "",
             "Imagem parada (≥0,7 s):"] + (["  %.1f–%.1f s" % x for x in congelado] or ["  nenhuma"])
    saida += ["", "Silêncio (≥0,5 s, -35 dB):"] + (["  %.1f–%.1f s" % x for x in silencio] or ["  nenhum"])
    saida += ["", "São SUGESTÕES. Silêncio pode ser respiração ou pausa que importa; imagem parada pode ser pose de movimento. "
              "Decida olhando o vídeo e descreva os cortes em --cortes (ou --inicio/--fim)."]
    return "\n".join(saida)

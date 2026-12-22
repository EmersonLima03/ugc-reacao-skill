"""Pipeline de entrega: valida tudo ANTES de exportar, exporta numa pasta temporária,
confere o resultado e só então publica a pasta de entrega (rename atômico).

Nada é postado nem enviado. O pacote nunca diz "pronto": diz o que foi conferido
automaticamente e o que ainda precisa de olho humano.
"""
import datetime as dt
import json
import math
import os
import subprocess
import re
import shutil
import sys
import tempfile
import time

from . import perfil as P
from . import textos as T
from .util import (ErroUsuario, ffmpeg, medir_loudness, medir_loudnorm, parse_tempo, run, sonda)

PRESETS = {"rapido": "veryfast", "normal": "medium", "qualidade": "slow"}
MARGEM_PADRAO = 0.5
CRFS = (20, 24, 28)


# ----------------------------------------------------------------------------- validação de entrada

def validar_data(txt):
    try:
        d = dt.date.fromisoformat(txt)
    except (TypeError, ValueError):
        raise ErroUsuario("--data inválida: %r (use AAAA-MM-DD, ex.: 2026-12-21)." % txt)
    if str(d) != txt:
        raise ErroUsuario("--data inválida: %r (use AAAA-MM-DD)." % txt)
    return txt


def validar_versao(txt):
    if not P.RE_VERSAO.match(str(txt)):
        raise ErroUsuario("--versao inválida: %r (use dois dígitos, ex.: 01)." % txt)
    return txt


def parse_pares(itens, nome):
    out = {}
    for it in itens or []:
        if "=" not in it:
            raise ErroUsuario("%s precisa do formato nome=valor (recebi %r)." % (nome, it))
        k, v = it.split("=", 1)
        k = k.strip()
        if not re.match(r"^[a-z][a-z0-9_]*$", k):
            raise ErroUsuario("%s: nome inválido %r." % (nome, k))
        out[k] = v
    return out


def pasta_segura(base, nome):
    destino = os.path.join(base, nome)
    rb, rd = os.path.realpath(base), os.path.realpath(destino)
    if os.path.dirname(rd) != rb:
        raise ErroUsuario("Nome de pasta de entrega inseguro: %r." % nome)
    return destino


# ----------------------------------------------------------------------------- cortes

def _intervalos(texto, chave_ini, chave_fim, duracao):
    ini = [float(x) for x in re.findall(chave_ini + r":\s*(-?[\d.]+)", texto)]
    fim = [float(x) for x in re.findall(chave_fim + r":\s*([\d.]+)", texto)]
    out = []
    for i, s in enumerate(ini):
        out.append((max(0.0, s), fim[i] if i < len(fim) else duracao))
    return out


def detectar_inatividade(path, sd):
    """Intervalos de imagem congelada e de silêncio (para sugerir cortes; nunca corta sozinho)."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-i", path, "-an",
             "-vf", "freezedetect=n=-50dB:d=0.7", "-f", "null", "-"])
    congelado = _intervalos(r.stderr, r"freeze_start", r"freeze_end", sd["duracao"])
    silencio = []
    if sd["tem_audio"]:
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-i", path, "-vn",
                 "-af", "silencedetect=noise=-35dB:d=0.5", "-f", "null", "-"])
        silencio = _intervalos(r.stderr, r"silence_start", r"silence_end", sd["duracao"])
    return congelado, silencio


def aparar_auto(path, sd, margem):
    """Corte AUTOMÁTICO conservador: só tira o começo/fim onde imagem parada E silêncio coincidem.
    Sem áudio, só a imagem parada. Devolve (inicio, fim, notas)."""
    dur = sd["duracao"]
    congelado, silencio = detectar_inatividade(path, sd)
    notas = []
    ini, fim = 0.0, dur
    lead_f = next((e for s, e in congelado if s <= 0.1), 0.0)
    trail_f = next((s for s, e in reversed(congelado) if e >= dur - 0.1), dur)
    if sd["tem_audio"]:
        lead_s = next((e for s, e in silencio if s <= 0.1), 0.0)
        trail_s = next((s for s, e in reversed(silencio) if e >= dur - 0.1), dur)
        lead, trail = min(lead_f, lead_s), max(trail_f, trail_s)
    else:
        lead, trail = lead_f, trail_f
        notas.append("Sem áudio: o corte automático usou só a imagem parada (menos confiável).")
    if lead - margem >= 0.2:
        ini = lead - margem
    if trail + margem <= dur - 0.2:
        fim = trail + margem
    if ini == 0.0 and fim == dur:
        notas.append("Corte automático não achou começo/fim parados (imagem E som) com segurança; nada foi cortado.")
    else:
        notas.append("Corte automático removeu %.1f s do começo e %.1f s do fim (margem %.1f s). "
                     "CONFIRA os quadros de corte em conferencia/." % (ini, dur - fim, margem))
    return ini, fim, notas


def montar_segmentos(a, sondas):
    raws = a.raw
    segs, notas = [], []
    if a.cortes:
        if a.inicio or a.fim or a.aparar_auto:
            raise ErroUsuario("--cortes não combina com --inicio/--fim/--aparar-auto.")
        try:
            with open(a.cortes, encoding="utf-8") as f:
                dados = json.load(f)
        except (OSError, ValueError) as e:
            raise ErroUsuario("Não consegui ler --cortes: %s" % e)
        if not isinstance(dados, list) or not dados:
            raise ErroUsuario("--cortes precisa ser uma lista não vazia: [{\"raw\":0,\"inicio\":0,\"fim\":5}, ...]")
        for i, d in enumerate(dados, 1):
            idx = d.get("raw", 0) if isinstance(d, dict) else None
            if not isinstance(idx, int) or not 0 <= idx < len(raws):
                raise ErroUsuario("--cortes item %d: 'raw' precisa ser um índice de --raw (0 a %d)." % (i, len(raws) - 1))
            segs.append({"raw": idx, "ini": parse_tempo(d.get("inicio", 0), "inicio"),
                         "fim": parse_tempo(d["fim"], "fim") if "fim" in d else sondas[idx]["duracao"]})
    elif len(raws) == 1:
        sd = sondas[0]
        ini = parse_tempo(a.inicio, "--inicio") if a.inicio is not None else None
        fim = parse_tempo(a.fim, "--fim") if a.fim is not None else None
        if a.aparar_auto and (ini is not None or fim is not None):
            raise ErroUsuario("Use --aparar-auto OU --inicio/--fim, não os dois.")
        if a.aparar_auto:
            ini, fim, notas = aparar_auto(raws[0], sd, a.margem)
        segs.append({"raw": 0, "ini": ini or 0.0, "fim": fim if fim is not None else sd["duracao"]})
    else:
        if a.inicio is not None or a.fim is not None or a.aparar_auto:
            raise ErroUsuario("Com vários --raw, descreva os cortes em --cortes (arquivo JSON).")
        for i, sd in enumerate(sondas):
            segs.append({"raw": i, "ini": 0.0, "fim": sd["duracao"]})
    for i, s in enumerate(segs, 1):
        dur = sondas[s["raw"]]["duracao"]
        if s["ini"] < 0 or s["ini"] >= dur:
            raise ErroUsuario("Corte %d: início %.2f s fora do vídeo (duração %.2f s)." % (i, s["ini"], dur))
        if s["fim"] > dur + 0.05:
            raise ErroUsuario("Corte %d: fim %.2f s passa da duração do vídeo (%.2f s)." % (i, s["fim"], dur))
        s["fim"] = min(s["fim"], dur)
        if s["fim"] - s["ini"] < 0.3:
            raise ErroUsuario("Corte %d: trecho curto demais (%.2f s). Confira --inicio/--fim." % (i, s["fim"] - s["ini"]))
        s["dur"] = s["fim"] - s["ini"]
    return segs, notas


# ----------------------------------------------------------------------------- enquadramento

def filtro_enquadramento(sd, lay, modo, x):
    W, H = lay["w"], lay["h"]
    ar, alvo = sd["largura"] / sd["altura"], W / H
    if abs(ar / alvo - 1) <= 0.02:
        return "scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d" % (W, H, W, H), "ok", None
    desc = "%dx%d (%s)" % (sd["largura"], sd["altura"], "horizontal" if ar > 1 else "vertical")
    if modo == "centro":
        return ("scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d:(iw-ow)*%.3f:(ih-oh)*%.3f"
                % (W, H, W, H, x, x), "recortado",
                "Vídeo %s recortado para %s (modo centro). Parte da imagem foi cortada: confira os quadros." % (desc, lay["formato"]))
    if modo == "barras":
        return ("scale=%d:%d:force_original_aspect_ratio=decrease,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:black"
                % (W, H, W, H), "barras",
                "Vídeo %s com barras pretas: o conteúdo NÃO preenche o quadro %s." % (desc, lay["formato"]))
    raise ErroUsuario(
        "O vídeo é %s e a saída é %s. Opções: (1) regrave na proporção certa; (2) --enquadramento centro "
        "(recorta o centro; pode cortar a ação; use --reenquadrar-x 0..1 para deslocar); (3) --enquadramento barras "
        "(barras pretas; só passa se o perfil permitir)." % (desc, lay["formato"]))


# ----------------------------------------------------------------------------- grafos de filtro

def grafo_video(segs, sondas, lay, modo, x, fps, filtro_texto, srt, margem_topo=0.0):
    partes, rotulos, avisos, preenche = [], [], [], True
    for i, s in enumerate(segs):
        f, estado, av = filtro_enquadramento(sondas[s["raw"]], lay, modo, x)
        if av and av not in avisos:
            avisos.append(av)
        if estado == "barras":
            preenche = False
        if margem_topo > 0:
            # zoom-out com fundo desfocado: abre espaço no topo para o texto não cobrir o rosto
            hfg = int(lay["h"] * (1 - margem_topo) / 2) * 2
            partes.append("[%d:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,%s,setsar=1,fps=%s,split[bs%d][fs%d];"
                          "[bs%d]boxblur=40:6[bb%d];[fs%d]scale=-2:%d,format=yuva420p,geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':a='255*min(1,min(min(X,W-1-X)/50,Y/90))'[ff%d];[bb%d][ff%d]overlay=(W-w)/2:H-h[v%d]"
                          % (s["raw"], s["ini"], s["fim"], f, fps, i, i, i, i, i, hfg, i, i, i, i))
        else:
            partes.append("[%d:v]trim=start=%.3f:end=%.3f,setpts=PTS-STARTPTS,%s,setsar=1,fps=%s[v%d]"
                          % (s["raw"], s["ini"], s["fim"], f, fps, i))
        rotulos.append("[v%d]" % i)
    partes.append("%sconcat=n=%d:v=1:a=0[vc]" % ("".join(rotulos), len(segs)))
    cadeia = [c for c in (filtro_texto, srt) if c]
    partes.append("[vc]%s[vout]" % (",".join(cadeia) if cadeia else "null"))
    return ";".join(partes), avisos, preenche


def _fades(musica, dur):
    f = ""
    if musica.get("fade_in"):
        f += ",afade=t=in:st=0:d=%.2f" % musica["fade_in"]
    if musica.get("fade_out"):
        f += ",afade=t=out:st=%.3f:d=%.2f" % (max(0.0, dur - musica["fade_out"]), musica["fade_out"])
    return f


def grafo_audio(segs, sondas, dur_total, ruido, musica):
    """Devolve (grafo terminado em [ax], tem_voz) ou (None, False) se não há áudio nenhum."""
    tem_voz = any(sondas[s["raw"]]["tem_audio"] for s in segs)
    partes = []
    if tem_voz:
        rot = []
        for i, s in enumerate(segs):
            if sondas[s["raw"]]["tem_audio"]:
                partes.append("[%d:a]atrim=start=%.3f:end=%.3f,asetpts=PTS-STARTPTS,aresample=48000,"
                              "aformat=sample_fmts=fltp:channel_layouts=stereo[a%d]" % (s["raw"], s["ini"], s["fim"], i))
            else:
                partes.append("anullsrc=r=48000:cl=stereo,atrim=duration=%.3f,asetpts=PTS-STARTPTS[a%d]" % (s["dur"], i))
            rot.append("[a%d]" % i)
        partes.append("%sconcat=n=%d:v=0:a=1[ac]" % ("".join(rot), len(segs)))
        partes.append("[ac]%s[voz]" % ("afftdn=nf=-25" if ruido else "anull"))
    if musica:
        idx = musica["indice"]
        partes.append("[%d:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
                      "atrim=duration=%.3f,asetpts=PTS-STARTPTS,volume=%sdB%s[mus]" % (idx, dur_total, musica["volume_db"], _fades(musica, dur_total)))
        if tem_voz:
            partes.append("[voz]asplit[v1][v2]")
            partes.append("[mus][v2]sidechaincompress=threshold=0.05:ratio=8:attack=20:release=300[md]")
            partes.append("[v1][md]amix=inputs=2:duration=first:normalize=0[ax]")
        else:
            partes.append("[mus]anull[ax]")
    elif tem_voz:
        partes.append("[voz]anull[ax]")
    else:
        return None, False
    return ";".join(partes), tem_voz


# ----------------------------------------------------------------------------- conferência

def extrair_quadros(video, itens, pasta):
    os.makedirs(pasta, exist_ok=True)
    feitos = []
    for n, (rotulo, t) in enumerate(itens, 1):
        nome = "%02d_%s.png" % (n, re.sub(r"[^a-z0-9]+", "-", rotulo.lower()).strip("-")[:40])
        try:
            ffmpeg(["-ss", "%.3f" % max(0.0, t), "-i", video, "-frames:v", "1", "-vf", "scale=720:-2",
                    os.path.join(pasta, nome)])
            feitos.append((rotulo, t, nome))
        except ErroUsuario:
            continue
    return feitos


def rotulo_sobre_rosto(a, segs, sondas, lay, fps, cartoes, tmp):
    """Confere, quadro a quadro, se o rótulo do topo (papel 'rotulo') cobre cabeça/cabelo escuro.
    Renderiza o vídeo SEM texto em miniatura (10 quadros/s) e olha a região onde cada rótulo é desenhado.
    Devolve lista de (inicio, fim) em que há algo escuro (cabelo/cabeça) sob o rótulo. Heurística:
    serve para pegar rosto sob o texto; confira também olhando os quadros."""
    rot = [c for c in cartoes if c.get("papel") == "rotulo"]
    if not rot:
        return []
    gv, _, _ = grafo_video(segs, sondas, lay, a.enquadramento, a.reenquadrar_x, fps, "", None, 0.0)
    gv = gv.replace("[vout]", "[vfull]") + ";[vfull]fps=10,scale=216:384,format=gray[vs]"
    entradas = []
    for r in a.raw:
        entradas += ["-i", os.path.abspath(r)]
    cmd = ["ffmpeg", "-y", "-hide_banner", "-nostdin", "-loglevel", "error"] + entradas + [
        "-filter_complex", gv, "-map", "[vs]", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    if os.environ.get("UGC_FFMPEG_THREADS"):
        cmd[6:6] = ["-threads", os.environ["UGC_FFMPEG_THREADS"], "-filter_threads", "1", "-filter_complex_threads", "1"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        raise ErroUsuario("O ffmpeg falhou na checagem do rótulo:\n%s" % r.stderr.decode("utf-8", "replace")[-800:])
    w, h = 216, 384
    esc = lay["w"] / float(w)
    n = len(r.stdout) // (w * h)
    quadros = [r.stdout[i * w * h:(i + 1) * w * h] for i in range(n)]
    ruins = []
    for i, q in enumerate(quadros):
        t = i / 10.0
        for c in rot:
            if c["inicio"] <= t < c["fim"]:
                x0, x1 = int(lay["w"] * 0.34 / esc), int(lay["w"] * 0.66 / esc)
                y0, y1 = int(c["y"] / esc), int((c["y"] + c["tamanho"]) / esc)
                reg = [q[y * w + x0:y * w + x1] for y in range(y0, y1)]
                tot = sum(len(l) for l in reg)
                escuros = sum(1 for l in reg for px in l if px < 70)
                if tot and escuros / tot > 0.06:
                    ruins.append(t)
    grupos = []
    for t in ruins:
        if grupos and t - grupos[-1][1] <= 0.15:
            grupos[-1][1] = t
        else:
            grupos.append([t, t])
    return [(g[0], g[1] + 0.1) for g in grupos]


# ----------------------------------------------------------------------------- principal

def _ler_srt(caminho, dur_final):
    if not os.path.isfile(caminho):
        raise ErroUsuario("Arquivo de legenda não encontrado: %s" % caminho)
    with open(caminho, encoding="utf-8-sig", errors="replace") as f:
        bruto = f.read()
    tempos = re.findall(r"(\d+):(\d\d):(\d\d)[,.](\d{1,3})\s*-->\s*(\d+):(\d\d):(\d\d)[,.](\d{1,3})", bruto)
    if not tempos:
        raise ErroUsuario("O arquivo .srt não tem nenhuma legenda válida.")
    for t in tempos:
        ini = int(t[0]) * 3600 + int(t[1]) * 60 + int(t[2]) + int(t[3].ljust(3, "0")) / 1000
        fim = int(t[4]) * 3600 + int(t[5]) * 60 + int(t[6]) + int(t[7].ljust(3, "0")) / 1000
        if fim <= ini or fim > dur_final + 0.1:
            raise ErroUsuario("Legenda .srt com tempo fora do vídeo final (%.1f s): tempos contam depois do corte." % dur_final)
    return len(tempos)


def entregar(a):
    t0 = time.time()
    # ---- perfil, brief, formato
    p = P.carregar(a.perfil)
    chave, brief = P.escolher_brief(p, a.brief)
    formatos = P.formatos()
    fid = a.formato or brief.get("formato")
    if fid is not None and fid not in formatos:
        raise ErroUsuario("Formato desconhecido: %r. Veja: %s" % (fid, ", ".join(sorted(formatos))))
    fmt = formatos.get(fid, {})
    data = validar_data(a.data or dt.date.today().isoformat())
    versao = validar_versao(a.versao)
    lay = T.layout(a.formato_saida or p.get("formato_saida", "9:16"), a.estilo_texto, a.tamanho_texto, a.fonte, a.escurecer)
    fps = int(p.get("fps", 30))
    aud = dict({"lufs": -14, "tolerancia": 1.0, "true_peak_max": -1.0, "obrigatorio": False}, **(p.get("audio") or {}))
    limite_mb = min(float(a.limite_mb), float(p.get("limite_mb", a.limite_mb))) if a.limite_mb else float(p.get("limite_mb", 60))
    if limite_mb <= 0:
        raise ErroUsuario("--limite-mb precisa ser positivo.")
    if a.preset not in PRESETS:
        raise ErroUsuario("--preset desconhecido: %s" % a.preset)
    if not 0 <= a.reenquadrar_x <= 1:
        raise ErroUsuario("--reenquadrar-x precisa estar entre 0 e 1.")
    if not 0 <= a.margem_topo <= 0.3:
        raise ErroUsuario("--margem-topo precisa estar entre 0 e 0.3.")
    if not 0 <= a.margem <= 5:
        raise ErroUsuario("--margem precisa estar entre 0 e 5 segundos.")
    if not a.raw:
        raise ErroUsuario("Informe o vídeo bruto com --raw.")

    # ---- ficha de briefing
    if p.get("exige_ficha") and not a.sem_ficha:
        st, caminho = P.ficha_status(p)
        if st != "ok":
            raise ErroUsuario(
                "A ficha de briefing desta campanha %s (%s).\nCrie com: python scripts/ugc.py ficha-nova %s\n"
                "e preencha com fatos CONFIRMADOS, inferências e pontos em aberto. "
                "(Para seguir sem ficha, de propósito: --sem-ficha; ficará registrado no pacote.)"
                % ("está ausente" if st == "ausente" else "ainda é o modelo em branco", caminho, p["id"]))

    # ---- confirmações
    exigidas = dict(brief.get("confirmacoes") or {})
    for k, v in (fmt.get("confirmacoes") or {}).items():
        exigidas.setdefault(k, v)
    conhecidas = set(exigidas) | {"texto_proprio"}
    conhecidas |= {i["confirmacao"] for i in (p.get("alegacoes") or {}).get("exigem_confirmacao", [])}
    dadas = set(a.confirmo or [])
    desconhecidas = dadas - conhecidas
    if desconhecidas:
        raise ErroUsuario("Confirmação desconhecida: %s. Válidas neste caso: %s." % (
            ", ".join(sorted(desconhecidas)), ", ".join(sorted(conhecidas))))
    faltam = [k for k in exigidas if k not in dadas]
    if faltam:
        raise ErroUsuario("Faltam confirmações:\n" + "\n".join(
            "- --confirmo %s  ->  %s" % (k, exigidas[k]) for k in faltam) +
            "\nUse só se for verdade. A skill não decide isso por você.")

    # ---- parâmetros, cartões, legenda
    params = P.resolver_parametros(brief, parse_pares(a.param, "--param"))
    subst = parse_pares(a.substituir, "--substituir")
    if subst and "texto_proprio" not in dadas:
        raise ErroUsuario("--substituir exige --confirmo texto_proprio (o texto é verdadeiro e meu).")
    completo = brief.get("completo", True)
    esperados, proibidos = P.cartoes_esperados(p, brief, params, subst) if brief.get("cartoes") else ([], [])
    leg = P.legenda(p, brief, params)
    erros_leg = P.checar_legenda(p, leg, params)
    if erros_leg:
        raise ErroUsuario("Legenda inválida: " + "; ".join(erros_leg))

    # ---- entradas
    sondas = [sonda(r) for r in a.raw]
    avisos = []
    if a.sem_audio:
        for sd in sondas:
            sd["tem_audio"] = False
        avisos.append("Áudio do bruto descartado por você (--sem-audio).")
    for r, sd in zip(a.raw, sondas):
        if sd["rotacao"]:
            avisos.append("%s: rotação de celular %d° aplicada automaticamente (%dx%d efetivo)." % (
                os.path.basename(r), sd["rotacao"], sd["largura"], sd["altura"]))
    segs, notas_corte = montar_segmentos(a, sondas)
    avisos += notas_corte
    dur_final = sum(s["dur"] for s in segs)
    if not brief["min"] <= dur_final <= brief["max"]:
        raise ErroUsuario("A duração após o corte é %.1f s; o brief %s pede %s a %s s. Nada foi exportado. "
                          "Ajuste o corte (--inicio/--fim/--cortes) ou grave de novo." % (dur_final, chave, brief["min"], brief["max"]))
    tem_voz = any(sondas[s["raw"]]["tem_audio"] for s in segs)
    if (fmt.get("exige_audio") or aud.get("obrigatorio")) and not tem_voz and not a.musica_arquivo:
        raise ErroUsuario("Este formato/perfil exige áudio e o bruto não tem. Regrave com áudio.")

    # ---- textos
    cartoes, aviso_txt = [], []
    if (esperados and completo) or not completo:
        if not a.textos:
            raise ErroUsuario("Este brief precisa de textos na tela (--textos textos.json). Gere um esqueleto com:\n"
                              "  python scripts/ugc.py textos-modelo --perfil %s --brief %s %s" % (
                                  p["id"], chave, " ".join("--param %s=%s" % kv for kv in params.items())))
    if a.textos:
        cartoes, aviso_txt = T.validar(T.carregar(a.textos), dur_final, lay)
        avisos += aviso_txt
        if cartoes[0]["inicio"] > 0.5:
            avisos.append("O primeiro texto só entra em %.1f s; o gancho costuma funcionar melhor no começo." % cartoes[0]["inicio"])
        seq = [c["texto"] for c in cartoes if c.get("papel") != "rotulo"]
        rotulos = [c["texto"] for c in cartoes if c.get("papel") == "rotulo"]
        cta = p.get("cta_final") or {}
        erros = []
        if lay["estilo"] == "referencia" and esperados and completo:
            alvo_r = [e["rotulo"] for e in esperados if e.get("rotulo")]
            colapsado = [r.upper() for i, r in enumerate(rotulos) if i == 0 or r.upper() != rotulos[i - 1].upper()]
            if colapsado != [r.upper() for r in alvo_r]:
                erros.append("rótulos do topo (papel 'rotulo') precisam ser, em ordem: %s (veio: %s)"
                             % (" > ".join(alvo_r) or "nenhum", " > ".join(rotulos) or "nenhum"))
        if esperados and completo:
            alvo = [" ".join(e["en"].split()) for e in esperados]
            sem_opc = [" ".join(e["en"].split()) for e in esperados if not e.get("opcional")]
            if seq == sem_opc:
                alvo = sem_opc          # cartões opcionais podem faltar
            if seq != alvo:
                falt = [t for t in alvo if t not in seq]
                extra = [t for t in seq if t not in alvo]
                if falt:
                    erros.append("faltam cartões obrigatórios: " + " | ".join(falt))
                if extra:
                    erros.append("cartões que o perfil não prevê: " + " | ".join(extra))
                if not falt and not extra:
                    erros.append("os cartões estão fora de ordem. Ordem correta: " + " > ".join(alvo))
            for e in esperados:
                if e["cta"] and seq and seq[-1] != " ".join(e["en"].split()):
                    erros.append("o último cartão precisa ser exatamente o CTA: %r" % e["en"])
            for ptxt in proibidos:
                if ptxt in seq:
                    erros.append("o cartão %r não pode aparecer (vai além do número alcançado)." % ptxt)
        elif cta.get("obrigatorio"):
            if not seq or seq[-1] != " ".join(cta["en"].split()):
                erros.append("o último cartão precisa ser exatamente o CTA: %r" % cta["en"])
        if erros:
            raise ErroUsuario("Textos não conferem com o perfil:\n- " + "\n- ".join(erros))
        er_al = P.checar_alegacoes(p, seq + ([leg] if leg else []), dadas)
        if er_al:
            raise ErroUsuario("Alegações/expressões bloqueadas:\n- " + "\n- ".join(er_al))
        if p.get("cta_final", {}).get("obrigatorio") and cartoes[-1]["fim"] < dur_final - 1.0:
            avisos.append("O CTA termina %.1f s antes do fim do vídeo; o ideal é ficar até o final." % (dur_final - cartoes[-1]["fim"]))
    elif leg:
        er_al = P.checar_alegacoes(p, [leg], dadas)
        if er_al:
            raise ErroUsuario("Alegações/expressões bloqueadas:\n- " + "\n- ".join(er_al))

    # ---- legendas, música, IA
    n_srt = 0
    if a.srt:
        if p.get("legendas_srt_permitidas") is False:
            raise ErroUsuario("Este perfil não permite legenda gravada no vídeo (.srt).")
        n_srt = _ler_srt(a.srt, dur_final)
    musica = None
    if a.musica_arquivo:
        if not os.path.isfile(a.musica_arquivo):
            raise ErroUsuario("Arquivo de música não encontrado: %s" % a.musica_arquivo)
        mus = p.get("musica") or {}
        if (mus.get("exigir_nome_se_usada", True) and not a.musica) or (mus.get("exigir_fonte_se_usada", True) and not (a.musica_fonte and a.musica_licenca)):
            raise ErroUsuario("Música só com nome, fonte e licença registrados: use --musica \"nome\", --musica-fonte \"de onde veio\" e "
                              "--musica-licenca \"qual licença\" (e --musica-link se houver). A skill não inventa nome nem confirma direito de uso.")
        musica = {"indice": len(a.raw), "volume_db": a.musica_volume, "nome": a.musica, "fonte": a.musica_fonte,
                  "licenca": a.musica_licenca, "link": a.musica_link or "não informado",
                  "fade_in": a.musica_fade_in, "fade_out": a.musica_fade_out}
    elif a.musica or a.musica_fonte:
        # Nome registrado sem arquivo: a música está na própria gravação ou será colocada no app.
        pass

    # ---- pasta de saída
    base = os.path.abspath(a.saida or os.path.join(os.path.expanduser("~"), "Downloads", p.get("pasta_saida_padrao") or "ugc-entregas"))
    nome = "%s_%s_brief%s_v%s" % (data, p["id"], chave, versao)
    destino = pasta_segura(base, nome)
    destino_np = pasta_segura(base, nome + "__NAO-PRONTO")
    existente = [d for d in (destino, destino_np) if os.path.exists(d)]
    if existente and not a.forcar:
        raise ErroUsuario("A pasta de entrega já existe: %s\nNada foi sobrescrito. Use --versao %02d para uma nova versão "
                          "ou --forcar (a antiga é guardada como *__anterior_*, não apagada)." % (existente[0], int(versao) + 1))
    os.makedirs(base, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".tmp-%s-" % nome, dir=base)
    try:
        resultado = _construir(a, p, chave, brief, fmt, fid, lay, fps, aud, limite_mb, params, subst, esperados, completo, leg, cartoes,
                               segs, sondas, dur_final, tem_voz, musica, n_srt, avisos, dadas, exigidas, nome, data, versao, tmp, t0)
        if os.environ.get("UGC_TESTE_FALHA") == "depois_export":
            raise RuntimeError("falha simulada pelo teste")
        status, criticos = resultado["status"], resultado["criticos"]
        if criticos and not a.permitir_nao_pronto:
            raise ErroUsuario("A entrega NÃO está pronta, nada foi publicado. Problemas críticos:\n- %s\n"
                              "(Para gerar mesmo assim, marcada como NÃO PRONTO: --permitir-nao-pronto.)" % "\n- ".join(criticos))
        alvo = destino_np if criticos else destino
        for d in existente:
            os.replace(d, d + "__anterior_" + time.strftime("%Y%m%d-%H%M%S"))
        os.replace(tmp, alvo)
        resultado["pasta"] = alvo
        return resultado
    finally:
        if os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)


def _construir(a, p, chave, brief, fmt, fid, lay, fps, aud, limite_mb, params, subst, esperados, completo, leg, cartoes,
               segs, sondas, dur_final, tem_voz, musica, n_srt, avisos, dadas, exigidas, nome, data, versao, tmp, t0):
    # ---- filtros
    trabalho = os.path.join(tmp, "_trabalho")
    os.makedirs(trabalho)
    filtro_texto = T.preparar_filtros(cartoes, lay, trabalho, a.fonte) if cartoes else ""
    srt = None
    if a.srt:
        shutil.copy(a.srt, os.path.join(trabalho, "legenda.srt"))
        margem_v = max(40, lay["h"] - int(lay["h"] * 0.78))
        srt = ("subtitles=legenda.srt:original_size=%dx%d:force_style='FontName=Arial,FontSize=%d,Bold=1,"
               "PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=3,Outline=2,Alignment=2,MarginV=%d'"
               % (lay["w"], lay["h"], 48 if lay["w"] < 1500 else 44, margem_v))
    gv, av_enq, preenche = grafo_video(segs, sondas, lay, a.enquadramento, a.reenquadrar_x, fps, filtro_texto, srt, a.margem_topo)
    avisos += av_enq
    if a.margem_topo > 0:
        avisos.append("Vídeo reduzido para %d%% da altura, com fundo desfocado no topo (%d%%), para o texto não cobrir o rosto. "
                      "Confira nos quadros se o corpo continua inteiro e legível." % (round((1 - a.margem_topo) * 100), round(a.margem_topo * 100)))
    if not preenche and not p.get("permite_barras"):
        pass  # vira verificação crítica abaixo
    ga, _ = grafo_audio(segs, sondas, dur_final, a.reduzir_ruido, musica)
    entradas = []
    for r in a.raw:
        entradas += ["-i", os.path.abspath(r)]
    if musica:
        entradas += ["-stream_loop", "-1", "-i", os.path.abspath(a.musica_arquivo)]
    alvo_lufs, tp_max = float(aud["lufs"]), float(aud["true_peak_max"])
    notas_audio = []
    saida_audio = None
    if ga:
        med = medir_loudnorm(ga, entradas, alvo_lufs, tp_max - 0.5, dur_final)
        if med is None:
            notas_audio.append("Áudio mudo ou quase mudo: sem normalização de loudness.")
            saida_audio = ga[:-4] + "[aout]"
        else:
            ln = ("loudnorm=I=%s:TP=%s:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:"
                  "offset=%s:linear=true" % (alvo_lufs, tp_max - 0.5, med["input_i"], med["input_tp"], med["input_lra"],
                                              med["input_thresh"], med["target_offset"]))
            saida_audio = "%s;[ax]%s[aout]" % (ga, ln)
    final = os.path.join(tmp, nome + ".mp4")
    grafo = gv + (";" + saida_audio if saida_audio else "")
    crf_usado = None
    for crf in CRFS:
        args = entradas + ["-filter_complex", grafo, "-map", "[vout]"]
        if saida_audio:
            args += ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        else:
            args += ["-an"]
        args += ["-c:v", "libx264", "-preset", PRESETS[a.preset], "-crf", str(crf), "-pix_fmt", "yuv420p",
                 "-map_metadata", "-1", "-map_chapters", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact",
                 "-flags:a", "+bitexact", "-movflags", "+faststart", "-t", "%.3f" % dur_final, final]
        ffmpeg(args, cwd=trabalho)
        crf_usado = crf
        if os.path.getsize(final) <= limite_mb * 1048576:
            break
    shutil.rmtree(trabalho, ignore_errors=True)
    if crf_usado != CRFS[0]:
        avisos.append("O arquivo passou de %.0f MB; a compressão foi aumentada (CRF %d) para caber." % (limite_mb, crf_usado))

    # ---- conferência técnica do arquivo final
    fin = sonda(final)
    lufs, tp = (medir_loudness(final) if fin["tem_audio"] else (None, None))
    if os.environ.get("UGC_TESTE_LUFS"):
        lufs = float(os.environ["UGC_TESTE_LUFS"])
    sensivel = [k for k in fin["tags"] if re.search(r"location|gps|make|model|com\.apple|software|creation_time", k, re.I)]
    verif = []

    def v(chave_, ok, valor, critico=True):
        verif.append({"item": chave_, "ok": ok, "valor": valor, "critico": critico})
    v("formato_%s" % lay["formato"].replace(":", "x"), (fin["largura"], fin["altura"]) == (lay["w"], lay["h"]),
      "%dx%d" % (fin["largura"], fin["altura"]))
    v("fps", abs(fin["fps"] - fps) < 0.6, "%.2f (alvo %d)" % (fin["fps"], fps))
    v("duracao_no_brief", brief["min"] <= fin["duracao"] <= brief["max"], "%.1f s (brief %s a %s s)" % (fin["duracao"], brief["min"], brief["max"]))
    v("tamanho_ate_limite", fin["tamanho_bytes"] <= limite_mb * 1048576, "%.1f MB (limite %.0f MB)" % (fin["tamanho_bytes"] / 1048576, limite_mb))
    if fin["tem_audio"]:
        v("loudness", lufs is not None and abs(lufs - alvo_lufs) <= float(aud["tolerancia"]),
          ("%.1f LUFS (alvo %s ± %s)" % (lufs, alvo_lufs, aud["tolerancia"])) if lufs is not None else "não medido")
        v("true_peak", tp is not None and tp <= tp_max, ("%.1f dBTP (máx. %s)" % (tp, tp_max)) if tp is not None else "não medido")
    else:
        v("loudness", None, "sem áudio (não se aplica; não conta como aprovado)", critico=False)
    v("metadados_sensiveis_removidos", not sensivel, "nenhum" if not sensivel else ", ".join(sensivel))
    v("conteudo_preenche_quadro", preenche or bool(p.get("permite_barras")),
      "sim" if preenche else "barras pretas")
    if lay["estilo"] == "referencia" and any(c.get("papel") == "rotulo" for c in cartoes):
        ruins = rotulo_sobre_rosto(a, segs, sondas, lay, fps, cartoes, tmp)
        v("rotulo_livre_do_rosto", not ruins,
          "nenhum quadro com cabeça/cabelo sob o rótulo (checado a 10 quadros/s)" if not ruins else
          "rótulo sobre a cabeça em: " + ", ".join("%.1f–%.1f s" % g for g in ruins) + ". Esconda o rótulo nesses trechos (corte o cartão) ou ajuste o corte.")
    criticos = ["%s: %s" % (x["item"], x["valor"]) for x in verif if x["critico"] and x["ok"] is False]
    avisos += notas_audio
    if leg is not None:
        v("legenda_regras_do_perfil", True, "prefixo/palavras/hashtags conferidos", critico=False)
    if cartoes:
        v("textos_validos", True, "%d cartões: sem sobreposição na mesma zona, dentro do vídeo, %s, na área segura (y %d–%d)" % (
            len(cartoes), "zonas do estilo referência" if lay["estilo"] == "referencia" else "até 2 linhas", lay["y_min"], lay["y_max"]), critico=False)
        if esperados and completo:
            v("cartoes_do_perfil_e_cta_exato", True, "conferidos contra o perfil", critico=False)

    # ---- quadros de conferência
    itens = [("inicio", 0.05)]
    for i, c in enumerate(cartoes, 1):
        itens.append(("cartao%d" % i, (c["inicio"] + c["fim"]) / 2))
    itens += [("meio", fin["duracao"] / 2), ("final", max(0.0, fin["duracao"] - 0.15))]
    for k, v_ in parse_pares(a.quadro, "--quadro").items():
        itens.append((k.replace("_", "-"), parse_tempo(v_, "--quadro %s" % k)))
    quadros = extrair_quadros(final, itens, os.path.join(tmp, "conferencia"))

    # ---- resultado e pacote
    if os.environ.get("UGC_TESTE_FALHA") == "antes_pacote":
        raise RuntimeError("falha simulada pelo teste")
    status = ("NÃO PRONTO (problema técnico crítico)" if criticos else
              ("RASCUNHO — brief incompleto no perfil; conferência humana pendente" if not completo else "CONFERÊNCIA HUMANA PENDENTE"))
    info = {"nome": nome, "perfil": p, "chave": chave, "brief": brief, "fmt": fmt, "fid": fid, "lay": lay, "params": params,
            "legenda": leg, "cartoes": cartoes, "esperados": esperados, "completo": completo, "verif": verif, "avisos": avisos,
            "quadros": quadros, "fin": fin, "status": status, "musica": musica, "musica_nome_sem_arquivo": a.musica if not musica else None,
            "ia": a.ia or [], "ruido": a.reduzir_ruido, "n_srt": n_srt, "segs": segs, "a": a, "data": data, "versao": versao,
            "sem_ficha": a.sem_ficha, "confirmacoes": sorted(dadas), "substituicoes": sorted(subst),
            "enquadramento": a.enquadramento, "tem_voz": tem_voz, "lufs": lufs, "tp": tp, "crf": crf_usado,
            "segundos_de_processamento": round(time.time() - t0, 1)}
    escrever_pacote(tmp, info, sondas)
    if a.copiar_bruto:
        os.makedirs(os.path.join(tmp, "bruto"))
        for r in a.raw:
            shutil.copy(r, os.path.join(tmp, "bruto", os.path.basename(r)))
    return {"status": status, "criticos": criticos, "verificacoes": verif, "avisos": avisos, "final": final,
            "nome": nome, "duracao": fin["duracao"], "quadros": [q[2] for q in quadros]}


# ----------------------------------------------------------------------------- pacote

def _marca(ok):
    return {True: "[x]", False: "[FALHOU]", None: "[n/a]"}[ok]


def nao_verificado(i):
    p, a = i["perfil"], i["a"]
    itens = [
        "Se o texto em inglês está correto e natural (a skill só compara com os textos do perfil; texto livre não é revisado por ela).",
        "Se algum texto cobre o corpo ou o rosto (só a posição geométrica foi calculada; olhe os quadros).",
        "Se o movimento/ação aparece completo e se a falha/tentativa foi mantida quando o brief pede.",
        "Se o áudio realmente soa bem e se a fala não foi alterada pelos cortes (só os números foram medidos).",
        "Se o briefing mudou desde que o perfil foi escrito (confira o documento atual da marca).",
        "Se o upload é aceito pela plataforma e se as regras da plataforma/marca de hoje são estas.",
        "Veracidade do que aparece e é dito (isso é sua responsabilidade).",
    ]
    if i["musica"] or i["musica_nome_sem_arquivo"]:
        itens.append("Direito de uso da música (só o nome/fonte que você informou foi registrado).")
    if i["enquadramento"] == "centro":
        itens.append("Se o recorte central manteve a ação dentro do quadro.")
    if any("Corte automático" in x for x in i["avisos"]):
        itens.append("Se o corte automático não tirou nenhuma ação visível (veja os quadros de corte).")
    if i["sem_ficha"]:
        itens.append("A ficha de briefing foi dispensada com --sem-ficha: fatos da campanha não foram conferidos contra uma ficha.")
    if not i["completo"]:
        itens.append("O perfil deste brief está incompleto: os cartões obrigatórios NÃO foram validados (só o CTA).")
    return itens


def escrever_pacote(pasta, i, sondas):
    p, b = i["perfil"], i["brief"]
    linhas = []
    w = linhas.append
    w("# Pacote de entrega — %s" % i["nome"])
    w("")
    w("**Status: %s**" % i["status"])
    w("Este pacote NÃO afirma que o vídeo está pronto para postar: veja as seções 6 e 7.")
    w("")
    w("- Campanha: %s · Brief %s (%s) · Formato: %s" % (p["marca"], i["chave"], b.get("titulo", ""), (i["fmt"] or {}).get("nome", i["fid"] or "—")))
    w("- Data %s · versão %s · duração %.1f s · saída %s" % (i["data"], i["versao"], i["fin"]["duracao"], i["lay"]["formato"]))
    w("- Parâmetros: %s" % (", ".join("%s=%s" % kv for kv in i["params"].items()) or "nenhum"))
    w("- Confirmações dadas por você: %s" % (", ".join(i["confirmacoes"]) or "nenhuma"))
    w("")
    w("## 1. Envio")
    w("- Plataforma: %s" % p.get("plataforma_envio", "—"))
    w("- Caminho: %s" % p.get("caminho_upload", "—"))
    w("- Regra de postagem: %s" % p.get("regra_postagem", "—"))
    w("")
    w("## 2. Legenda (copiar e colar)")
    w("```" if i["legenda"] else "(este brief não define legenda; escreva a sua, com a divulgação exigida)")
    if i["legenda"]:
        w(i["legenda"])
        w("```")
    w("")
    w("## 3. Textos na tela (EN) e tradução para conferência (PT)")
    if i["cartoes"]:
        trad = {e["en"]: e["pt"] for e in i["esperados"]}
        for n, c in enumerate(i["cartoes"], 1):
            w("%d. [%.1f–%.1f s, %d px] EN: %s" % (n, c["inicio"], c["fim"], c["tamanho"], c["texto"]))
            w("   PT: %s" % trad.get(c["texto"], "(sem tradução registrada: confira você)"))
        w("")
        w("Os tempos contam no vídeo JÁ CORTADO. Cartões menores que o padrão foram reduzidos para caber em 2 linhas.")
    else:
        w("Nenhum texto aplicado.")
    if i["substituicoes"]:
        w("Cartões com texto próprio (você confirmou que é verdadeiro): %s" % ", ".join(i["substituicoes"]))
    w("")
    w("## 4. Áudio, música e processamento")
    if i["musica"]:
        m = i["musica"]
        w("- Música: **%s**" % m["nome"])
        w("  - Fonte: %s" % m["fonte"])
        w("  - Link: %s" % m["link"])
        w("  - Licença: %s" % m["licenca"])
        w("  - Volume %s dB antes da normalização; fade-in %ss, fade-out %ss." % (m["volume_db"], m["fade_in"], m["fade_out"]))
        w("  - Texto para a nota de envio: \"Música: %s (%s; licença: %s; %s).\"" % (m["nome"], m["fonte"], m["licenca"], m["link"]))
    elif i["musica_nome_sem_arquivo"]:
        w("- Música (informada por você, não mixada pela skill): %s" % i["musica_nome_sem_arquivo"])
    else:
        w("- Sem música.")
    w("- Regra de música do perfil: %s" % (p.get("musica") or {}).get("regra", "—"))
    w("- Áudio do bruto: %s." % ("descartado por você (--sem-audio); vídeo final sem áudio" if i["a"].sem_audio else ("com áudio" if i["tem_voz"] else "sem áudio")))
    if i["ruido"]:
        w("- Redução de ruído aplicada (filtro afftdn, processamento de sinal): ouça o resultado.")
    w("- Uso de IA declarado: %s" % ("; ".join(i["ia"]) if i["ia"] else "nenhum (nenhuma transcrição, geração ou limpeza por IA foi usada pela skill)"))
    if i["n_srt"]:
        w("- Legendas gravadas no vídeo: %d (arquivo .srt seu; confira a sincronia nos quadros)." % i["n_srt"])
    w("")
    w("## 5. Cortes")
    for s in i["segs"]:
        w("- %s: %.2f–%.2f s" % (os.path.basename(i["a"].raw[s["raw"]]), s["ini"], s["fim"]))
    w("")
    w("## 6. Conferido automaticamente (números, não qualidade)")
    for x in i["verif"]:
        w("- %s %s — %s%s" % (_marca(x["ok"]), x["item"], x["valor"], "" if x["critico"] else " (informativo)"))
    w("")
    w("## 6b. Para conferir olhando (NADA abaixo foi conferido pela skill)")
    for rot, t, arq in i["quadros"]:
        w("- [ ] `conferencia/%s` — %s (%.1f s)" % (arq, rot, t))
    w("- [ ] Texto não cobre rosto/corpo · [ ] ortografia · [ ] ação completa · [ ] falha mantida · [ ] CTA final legível")
    w("")
    w("## 7. Não verificado")
    for x in nao_verificado(i):
        w("- " + x)
    w("")
    w("## 8. Avisos")
    for x in (i["avisos"] or ["nenhum"]):
        w("- " + x)
    for x in b.get("avisos", []):
        w("- (perfil) " + x)
    if p.get("seguranca_pratica"):
        w("- Segurança: " + p["seguranca_pratica"])
    w("")
    w("## 9. Checklist da campanha (você marca)")
    for x in p.get("checklist_extra", []):
        w("- [ ] " + x)
    w("- [ ] Nada copiado de referência (fala, legenda, música, história)")
    w("- [ ] Nenhuma alegação além do que foi confirmado")
    w("")
    with open(os.path.join(pasta, "pacote.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    if i["legenda"]:
        with open(os.path.join(pasta, "legenda.txt"), "w", encoding="utf-8") as f:
            f.write(i["legenda"] + "\n")
    if i["cartoes"]:
        with open(os.path.join(pasta, "textos.json"), "w", encoding="utf-8") as f:
            json.dump([{k: c[k] for k in ("inicio", "fim", "texto", "y", "tamanho", "papel") if k in c} for c in i["cartoes"]],
                      f, ensure_ascii=False, indent=2)
    with open(os.path.join(pasta, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump({"perfil": p["id"], "brief": i["chave"], "formato": i["fid"], "parametros": i["params"],
                   "brutos": [os.path.basename(r) for r in i["a"].raw],
                   "cortes": [{"raw": s["raw"], "inicio": round(s["ini"], 3), "fim": round(s["fim"], 3)} for s in i["segs"]],
                   "enquadramento": i["enquadramento"], "confirmacoes": i["confirmacoes"]}, f, ensure_ascii=False, indent=2)
    with open(os.path.join(pasta, "checagem.json"), "w", encoding="utf-8") as f:
        json.dump({"status": i["status"], "verificacoes": i["verif"], "avisos": i["avisos"],
                   "nao_verificado": nao_verificado(i), "final": {k: v for k, v in i["fin"].items() if k != "tags"},
                   "loudness_lufs": i["lufs"], "true_peak_dbtp": i["tp"], "crf": i["crf"]},
                  f, ensure_ascii=False, indent=2)

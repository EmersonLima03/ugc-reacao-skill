"""Utilidades de ffmpeg/ffprobe, medição de áudio e erros amigáveis."""
import json
import math
import os
import re
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ErroUsuario(Exception):
    """Erro esperado, com mensagem pensada para o usuário (sem traceback)."""


def run(cmd, cwd=None):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", cwd=cwd)
    except FileNotFoundError:
        raise ErroUsuario("Programa não encontrado: %s. Instale o FFmpeg e coloque ffmpeg e ffprobe no PATH "
                          "(rode `python scripts/ugc.py verificar`)." % cmd[0])


def ffmpeg(args, cwd=None):
    """Roda ffmpeg; em erro levanta ErroUsuario com o final do log."""
    extra = []
    if os.environ.get("UGC_FFMPEG_THREADS"):  # PC com pouca memória livre: menos threads = menos memória
        n = os.environ["UGC_FFMPEG_THREADS"]
        extra = ["-threads", n, "-filter_threads", "1", "-filter_complex_threads", "1"]
    r = run(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-loglevel", "error"] + extra + args, cwd=cwd)
    if r.returncode != 0:
        raise ErroUsuario("O ffmpeg falhou:\n%s" % r.stderr[-1200:].strip())
    return r


def _rotacao(stream):
    rot = None
    for sd in stream.get("side_data_list") or []:
        if "rotation" in sd:
            rot = sd["rotation"]
    if rot is None:
        rot = (stream.get("tags") or {}).get("rotate")
    try:
        return int(round(float(rot))) if rot is not None else 0
    except (TypeError, ValueError):
        return 0


def sonda(path):
    """Lê um arquivo de vídeo. Largura/altura já consideram a rotação do celular."""
    if not os.path.isfile(path):
        raise ErroUsuario("Arquivo não encontrado: %s" % path)
    r = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path])
    if r.returncode != 0:
        raise ErroUsuario("O ffprobe não conseguiu ler %s. O arquivo está corrompido ou não é um vídeo?\n%s"
                          % (path, r.stderr.strip()[-400:]))
    try:
        d = json.loads(r.stdout or "{}")
    except ValueError:
        raise ErroUsuario("Resposta inválida do ffprobe para %s." % path)
    streams = d.get("streams") or []
    v = next((s for s in streams if s.get("codec_type") == "video"
              and not (s.get("disposition") or {}).get("attached_pic")), None)
    if v is None:
        raise ErroUsuario("O arquivo %s não tem faixa de vídeo (é só áudio ou imagem?)." % path)
    fmt = d.get("format") or {}
    try:
        duracao = float(fmt.get("duration") or v.get("duration"))
    except (TypeError, ValueError):
        duracao = float("nan")
    if not math.isfinite(duracao) or duracao <= 0:
        raise ErroUsuario("Duração inválida em %s (ffprobe devolveu %r)." % (path, fmt.get("duration")))
    w, h = int(v.get("width") or 0), int(v.get("height") or 0)
    if w <= 0 or h <= 0:
        raise ErroUsuario("Resolução inválida em %s." % path)
    rot = _rotacao(v)
    if abs(rot) % 180 == 90:
        w, h = h, w
    try:
        num, den = (v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1").split("/")
        fps = float(num) / float(den or 1)
    except (ValueError, ZeroDivisionError):
        fps = 0.0
    tags = {}
    tags.update(fmt.get("tags") or {})
    for s in streams:
        for k, val in (s.get("tags") or {}).items():
            tags["%s:%s" % (s.get("codec_type"), k)] = val
    return {
        "duracao": duracao,
        "tamanho_bytes": int(fmt.get("size") or os.path.getsize(path)),
        "largura": w, "altura": h, "rotacao": rot, "fps": round(fps, 2),
        "tem_audio": any(s.get("codec_type") == "audio" for s in streams),
        "tags": tags,
    }


def parse_tempo(txt, nome="tempo"):
    """Aceita 12.5, 0:12.5 ou 1:02:03."""
    try:
        partes = [float(p) for p in str(txt).strip().split(":")]
    except ValueError:
        raise ErroUsuario("%s inválido: %r (use segundos, MM:SS ou HH:MM:SS)." % (nome, txt))
    if not 1 <= len(partes) <= 3 or any(p < 0 or not math.isfinite(p) for p in partes):
        raise ErroUsuario("%s inválido: %r." % (nome, txt))
    total = 0.0
    for p in partes:
        total = total * 60 + p
    return total


def achar_fonte(preferida=None):
    candidatos = [preferida] if preferida else []
    candidatos += [
        "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for c in candidatos:
        if c and os.path.isfile(c):
            return c
    raise ErroUsuario("Nenhuma fonte TrueType encontrada. Passe uma com --fonte caminho.ttf.")


def medir_loudness(path):
    """Devolve (LUFS integrado, true peak dBFS) do áudio do arquivo, ou (None, None)."""
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn",
             "-af", "ebur128=peak=true", "-f", "null", "-"])
    resumo = r.stderr.split("Summary:")[-1]
    i = re.findall(r"I:\s+(-?\d+\.\d+|-inf)\s+LUFS", resumo)
    p = re.findall(r"Peak:\s+(-?\d+\.\d+|-inf)\s+dBFS", resumo)

    def num(x):
        return None if (not x or x[-1] == "-inf") else float(x[-1])
    return num(i), num(p)


def medir_loudnorm(grafo_entrada, entradas, alvo, tp, dur, lra=11):
    """1ª passada do loudnorm: devolve o dict de medições, ou None se o áudio é mudo."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-nostdin"] + entradas + [
        "-filter_complex", "%s;[ax]loudnorm=I=%s:TP=%s:LRA=%s:print_format=json[mx]" % (grafo_entrada, alvo, tp, lra),
        "-map", "[mx]", "-t", "%.3f" % dur, "-f", "null", "-"]
    r = run(cmd)
    if r.returncode != 0:
        raise ErroUsuario("Falha ao medir o áudio:\n%s" % r.stderr[-800:])
    m = re.findall(r"\{[^{}]*\}", r.stderr, re.S)
    if not m:
        return None
    try:
        d = json.loads(m[-1])
        if d.get("input_i") in ("-inf", "inf", None):
            return None
        return {k: d[k] for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}
    except (ValueError, KeyError):
        return None

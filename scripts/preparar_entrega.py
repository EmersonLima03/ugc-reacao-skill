#!/usr/bin/env python
"""Prepara um vídeo da campanha Moves Method para envio na SideShift.

Faz, nesta ordem:
  1. Confere o arquivo bruto (vertical, duração do brief, áudio).
  2. Corta silêncio e espera só no começo e no fim (miolo: usar cut-silences).
  3. Exporta 1080x1920, 30 fps, H.264 + AAC, loudness -14 LUFS, faststart.
  4. Confere o arquivo final (tamanho, resolução, duração, loudness).
  5. Cria a pasta de entrega com o MP4, pacote.md (legenda pronta + textos
     em inglês e tradução + checklist) e checagem.json.

Não posta nada. Não envia nada para a SideShift.

Uso (PowerShell ou bash):
  python preparar_entrega.py --raw bruto.mp4 --brief 2 --nivel 3 [--textos textos.json]
  python preparar_entrega.py --raw bruto.mp4 --brief 1 --nivel 4
  python preparar_entrega.py --raw bruto.mp4 --brief 3 --confirmo-verdade
  python preparar_entrega.py --raw bruto.mp4 --brief 4 --confirmo-alegacao
  python preparar_entrega.py --raw bruto.mp4 --brief 5 --confirmo-verdade --idade 45

Saída padrão: ~/Downloads/movesmethod-entregas/<data>_brief<N>_v<VV>/
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")

SAIDA_PADRAO = os.path.join(os.path.expanduser("~"), "Downloads", "movesmethod-entregas")

# Duração (s) de cada brief, conforme o documento da campanha.
BRIEFS = {
    1: {"nome": "Squat levels", "min": 30, "max": 45},
    2: {"nome": "Get up off the floor 3 ways", "min": 15, "max": 25},
    3: {"nome": "I'll be honest", "min": 30, "max": 45},
    4: {"nome": "Better than a walk", "min": 20, "max": 30},
    5: {"nome": "My hips move like I'm 80", "min": 20, "max": 30},
}

FIM_OBRIGATORIO_EN = "Watch the free Movesmethod training through the link in my bio."

# Legendas copiadas do documento. [number] e [age] são preenchidos pelos argumentos.
LEGENDAS = {
    1: "#ad I got to level [number] of these 5 Movesmethod squat levels. Where do you fail? Save this and try it tomorrow. #movesmethod",
    2: "#ad If you can't do this now, how will you do it at 70? I got to number [number], and I'm learning the rest with Movesmethod. Which one gets you? #movesmethod",
    3: "#ad I'll be honest, I have so many stretching videos saved, and I'm still stiff. This is what I learned from the free Movesmethod training. Are you stiff too? #movesmethod",
    4: "#ad In a small 2024 study, 10 squats every 45 minutes did more for blood sugar than one 30 minute walk. Most people do them wrong, so watch the free Movesmethod training first. How long can you sit like this? #movesmethod",
    5: "#ad I'm [age], and my hips move like I'm 80. Can you do this with no hands? Save this and try it tomorrow. #movesmethod",
}

# Textos de tela e fala em inglês, com tradução para conferência.
TELA = {
    1: [
        ("How many squat levels can you pass?", "Quantos níveis de agachamento você consegue passar?"),
        ("Level 1: Deep squat, hold 5 seconds", "Nível 1: agachamento profundo, segure 5 segundos"),
        ("Level 2: Horse stance", "Nível 2: postura de cavalo"),
        ("Level 3: Toe squat", "Nível 3: agachamento na ponta dos pés"),
        ("Level 4: Side to side squat", "Nível 4: agachamento lateral"),
        ("Level 5: Sit on the floor, no hands", "Nível 5: sentar no chão, sem mãos"),
        ("Which level did you get to? Tell me in the comments.", "Até qual nível você chegou? Me conta nos comentários."),
        (FIM_OBRIGATORIO_EN, "Assista ao treinamento gratuito Movesmethod pelo link na bio."),
    ],
    2: [
        ("If you can't do this now, how will you do it at 70?", "Se você não consegue fazer isso agora, como vai fazer aos 70?"),
        ("1. Both knees", "1. Com os dois joelhos"),
        ("2. One knee", "2. Com um joelho"),
        ("3. No hands, no knees", "3. Sem mãos e sem joelhos"),
        ("I'm learning how with the free Movesmethod training. Link in my bio.", "Estou aprendendo com o treinamento gratuito Movesmethod. Link na bio."),
    ],
    3: [
        ("Okay, I'll be honest.", "Ok, vou ser sincero."),
        ("I have so many stretching videos saved, and I'm still stiff.", "Tenho muitos vídeos de alongamento salvos e ainda estou rígido."),
        (FIM_OBRIGATORIO_EN, "Assista ao treinamento gratuito Movesmethod pelo link na bio."),
    ],
    4: [
        ("10 squats every 45 minutes did more for blood sugar than one 30 minute walk.", "10 agachamentos a cada 45 minutos fizeram mais pela glicemia do que uma caminhada de 30 minutos (FONTE A CONFIRMAR)."),
        (FIM_OBRIGATORIO_EN, "Assista ao treinamento gratuito Movesmethod pelo link na bio."),
    ],
    5: [
        ("I'm [age], and my hips move like I'm 80.", "Tenho [idade] anos e meu quadril se move como se eu tivesse 80. (SÓ SE FOR VERDADE)"),
        ("Sit on the floor, switch sides with your hands behind you.", "Sente no chão e troque de lado com as mãos atrás do corpo."),
        (FIM_OBRIGATORIO_EN, "Assista ao treinamento gratuito Movesmethod pelo link na bio."),
    ],
}


def run(cmd, check=True):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=check)


def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "format=duration,size:stream=codec_type,width,height,r_frame_rate",
               "-of", "json", path]).stdout
    d = json.loads(out)
    video = next((s for s in d["streams"] if s.get("codec_type") == "video"), None)
    audio = any(s.get("codec_type") == "audio" for s in d["streams"])
    num, den = (video["r_frame_rate"].split("/") + ["1"])[:2]
    fps = float(num) / float(den or 1)
    return {
        "duracao": float(d["format"]["duration"]),
        "tamanho_bytes": int(d["format"]["size"]),
        "largura": int(video["width"]),
        "altura": int(video["height"]),
        "fps": round(fps, 2),
        "tem_audio": audio,
    }


def detectar_silencio(path, duracao):
    """Devolve (inicio_do_som, fim_do_som) em segundos, ou None se não há som."""
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
               "-af", "silencedetect=noise=-35dB:d=0.3", "-f", "null", "-"], check=False).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    inicio = 0.0
    if starts and starts[0] <= 0.05 and ends:
        inicio = ends[0]
    fim = duracao
    if len(starts) > len(ends):  # silêncio que termina no fim do arquivo
        fim = starts[-1] if starts[-1] > 0.05 else duracao
        if fim <= inicio:
            return None
    if inicio >= fim:
        return None
    return inicio, fim


def medir_loudness(path):
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path,
               "-af", "ebur128=peak=true", "-f", "null", "-"], check=False).stderr
    achados = re.findall(r"I:\s+(-?\d+\.\d+) LUFS", err)
    return float(achados[-1]) if achados else None


def main():
    ap = argparse.ArgumentParser(description="Prepara um vídeo Moves Method para envio")
    ap.add_argument("--raw", required=True, help="vídeo bruto (vertical de preferência)")
    ap.add_argument("--brief", required=True, type=int, choices=sorted(BRIEFS))
    ap.add_argument("--nivel", type=int, help="nível/número preenchido na legenda (Briefs 1 e 2)")
    ap.add_argument("--idade", help="idade preenchida na legenda (Brief 5)")
    ap.add_argument("--confirmo-verdade", action="store_true",
                    help="confirma que a história/frase do brief é verdadeira para você (Briefs 3 e 5)")
    ap.add_argument("--confirmo-alegacao", action="store_true",
                    help="confirma que a fonte da alegação de estudo foi recebida da marca (Brief 4)")
    ap.add_argument("--versao", default="01", help="versão do arquivo no dia (01, 02, ...)")
    ap.add_argument("--data", default=dt.date.today().isoformat(), help="AAAA-MM-DD")
    ap.add_argument("--saida", default=SAIDA_PADRAO, help="pasta onde a entrega é criada")
    ap.add_argument("--textos", help="JSON com os cartões de texto (tempos contados no vídeo já aparado); ver texto_tela.py")
    ap.add_argument("--sem-aparar", action="store_true", help="não cortar silêncio do começo e do fim")
    ap.add_argument("--forcar", action="store_true", help="sobrescrever a pasta de entrega se já existir")
    args = ap.parse_args()

    erros = []
    avisos = []
    b = BRIEFS[args.brief]

    # --- Regras de gating (conteúdo que exige confirmação) ---
    if args.brief in (3, 5) and not args.confirmo_verdade:
        erros.append("Brief %d exige --confirmo-verdade: a frase/história tem de ser verdadeira para você." % args.brief)
    if args.brief == 4 and not args.confirmo_alegacao:
        erros.append("Brief 4 exige --confirmo-alegacao: a fonte do estudo precisa ter sido recebida da marca.")
    if args.brief in (1, 2) and args.nivel is None:
        erros.append("Brief %d precisa de --nivel (número preenchido na legenda)." % args.brief)
    if args.brief == 5 and not args.idade:
        erros.append("Brief 5 precisa de --idade (preenchida na legenda).")

    if not os.path.isfile(args.raw):
        erros.append("Arquivo bruto não encontrado: %s" % args.raw)
    if erros:
        for e in erros:
            print("ERRO:", e)
        sys.exit(1)

    # --- 1. Bruto ---
    bruto = probe(args.raw)
    if bruto["altura"] <= bruto["largura"]:
        avisos.append("Bruto não está na vertical (%dx%d). O export vai ter barras pretas." % (bruto["largura"], bruto["altura"]))
    if not bruto["tem_audio"]:
        avisos.append("Bruto sem áudio. A trilha liberada será a única voz.")

    # --- 2. Aparar começo e fim ---
    inicio, fim = 0.0, bruto["duracao"]
    if not args.sem_aparar and bruto["tem_audio"]:
        det = detectar_silencio(args.raw, bruto["duracao"])
        if det:
            inicio, fim = max(0.0, det[0] - 0.1), min(bruto["duracao"], det[1] + 0.15)
        else:
            avisos.append("Não foi possível detectar som; nada foi aparado.")
    duracao_final = fim - inicio
    if duracao_final < b["min"] or duracao_final > b["max"]:
        erros.append("Duração após aparar é %.1fs; o Brief %d pede %d a %d s." % (duracao_final, args.brief, b["min"], b["max"]))

    if erros:
        for e in erros:
            print("ERRO:", e)
        print("Nada foi exportado. Grave de novo ou ajuste o corte.")
        sys.exit(1)

    # --- 3. Exportar ---
    nome = "%s_brief%d_v%s" % (args.data, args.brief, args.versao)
    pasta = os.path.join(args.saida, nome)
    if os.path.exists(pasta) and not args.forcar:
        print("ERRO: a pasta %s já existe. Use --versao ou --forcar." % pasta)
        sys.exit(1)
    os.makedirs(pasta, exist_ok=True)
    tmp = os.path.join(pasta, "_export.mp4")
    final = os.path.join(pasta, nome + ".mp4")

    filtro_v = ("scale=1080:1920:force_original_aspect_ratio=decrease,"
                "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,fps=30")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", args.raw,
           "-ss", "%.3f" % inicio, "-t", "%.3f" % duracao_final,
           "-vf", filtro_v, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
           "-pix_fmt", "yuv420p"]
    if bruto["tem_audio"]:
        cmd += ["-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    else:
        cmd += ["-an"]
    cmd += ["-movflags", "+faststart", tmp]
    r = run(cmd, check=False)
    if r.returncode != 0:
        print("ERRO no ffmpeg:", r.stderr[-800:])
        sys.exit(1)
    os.replace(tmp, final)

    # --- 3b. Texto na tela (opcional) ---
    if args.textos:
        if not os.path.isfile(args.textos):
            print("ERRO: arquivo de textos não encontrado:", args.textos)
            sys.exit(1)
        txt_out = os.path.join(pasta, "_txt.mp4")
        qui = os.path.join(os.path.dirname(os.path.abspath(__file__)), "texto_tela.py")
        rt = run([sys.executable, qui, "--video", final, "--textos", args.textos, "--saida", txt_out], check=False)
        if rt.returncode != 0:
            print("ERRO ao aplicar o texto:", (rt.stdout + rt.stderr)[-800:])
            sys.exit(1)
        os.replace(txt_out, final)
        shutil.copy(args.textos, os.path.join(pasta, "textos.json"))

    # --- 4. Conferir o final ---
    fin = probe(final)
    lufs = medir_loudness(final) if fin["tem_audio"] else None
    verificacoes = {
        "vertical_9_16": fin["largura"] == 1080 and fin["altura"] == 1920,
        "duracao_no_brief": b["min"] <= fin["duracao"] <= b["max"],
        "tamanho_ate_60MB": fin["tamanho_bytes"] <= 60 * 1024 * 1024,
        "fps_30": abs(fin["fps"] - 30) < 0.5,
        "loudness_-14_LUFS": (lufs is not None and abs(lufs + 14) <= 1.0) if fin["tem_audio"] else None,
        "legenda_com_ad": True,  # preenchido abaixo
    }
    if not verificacoes["vertical_9_16"] or not verificacoes["duracao_no_brief"] or not verificacoes["fps_30"]:
        avisos.append("Algum formato saiu fora do esperado. Confira antes de enviar.")
    if fin["tem_audio"] and verificacoes["loudness_-14_LUFS"] is False:
        avisos.append("Loudness medido %.1f LUFS; alvo é -14." % lufs)

    # --- 5. Pacote ---
    legenda = LEGENDAS[args.brief]
    legenda = legenda.replace("[number]", str(args.nivel) if args.nivel is not None else "[number]")
    legenda = legenda.replace("[age]", args.idade or "[age]")
    if "[" in legenda:
        avisos.append("A legenda ainda tem colchetes; preencha antes do envio.")
    verificacoes["legenda_com_ad"] = legenda.startswith("#ad")

    linhas_tela = "\n".join("- EN: %s\n  PT: %s" % (en, pt) for en, pt in TELA[args.brief])
    checklist = "\n".join([
        "- [%s] Vertical 9:16 (1080x1920)" % ("x" if verificacoes["vertical_9_16"] else " "),
        "- [%s] Duração dentro do brief (%d a %d s): %.1f s" % ("x" if verificacoes["duracao_no_brief"] else " ", b["min"], b["max"], fin["duracao"]),
        "- [%s] Até 60 MB: %.1f MB" % ("x" if verificacoes["tamanho_ate_60MB"] else " ", fin["tamanho_bytes"] / 1048576),
        "- [%s] 30 fps" % ("x" if verificacoes["fps_30"] else " "),
        "- [%s] Loudness -14 LUFS: %s" % ("x" if verificacoes["loudness_-14_LUFS"] else " ", ("%.1f" % lufs) if lufs is not None else "sem áudio"),
        "- [%s] Legenda começa com #ad" % ("x" if verificacoes["legenda_com_ad"] else " "),
        "- [ ] Texto da tela em inglês, sem erro (conferido por você ou por mim)",
        "- [ ] Você viu o vídeo inteiro no celular e nada cobre rosto/corpo",
        "- [ ] Música liberada para uso comercial, nome anotado na nota de envio",
        "- [ ] Nada copiado de referência (fala, legenda, história, música)",
        "- [ ] Nenhuma alegação fora do que foi confirmado",
        "- [ ] Feito o upload na SideShift antes de postar; postar nas 4 plataformas no mesmo dia",
    ])
    nota_envio = ("Música: NOME DA MÚSICA (Pixabay Music ou outra liberada para uso comercial)." )
    pacote = """# Pacote de entrega — {nome}

**Arquivo:** {arq}
**Brief:** {brief} ({titulo}), duração {dur:.1f} s
**Data:** {data} · **Versão:** {ver}

## 1. Envio na SideShift
SideShift > Minhas campanhas > Moves Method > Submissions > Upload > Video.
Só postar nas 4 plataformas **depois da aprovação**, no mesmo dia.

## 2. Legenda (copiar e colar)
```
{legenda}
```

## 3. Texto da tela (EN) com tradução (PT) para conferência
{linhas}

Fim obrigatório: "{fim}"

## 4. Nota de envio
{nota}

## 5. Checklist antes do upload
{checklist}

## 6. Pontos a conferir (não são bloqueio, são avisos do export)
{avisos}
""".format(
        nome=nome, arq=nome + ".mp4", brief=args.brief, titulo=b["nome"], dur=fin["duracao"],
        data=args.data, ver=args.versao, legenda=legenda, linhas=linhas_tela,
        fim=FIM_OBRIGATORIO_EN, nota=nota_envio, checklist=checklist,
        avisos="\n".join("- " + a for a in avisos) or "- nenhum")
    open(os.path.join(pasta, "pacote.md"), "w", encoding="utf-8").write(pacote)

    checagem = {
        "arquivo": final, "brief": args.brief, "data": args.data, "versao": args.versao,
        "bruto": bruto, "corte_inicio_s": round(inicio, 2), "corte_fim_s": round(fim, 2),
        "final": fin, "loudness_lufs": lufs, "verificacoes": verificacoes, "avisos": avisos,
    }
    json.dump(checagem, open(os.path.join(pasta, "checagem.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)

    print("OK — entrega criada em:", pasta)
    print("  MP4:", final)
    print("  duração final: %.1f s | %dx%d | %.2f fps | loudness: %s" % (
        fin["duracao"], fin["largura"], fin["altura"], fin["fps"],
        ("%.1f LUFS" % lufs) if lufs is not None else "sem áudio"))
    for k, v in verificacoes.items():
        print("  [%s] %s" % ("x" if v else " ", k))
    for a in avisos:
        print("  AVISO:", a)


if __name__ == "__main__":
    main()

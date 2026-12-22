"""CLI única: python scripts/ugc.py <comando>."""
import argparse
import json
import os
import sys
import traceback

from . import entrega, roteiro
from . import textos as T
from .util import ErroUsuario


def _params(itens):
    return entrega.parse_pares(itens, "--param")


def construir():
    ap = argparse.ArgumentParser(prog="ugc.py", description="Edição de vídeo UGC por perfil de campanha. Não posta nada.")
    ap.add_argument("--debug", action="store_true", help="mostrar o traceback completo em erros inesperados")
    sub = ap.add_subparsers(dest="cmd", required=True)

    e = sub.add_parser("entregar", help="edita o bruto e monta a pasta de entrega")
    e.add_argument("--perfil", required=True, help="id da campanha (ex.: minha-campanha) ou caminho de um perfil.json")
    e.add_argument("--brief", help="chave do brief do perfil (ex.: 2)")
    e.add_argument("--formato", help="formato UGC (ver `ugc.py formatos`); padrão: o do brief")
    e.add_argument("--formato-saida", choices=sorted(T.SAIDAS), help="9:16, 4:5, 1:1 ou 16:9 (padrão: do perfil)")
    e.add_argument("--raw", action="append", help="vídeo bruto (repita para juntar takes; use --cortes)")
    e.add_argument("--cortes", help="JSON com os cortes: [{\"raw\":0,\"inicio\":2.5,\"fim\":14}]")
    e.add_argument("--inicio", help="início do corte (s, MM:SS)")
    e.add_argument("--fim", help="fim do corte (s, MM:SS)")
    e.add_argument("--aparar-auto", action="store_true", help="corte automático CONSERVADOR do começo/fim (imagem parada E silêncio)")
    e.add_argument("--margem", type=float, default=0.5, help="segundos de segurança mantidos no corte automático (padrão 0.5)")
    e.add_argument("--param", action="append", help="parâmetro do brief: nome=valor (ex.: nivel=3)")
    e.add_argument("--confirmo", action="append", help="confirmação exigida (ex.: verdade). Só se for verdade.")
    e.add_argument("--substituir", action="append", help="troca o texto de um cartão substituível: id=\"texto\" (exige --confirmo texto_proprio)")
    e.add_argument("--textos", help="textos.json com os cartões (tempos no vídeo JÁ cortado)")
    e.add_argument("--srt", help="legendas .srt para gravar no vídeo (tempos no vídeo já cortado)")
    e.add_argument("--enquadramento", choices=("bloquear", "centro", "barras"), default="bloquear",
                   help="o que fazer se a proporção do bruto não bate (padrão: bloquear)")
    e.add_argument("--reenquadrar-x", type=float, default=0.5, help="posição do recorte no modo centro (0 a 1)")
    e.add_argument("--margem-topo", type=float, default=0.0, help="0 a 0.3: reduz o vídeo e desfoca o topo para abrir espaço ao texto (ex.: 0.22)")
    e.add_argument("--sem-audio", action="store_true", help="descarta o áudio do bruto (registrado no pacote)")
    e.add_argument("--musica", help="nome da música usada (nunca inventado)")
    e.add_argument("--musica-arquivo", help="arquivo de música para mixar (exige --musica e --musica-fonte)")
    e.add_argument("--musica-fonte", help="onde/qual licença (ex.: site e tipo de licença)")
    e.add_argument("--musica-licenca", help="licença da música (ex.: 'CC0', 'Pixabay Content License')")
    e.add_argument("--musica-link", help="link da página da música")
    e.add_argument("--musica-fade-in", type=float, default=0.0, help="segundos de fade-in da música")
    e.add_argument("--musica-fade-out", type=float, default=0.0, help="segundos de fade-out no fim")
    e.add_argument("--estilo-texto", default="caixa", choices=("caixa", "contorno", "referencia"), help="caixa escura, contorno+sombra, ou referencia (fonte condensada, papéis abertura/rotulo/instrucao/final, só sombra suave)")
    e.add_argument("--escurecer", type=float, default=0.0, help="estilo referencia: escurece o vídeo todo (0 a 0.3) para o texto claro ler melhor")
    e.add_argument("--tamanho-texto", type=int, help="tamanho padrão do texto em px (9:16: padrão 60)")
    e.add_argument("--quadro", action="append", help="quadro extra de conferência: rotulo=tempo no vídeo final (ex.: sinal_1=5.0)")
    e.add_argument("--musica-volume", type=float, default=-18, help="volume da música em dB antes da normalização")
    e.add_argument("--reduzir-ruido", action="store_true", help="filtro de ruído (afftdn); ouça o resultado")
    e.add_argument("--ia", action="append", help="declare uso de IA (ex.: \"transcrição com Whisper, revisada por mim\")")
    e.add_argument("--data", help="AAAA-MM-DD (padrão: hoje)")
    e.add_argument("--versao", default="01", help="dois dígitos (01, 02...)")
    e.add_argument("--saida", help="pasta onde criar a entrega")
    e.add_argument("--limite-mb", type=float, help="limite de tamanho (nunca maior que o do perfil)")
    e.add_argument("--preset", default="normal", choices=("rapido", "normal", "qualidade"))
    e.add_argument("--fonte", help="arquivo .ttf para o texto na tela")
    e.add_argument("--forcar", action="store_true", help="substituir entrega existente (a antiga é guardada)")
    e.add_argument("--permitir-nao-pronto", action="store_true", help="gerar a pasta mesmo com falha técnica, marcada NÃO PRONTO")
    e.add_argument("--sem-ficha", action="store_true", help="seguir sem a ficha de briefing (registrado no pacote)")
    e.add_argument("--copiar-bruto", action="store_true", help="copiar o bruto para a pasta de entrega")

    r = sub.add_parser("roteiro", help="roteiro de gravação a partir do brief")
    r.add_argument("--perfil", required=True)
    r.add_argument("--brief")
    r.add_argument("--formato")
    r.add_argument("--param", action="append")
    r.add_argument("--falando", action="store_true", help="versão falando (padrão: sem falar, só texto)")

    t = sub.add_parser("textos-modelo", help="gera um textos.json inicial com os cartões do perfil")
    t.add_argument("--perfil", required=True)
    t.add_argument("--brief")
    t.add_argument("--param", action="append")
    t.add_argument("--duracao", type=float, help="duração final do vídeo (s) para espalhar os tempos")
    t.add_argument("--estilo-texto", default="caixa", choices=("caixa", "contorno", "referencia"), help="referencia: gera cartões com papel (abertura/rotulo/instrucao/final)")
    t.add_argument("--saida", help="arquivo de saída (padrão: imprime)")

    n = sub.add_parser("perfil-novo", help="cria um perfil de campanha a partir do modelo")
    n.add_argument("id")
    n.add_argument("--aqui", action="store_true", help="criar em campanhas/ do repositório (padrão: ~/.ugc-reacao/campanhas)")
    f = sub.add_parser("ficha-nova", help="cria a ficha de briefing (fatos/inferências/pontos em aberto)")
    f.add_argument("id")
    v = sub.add_parser("perfil-validar", help="valida um perfil")
    v.add_argument("perfil")
    sub.add_parser("formatos", help="lista os formatos UGC")
    sub.add_parser("verificar", help="confere ffmpeg, filtros, fonte e dependências opcionais")
    c = sub.add_parser("sugerir-cortes", help="lista trechos parados/silenciosos (só sugere)")
    c.add_argument("--raw", required=True)
    return ap


def main(argv=None):
    ap = construir()
    args = ap.parse_args(argv)
    try:
        if args.cmd == "entregar":
            return _entregar(args)
        if args.cmd == "roteiro":
            print(roteiro.roteiro(args.perfil, args.brief, args.formato, _params_resolvidos(args), args.falando))
        elif args.cmd == "textos-modelo":
            itens = roteiro.textos_modelo(args.perfil, args.brief, _params_resolvidos(args), args.duracao, args.estilo_texto)
            txt = json.dumps(itens, ensure_ascii=False, indent=2)
            if args.saida:
                with open(args.saida, "w", encoding="utf-8") as fh:
                    fh.write(txt)
                print("Esqueleto gravado em %s. AJUSTE os tempos ao seu vídeo já cortado." % args.saida)
            else:
                print(txt)
        elif args.cmd == "perfil-novo":
            print("Perfil criado em: %s\nEdite perfil.json e ficha.md. Nada foi enviado a lugar nenhum." % roteiro.perfil_novo(args.id, args.aqui))
        elif args.cmd == "ficha-nova":
            print("Ficha criada em:", roteiro.ficha_nova(args.id))
        elif args.cmd == "perfil-validar":
            from . import perfil as P
            P.carregar(args.perfil)
            print("Perfil válido.")
        elif args.cmd == "formatos":
            print("\n".join(roteiro.listar_formatos()))
        elif args.cmd == "verificar":
            ok, linhas = roteiro.verificar()
            print("\n".join(linhas))
            return 0 if ok else 1
        elif args.cmd == "sugerir-cortes":
            print(roteiro.sugerir_cortes(args.raw))
        return 0
    except ErroUsuario as e:
        print("ERRO: %s" % e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Interrompido. Nenhuma entrega parcial foi publicada.", file=sys.stderr)
        return 130
    except Exception as e:  # noqa: BLE001 - erro inesperado: mensagem curta, traceback só com --debug
        if args.debug:
            traceback.print_exc()
        print("ERRO inesperado (%s: %s). Nada foi publicado. Rode de novo com --debug para detalhes." % (type(e).__name__, e),
              file=sys.stderr)
        return 1


def _params_resolvidos(args):
    """Para roteiro/textos-modelo: valida só os parâmetros informados (os faltantes aparecem como aviso)."""
    return {k: (int(v) if v.isdigit() else v) for k, v in _params(args.param).items()}


def _entregar(args):
    if args.musica_arquivo and not os.path.isfile(args.musica_arquivo):
        raise ErroUsuario("Arquivo de música não encontrado: %s" % args.musica_arquivo)
    res = entrega.entregar(args)
    print("Entrega criada: %s" % res["pasta"])
    print("STATUS: %s" % res["status"])
    print("  duração: %.1f s" % res["duracao"])
    for x in res["verificacoes"]:
        marca = {True: "ok   ", False: "FALHA", None: "n/a  "}[x["ok"]]
        print("  [%s] %s: %s" % (marca, x["item"], x["valor"]))
    for a in res["avisos"]:
        print("  AVISO:", a)
    print("Veja pacote.md (o que ainda precisa de conferência humana) e a pasta conferencia/.")
    return 3 if res["criticos"] else 0

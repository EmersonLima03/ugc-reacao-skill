"""Testes com clipes SINTÉTICOS gerados pelo ffmpeg (nenhum vídeo do usuário).

Rodar:  python -m unittest discover -s tests -v
Requer ffmpeg/ffprobe no PATH. Nada é postado nem enviado.
"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from ugc import cli, roteiro, textos  # noqa: E402
from ugc import perfil as P  # noqa: E402

CTA = "Watch the free Movesmethod training through the link in my bio."
CTA_ANTIGO = "I'm learning how with the free Movesmethod training. Link in my bio."
MOTIVO = "I'm practising because I sit a lot."


def ff(*args):
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-nostdin"] + list(args), capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(prefix="ugc-teste-")
        d = cls.d
        v = lambda w, h, dur: ["-f", "lavfi", "-i", "testsrc2=s=%dx%d:r=30:d=%s" % (w, h, dur)]
        a = lambda dur: ["-f", "lavfi", "-i", "sine=f=300:r=48000:d=%s" % dur]
        enc = ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
        cls.vert = os.path.join(d, "vert.mp4")       # 20 s, vertical, com áudio
        ff(*v(360, 640, 20), *a(20), "-shortest", *enc, "-c:a", "aac", cls.vert)
        cls.longo = os.path.join(d, "longo.mp4")     # 36 s
        ff(*v(360, 640, 36), *a(36), "-shortest", *enc, "-c:a", "aac", cls.longo)
        cls.curto = os.path.join(d, "curto.mp4")     # 8 s
        ff(*v(360, 640, 8), *a(8), "-shortest", *enc, "-c:a", "aac", cls.curto)
        cls.horiz = os.path.join(d, "horiz.mp4")     # horizontal
        ff(*v(640, 360, 20), *a(20), "-shortest", *enc, "-c:a", "aac", cls.horiz)
        cls.mudo = os.path.join(d, "mudo.mp4")       # sem áudio
        ff(*v(360, 640, 20), *enc, "-an", cls.mudo)
        cls.rot = os.path.join(d, "rot.mp4")         # horizontal gravado + rotação 90 (celular)
        ff("-display_rotation", "90", "-i", cls.horiz, "-c", "copy", cls.rot)
        cls.lead = os.path.join(d, "lead.mp4")       # 4 s parados e mudos + 20 s de ação
        ff("-f", "lavfi", "-i", "color=c=gray:s=360x640:r=30:d=4", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
           "-t", "4", *enc, "-c:a", "aac", os.path.join(d, "p1.mp4"))
        ff(*v(360, 640, 20), *a(20), "-shortest", *enc, "-c:a", "aac", os.path.join(d, "p2.mp4"))
        open(os.path.join(d, "l.txt"), "w").write("file 'p1.mp4'\nfile 'p2.mp4'\n")
        ff("-f", "concat", "-safe", "0", "-i", os.path.join(d, "l.txt"), "-c", "copy", cls.lead)
        cls.musica = os.path.join(d, "musica.mp3")
        ff("-f", "lavfi", "-i", "sine=f=440:d=40", cls.musica)
        cls.falso = os.path.join(d, "falso.mp4")
        open(cls.falso, "w").write("isto não é um vídeo")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d, ignore_errors=True)

    def setUp(self):
        self.out = tempfile.mkdtemp(prefix="saida-", dir=self.d)

    def cmd(self, *argv, env=None):
        o, e = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(e), mock.patch.dict(os.environ, env or {}):
            code = cli.main(list(argv))
        return code, o.getvalue(), e.getvalue()

    def entregar(self, raw, brief="2", extra=(), perfil="movesmethod", textos=None, env=None, sem_ficha=True, saida=None):
        argv = ["entregar", "--perfil", perfil, "--raw", raw, "--saida", saida or self.out, "--preset", "rapido",
                "--data", "2026-12-21"]
        if brief:
            argv += ["--brief", brief]
        if textos is not None:
            argv += ["--textos", textos]
        if sem_ficha:
            argv += ["--sem-ficha"]
        return self.cmd(*(argv + list(extra)), env=env)

    def textos_moves(self, brief="2", dur=20, **params):
        itens = roteiro.textos_modelo("movesmethod", brief, params, dur)
        return self.escrever(itens)

    def escrever(self, itens, nome="t.json"):
        p = os.path.join(tempfile.mkdtemp(dir=self.d), nome)
        json.dump(itens, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        return p

    def cinza(self, dur):
        """Clipe liso cinza claro (sem 'rosto'): o teste de rótulo olha pixels escuros sob o texto."""
        p = os.path.join(self.d, "cinza%s.mp4" % dur)
        if not os.path.exists(p):
            ff("-f", "lavfi", "-i", "color=c=0xd8d8d8:s=360x640:r=30:d=%s" % dur,
               "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", p)
        return p

    def pastas(self):
        return sorted(os.listdir(self.out))

    def ler(self, pasta, arq):
        return open(os.path.join(self.out, pasta, arq), encoding="utf-8").read()


class TestBrief2(Base):
    def test_valido(self):
        t = self.textos_moves(nivel=3)
        code, out, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=t)
        self.assertEqual(code, 0, err + out)
        self.assertEqual(self.pastas(), ["2026-12-21_movesmethod_brief2_v01"])
        pasta = self.pastas()[0]
        self.assertIn("CONFERÊNCIA HUMANA PENDENTE", self.ler(pasta, "pacote.md"))
        self.assertNotIn("pronto para postar", self.ler(pasta, "pacote.md").replace("NÃO afirma que o vídeo está pronto para postar", ""))
        textos = json.load(open(os.path.join(self.out, pasta, "textos.json"), encoding="utf-8"))
        self.assertEqual(textos[-1]["texto"], CTA)                      # CTA exato, por último
        self.assertEqual(textos[1]["texto"], MOTIVO)                    # motivo pessoal depois da abertura
        self.assertEqual([c["texto"] for c in textos].count(CTA_ANTIGO), 0)
        pacote = self.ler(pasta, "pacote.md")
        self.assertNotIn(CTA_ANTIGO, pacote)
        self.assertIn("Estou praticando porque fico muito sentado", pacote)
        self.assertIn("I got to number 3", self.ler(pasta, "legenda.txt"))
        self.assertTrue(os.path.isdir(os.path.join(self.out, pasta, "conferencia")))
        self.assertGreaterEqual(len(os.listdir(os.path.join(self.out, pasta, "conferencia"))), 6)
        chk = json.load(open(os.path.join(self.out, pasta, "checagem.json"), encoding="utf-8"))
        self.assertTrue(chk["nao_verificado"])
        self.assertTrue(all(x["ok"] is not False for x in chk["verificacoes"]))

    def test_nivel_invalido(self):
        for n in ("0", "4", "x"):
            code, _, err = self.entregar(self.vert, extra=["--param", "nivel=" + n], textos=self.textos_moves(nivel=3))
            self.assertEqual(code, 2, n)
            self.assertIn("nivel", err)
        self.assertEqual(self.pastas(), [])

    def test_estilo_referencia(self):
        def cartoes(rot3="WAY 3"):
            return [
                {"inicio": 0, "fim": 3, "papel": "abertura", "texto": "If you can't do this now, how will you do it at 70?"},
                {"inicio": 3, "fim": 5, "papel": "abertura", "texto": MOTIVO},
                {"inicio": 5, "fim": 8, "papel": "rotulo", "texto": "WAY 1"},
                {"inicio": 5, "fim": 8, "papel": "instrucao", "texto": "Get up using both knees."},
                {"inicio": 8, "fim": 11, "papel": "rotulo", "texto": "WAY 2"},
                {"inicio": 8, "fim": 11, "papel": "instrucao", "texto": "Get up using one knee."},
                {"inicio": 11, "fim": 14, "papel": "rotulo", "texto": rot3},
                {"inicio": 11, "fim": 14, "papel": "instrucao", "texto": "No hands, no knees."},
                {"inicio": 14, "fim": 20, "papel": "final", "texto": CTA},
            ]
        extra = ["--param", "nivel=2", "--param", "tentado=3", "--estilo-texto", "referencia"]
        code, out, err = self.entregar(self.cinza(20), extra=extra, textos=self.escrever(cartoes()))
        self.assertEqual(code, 0, err + out)
        pasta = self.pastas()[0]
        tj = json.load(open(os.path.join(self.out, pasta, "textos.json"), encoding="utf-8"))
        self.assertEqual({c["papel"] for c in tj}, {"abertura", "rotulo", "instrucao", "final"})
        # rótulo errado é recusado e nada é exportado
        code, out, err = self.entregar(self.cinza(20), extra=extra, textos=self.escrever(cartoes("WAY 9")),
                                       saida=tempfile.mkdtemp(dir=self.d))
        self.assertEqual(code, 2)
        self.assertIn("rótulos", err)
        # texto sem papel é recusado no estilo referência
        sem = cartoes()
        del sem[0]["papel"]
        self.assertEqual(self.entregar(self.cinza(20), extra=extra, textos=self.escrever(sem),
                                       saida=tempfile.mkdtemp(dir=self.d))[0], 2)

    def _cartoes_ref(self, rot=True):
        return [
            {"inicio": 0, "fim": 3, "papel": "abertura", "texto": "If you can't do this now, how will you do it at 70?"},
            {"inicio": 3, "fim": 5, "papel": "abertura", "texto": MOTIVO},
            {"inicio": 5, "fim": 8, "papel": "rotulo", "texto": "WAY 1"},
            {"inicio": 5, "fim": 8, "papel": "instrucao", "texto": "Get up using both knees."},
            {"inicio": 8, "fim": 11, "papel": "rotulo", "texto": "WAY 2"},
            {"inicio": 8, "fim": 11, "papel": "instrucao", "texto": "Get up using one knee."},
            {"inicio": 11, "fim": 14, "papel": "rotulo", "texto": "WAY 3"},
            {"inicio": 11, "fim": 14, "papel": "instrucao", "texto": "No hands, no knees."},
            {"inicio": 14, "fim": 20, "papel": "final", "texto": CTA},
        ]

    def test_troca_de_texto_sem_sobreposicao(self):
        # o fim de um cartão é exclusivo: no instante da troca só um dos dois aparece
        lay = textos.layout("9:16", "referencia")
        cart, _ = textos.validar(self._cartoes_ref(), 20, lay)
        tmp = tempfile.mkdtemp(dir=self.d)
        filtro = textos.preparar_filtros(cart, lay, tmp)
        self.assertNotIn("between(t", filtro)
        self.assertIn("gte(t,3.000)*lt(t,5.000)", filtro)       # motivo
        self.assertIn("gte(t,0.000)*lt(t,3.000)", filtro)       # abertura: termina onde o motivo começa

    def test_rotulo_nao_cobre_rosto(self):
        # clipe cinza claro com uma "cabeça" escura sob o rótulo entre 5 s e 8 s
        com = os.path.join(self.d, "cabeca.mp4")
        ff("-f", "lavfi", "-i", "color=c=0xd8d8d8:s=360x640:r=30:d=20", "-vf",
           "drawbox=x=130:y=35:w=100:h=90:color=black:t=fill:enable='between(t,5,8)'",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", com)
        sem = os.path.join(self.d, "sem_cabeca.mp4")
        ff("-f", "lavfi", "-i", "color=c=0xd8d8d8:s=360x640:r=30:d=20",
           "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", sem)
        extra = ["--param", "nivel=2", "--param", "tentado=3", "--estilo-texto", "referencia", "--sem-audio"]
        t = self.escrever(self._cartoes_ref())
        code, out, err = self.entregar(com, extra=extra, textos=t)
        self.assertEqual(code, 2, out)
        self.assertIn("rotulo_livre_do_rosto", err + out)
        self.assertEqual(self.pastas(), [])                   # nada exportado
        code, out, err = self.entregar(sem, extra=extra, textos=t, saida=tempfile.mkdtemp(dir=self.d))
        self.assertEqual(code, 0, err + out)
        self.assertIn("rotulo_livre_do_rosto", out)

    def test_cartao_opcional_do_perfil(self):
        def lista(com_comentario):
            c = [{"inicio": 0, "fim": 4, "papel": "abertura",
                  "texto": "I'm 23, and I sit a lot. There are 5 squat levels, so let's see how far I get."},
                 {"inicio": 4, "fim": 12, "papel": "rotulo", "texto": "LEVEL 1"},
                 {"inicio": 4, "fim": 12, "papel": "instrucao",
                  "texto": "Squat with flat heels, feet shoulder-width apart, toes slightly out. Hold for 5 seconds."},
                 {"inicio": 12, "fim": 20, "papel": "rotulo", "texto": "LEVEL 2"},
                 {"inicio": 12, "fim": 20, "papel": "instrucao",
                  "texto": "Horse stance: feet wide, toes slightly out, knees out. Sit low for 5 seconds."},
                 {"inicio": 20, "fim": 28, "papel": "rotulo", "texto": "LEVEL 3"},
                 {"inicio": 20, "fim": 28, "papel": "instrucao", "texto": "Slowly squat on your tiptoes, then stand back up."}]
            fim = 28
            if com_comentario:
                c.append({"inicio": 28, "fim": 31, "papel": "final", "texto": "What level did you get? Tell me in the comments."})
                fim = 31
            c.append({"inicio": fim, "fim": 36, "papel": "final", "texto": CTA})
            return c
        extra = ["--param", "nivel=2", "--param", "tentado=3", "--param", "idade=23",
                 "--estilo-texto", "referencia", "--sem-audio"]
        for com in (True, False):
            code, out, err = self.entregar(self.cinza(36), brief="1", extra=extra, textos=self.escrever(lista(com)),
                                           saida=tempfile.mkdtemp(dir=self.d))
            self.assertEqual(code, 0, (com, err, out))

    def test_tentado_diferente_de_concluido(self):
        # concluí 2, tentei e falhei o 3: legenda diz 2, cartões vão até o 3
        t = self.textos_moves(nivel=2, tentado=3)
        code, out, err = self.entregar(self.vert, extra=["--param", "nivel=2", "--param", "tentado=3"], textos=t)
        self.assertEqual(code, 0, err)
        pasta = self.pastas()[0]
        self.assertIn("I got to number 2,", self.ler(pasta, "legenda.txt"))
        self.assertIn("No hands, no knees.", self.ler(pasta, "textos.json"))
        # tentado absurdo (2 acima do concluído) e menor que o concluído são recusados
        for ten in ("1", "4"):
            self.assertEqual(self.entregar(self.vert, extra=["--param", "nivel=2", "--param", "tentado=" + ten], textos=t,
                                           saida=tempfile.mkdtemp(dir=self.d))[0], 2)

    def test_margem_topo_e_sem_audio(self):
        t = self.textos_moves(nivel=3)
        code, out, err = self.entregar(self.vert, extra=["--param", "nivel=3", "--margem-topo", "0.22", "--sem-audio"], textos=t)
        self.assertEqual(code, 0, err)
        self.assertIn("fundo desfocado", out)
        self.assertIn("sem áudio", self.ler(self.pastas()[0], "pacote.md"))
        self.assertEqual(self.entregar(self.vert, extra=["--param", "nivel=3", "--margem-topo", "0.9"], textos=t,
                                       saida=tempfile.mkdtemp(dir=self.d))[0], 2)

    def test_nivel_obrigatorio_e_param_desconhecido(self):
        self.assertEqual(self.entregar(self.vert, textos=self.textos_moves(nivel=3))[0], 2)
        self.assertEqual(self.entregar(self.vert, extra=["--param", "nivel=3", "--param", "idade=40"], textos=self.textos_moves(nivel=3))[0], 2)

    def test_cartao_alem_do_nivel_alcancado(self):
        t = self.textos_moves(nivel=3)       # tem o cartão 3, mas a legenda diz nível 2
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=2"], textos=t)
        self.assertEqual(code, 2)
        self.assertIn("Textos não conferem", err)

    def test_motivo_pessoal_ausente(self):
        itens = [c for c in roteiro.textos_modelo("movesmethod", "2", {"nivel": 3}, 20) if c["texto"] != MOTIVO]
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn(MOTIVO, err)

    def test_cta_errado_ou_fora_do_fim(self):
        itens = roteiro.textos_modelo("movesmethod", "2", {"nivel": 3}, 20)
        itens[-1]["texto"] = CTA_ANTIGO          # o CTA antigo é recusado (aqui nem cabe em 2 linhas)
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        itens[-1]["texto"] = "Link in my bio."   # CTA curto, mas diferente do exato
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn("Textos não conferem", err)
        self.assertIn(CTA, err)

    def test_substituir_motivo_exige_confirmacao(self):
        itens = roteiro.textos_modelo("movesmethod", "2", {"nivel": 3}, 20)
        itens[1]["texto"] = "I'm practising because my knees feel stiff."
        t = self.escrever(itens)
        base = ["--param", "nivel=3", "--substituir", "motivo=I'm practising because my knees feel stiff."]
        self.assertEqual(self.entregar(self.vert, extra=base, textos=t)[0], 2)
        code, _, err = self.entregar(self.vert, extra=base + ["--confirmo", "texto_proprio"], textos=t)
        self.assertEqual(code, 0, err)

    def test_textos_sobrepostos(self):
        itens = roteiro.textos_modelo("movesmethod", "2", {"nivel": 3}, 20)
        itens[2]["inicio"] = itens[1]["fim"] - 1.0
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn("sobrepõem", err)

    def test_texto_fora_da_duracao(self):
        itens = roteiro.textos_modelo("movesmethod", "2", {"nivel": 3}, 20)
        itens[-1]["fim"] = 35.0
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn("vídeo final", err)

    def test_texto_longo_demais(self):
        itens = roteiro.textos_modelo("movesmethod", "2", {"nivel": 3}, 20)
        itens[0]["texto"] = "This is a very long sentence that will never fit in two lines on a vertical phone screen at a readable size at all"
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn("longo demais", err)

    def test_textos_malformados(self):
        for conteudo in ([], {"a": 1}, [{"inicio": 0, "fim": 2}], [{"inicio": 0, "fim": 2, "texto": "  "}], [{"inicio": 3, "fim": 2, "texto": "x"}]):
            code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"], textos=self.escrever(conteudo))
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)
        p = os.path.join(self.d, "quebrado.json")
        open(p, "w").write("{nao é json")
        self.assertEqual(self.entregar(self.vert, extra=["--param", "nivel=3"], textos=p)[0], 2)

    def test_texto_exige_textos(self):
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"])
        self.assertEqual(code, 2)
        self.assertIn("textos", err)

    def test_duracao_fora_do_brief(self):
        code, _, err = self.entregar(self.curto, extra=["--param", "nivel=3"], textos=self.textos_moves(nivel=3, dur=8))
        self.assertEqual(code, 2)
        self.assertIn("duração", err.lower())
        self.assertEqual(self.pastas(), [])


class TestFormatoEAudio(Base):
    def _args(self):
        return ["--param", "nivel=3"], self.textos_moves(nivel=3)

    def test_horizontal_bloqueado(self):
        ex, t = self._args()
        code, _, err = self.entregar(self.horiz, extra=ex, textos=t)
        self.assertEqual(code, 2)
        self.assertIn("horizontal", err)
        self.assertEqual(self.pastas(), [])

    def test_horizontal_centro_com_aviso(self):
        ex, t = self._args()
        code, out, err = self.entregar(self.horiz, extra=ex + ["--enquadramento", "centro"], textos=t)
        self.assertEqual(code, 0, err)
        self.assertIn("recortado", out)
        self.assertIn("recorte central", self.ler(self.pastas()[0], "pacote.md"))

    def test_horizontal_com_barras_nao_passa(self):
        ex, t = self._args()
        code, _, err = self.entregar(self.horiz, extra=ex + ["--enquadramento", "barras"], textos=t)
        self.assertEqual(code, 2)
        self.assertIn("conteudo_preenche_quadro", err)
        self.assertEqual(self.pastas(), [])
        code, out, _ = self.entregar(self.horiz, extra=ex + ["--enquadramento", "barras", "--permitir-nao-pronto"], textos=t)
        self.assertEqual(code, 3)
        self.assertEqual(self.pastas(), ["2026-12-21_movesmethod_brief2_v01__NAO-PRONTO"])
        self.assertIn("NÃO PRONTO", self.ler(self.pastas()[0], "pacote.md"))

    def test_rotacao_de_celular(self):
        ex, t = self._args()
        code, out, err = self.entregar(self.rot, extra=ex, textos=t)
        self.assertEqual(code, 0, err)
        self.assertIn("rotação", out)

    def test_sem_audio(self):
        ex, t = self._args()
        code, out, err = self.entregar(self.mudo, extra=ex, textos=t)
        self.assertEqual(code, 0, err)
        pacote = self.ler(self.pastas()[0], "pacote.md")
        self.assertIn("sem áudio", pacote)
        self.assertNotIn("[x] loudness", pacote)
        self.assertIn("Sem música.", pacote)
        self.assertNotIn("NOME DA MÚSICA", pacote)

    def test_loudness_fora_do_alvo_bloqueia(self):
        ex, t = self._args()
        code, _, err = self.entregar(self.vert, extra=ex, textos=t, env={"UGC_TESTE_LUFS": "-20"})
        self.assertEqual(code, 2)
        self.assertIn("loudness", err)
        self.assertEqual(self.pastas(), [])

    def test_arquivo_grande_demais_bloqueia(self):
        ex, t = self._args()
        code, _, err = self.entregar(self.vert, extra=ex + ["--limite-mb", "0.05"], textos=t)
        self.assertEqual(code, 2)
        self.assertIn("tamanho", err)

    def test_musica_exige_nome_e_fonte(self):
        ex, t = self._args()
        self.assertEqual(self.entregar(self.vert, extra=ex + ["--musica-arquivo", self.musica], textos=t)[0], 2)
        code, _, err = self.entregar(self.vert, extra=ex + ["--musica-arquivo", self.musica, "--musica", "Faixa Teste",
                                                            "--musica-fonte", "gerada pelo ffmpeg para teste", "--musica-licenca", "sem restrição (teste)", "--musica-fade-out", "1.5"], textos=t)
        self.assertEqual(code, 0, err)
        pacote = self.ler(self.pastas()[0], "pacote.md")
        self.assertIn("Faixa Teste", pacote)
        self.assertIn("Direito de uso da música", pacote)

    def test_arquivo_que_nao_e_video(self):
        ex, t = self._args()
        code, _, err = self.entregar(self.falso, extra=ex, textos=t)
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertEqual(self.entregar(os.path.join(self.d, "nao_existe.mp4"), extra=ex, textos=t)[0], 2)

    def test_privacidade_metadados(self):
        ex, t = self._args()
        com_meta = os.path.join(self.d, "meta.mp4")
        ff("-i", self.vert, "-c", "copy", "-metadata", "location=+10.0000-020.0000/", "-metadata", "com.apple.quicktime.model=iPhone", com_meta)
        code, out, err = self.entregar(com_meta, extra=ex, textos=t)
        self.assertEqual(code, 0, err)
        self.assertIn("metadados_sensiveis_removidos: nenhum", out)


class TestCortes(Base):
    def test_inicio_fim_manual(self):
        t = self.textos_moves(nivel=3, dur=20)
        code, out, err = self.entregar(self.lead, extra=["--param", "nivel=3", "--inicio", "4", "--fim", "24"], textos=t)
        self.assertEqual(code, 0, err)
        self.assertIn("duração: 20.0 s", out)

    def test_cortes_invalidos(self):
        t = self.textos_moves(nivel=3)
        for extra in (["--inicio", "30"], ["--inicio", "10", "--fim", "5"], ["--inicio", "-3"], ["--fim", "99"], ["--inicio", "abc"]):
            code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3"] + extra, textos=t)
            self.assertEqual(code, 2, extra)
            self.assertNotIn("Traceback", err)

    def test_aparar_auto_conservador_e_avisa(self):
        # 4 s parados e mudos no começo: o corte automático tira ~3,8 s (margem 0,2) e AVISA
        t = self.textos_moves(nivel=3, dur=20.2)
        code, out, err = self.entregar(self.lead, extra=["--param", "nivel=3", "--aparar-auto", "--margem", "0.2"], textos=t)
        self.assertEqual(code, 0, err + out)
        self.assertIn("Corte automático removeu 3.8 s do começo", out)
        self.assertIn("CONFIRA os quadros", out)
        self.assertIn("corte automático", self.ler(self.pastas()[0], "pacote.md").lower())

    def test_aparar_auto_nao_corta_acao_continua(self):
        # vídeo de teste com movimento e som o tempo todo: nada deve ser cortado
        t = self.textos_moves(nivel=3, dur=20)
        code, out, err = self.entregar(self.vert, extra=["--param", "nivel=3", "--aparar-auto"], textos=t)
        self.assertEqual(code, 0, err)
        self.assertIn("nada foi cortado", out)

    def test_varios_takes_com_cortes(self):
        cortes = self.escrever([{"raw": 0, "inicio": 0, "fim": 10}, {"raw": 1, "inicio": 2, "fim": 12}], "c.json")
        t = self.textos_moves(nivel=3, dur=20)
        argv = ["entregar", "--perfil", "movesmethod", "--brief", "2", "--param", "nivel=3", "--raw", self.vert, "--raw", self.mudo,
                "--cortes", cortes, "--textos", t, "--saida", self.out, "--preset", "rapido", "--sem-ficha", "--data", "2026-12-21"]
        code, out, err = self.cmd(*argv)
        self.assertEqual(code, 0, err)
        self.assertIn("duração: 20.0 s", out)


class TestSeguranca(Base):
    def test_data_versao_e_path_traversal(self):
        t = self.textos_moves(nivel=3)
        for extra in (["--versao", "../x"], ["--versao", "1"], ["--versao", "01/../../x"], ["--data", "2026-13-40"], ["--data", "../../x"]):
            argv = ["entregar", "--perfil", "movesmethod", "--brief", "2", "--param", "nivel=3", "--raw", self.vert, "--textos", t,
                    "--saida", self.out, "--sem-ficha"]
            if "--data" not in extra:
                argv += ["--data", "2026-12-21"]
            code, _, err = self.cmd(*(argv + extra))
            self.assertEqual(code, 2, extra)
        self.assertEqual(self.pastas(), [])

    def test_perfil_e_brief_invalidos(self):
        for argv in (["--perfil", "../../etc", "--brief", "2"], ["--perfil", "movesmethod", "--brief", "../2"],
                     ["--perfil", "movesmethod", "--brief", "99"], ["--perfil", "nao-existe", "--brief", "1"]):
            code, _, err = self.cmd("entregar", *argv, "--raw", self.vert, "--saida", self.out)
            self.assertEqual(code, 2, argv)

    def test_pasta_existente_nao_e_sobrescrita(self):
        ex, t = ["--param", "nivel=3"], self.textos_moves(nivel=3)
        self.assertEqual(self.entregar(self.vert, extra=ex, textos=t)[0], 0)
        pasta = self.pastas()[0]
        marca = os.path.join(self.out, pasta, "marca.txt")
        open(marca, "w").write("original")
        code, _, err = self.entregar(self.vert, extra=ex, textos=t)
        self.assertEqual(code, 2)
        self.assertIn("já existe", err)
        self.assertTrue(os.path.exists(marca))
        code, _, err = self.entregar(self.vert, extra=ex + ["--forcar"], textos=t)
        self.assertEqual(code, 0, err)
        anteriores = [x for x in self.pastas() if "__anterior_" in x]
        self.assertEqual(len(anteriores), 1)
        self.assertTrue(os.path.exists(os.path.join(self.out, anteriores[0], "marca.txt")))   # antiga preservada

    def test_falha_no_meio_nao_deixa_entrega_parcial(self):
        ex, t = ["--param", "nivel=3"], self.textos_moves(nivel=3)
        for ponto in ("depois_export", "antes_pacote"):
            code, _, err = self.entregar(self.vert, extra=ex, textos=t, env={"UGC_TESTE_FALHA": ponto})
            self.assertEqual(code, 1)
            self.assertNotIn("Traceback", err)
            self.assertEqual(self.pastas(), [], "sobrou algo após falha em %s: %s" % (ponto, self.pastas()))

    def test_ficha_ausente_ou_modelo_bloqueia(self):
        ex, t = ["--param", "nivel=3"], self.textos_moves(nivel=3)
        code, _, err = self.entregar(self.vert, extra=ex, textos=t, sem_ficha=False)
        self.assertEqual(code, 2)
        self.assertIn("ficha", err)
        self.assertIn("ficha-nova", err)


class TestBriefsIncompletos(Base):
    def test_brief3_sem_confirmacao(self):
        code, _, err = self.entregar(self.longo, brief="3")
        self.assertEqual(code, 2)
        self.assertIn("--confirmo verdade", err)
        self.assertEqual(self.pastas(), [])

    def test_brief3_exige_textos_e_vira_rascunho(self):
        self.assertEqual(self.entregar(self.longo, brief="3", extra=["--confirmo", "verdade"])[0], 2)
        itens = [{"inicio": 0, "fim": 4, "texto": "Okay, I'll be honest."}, {"inicio": 4, "fim": 30, "texto": "I have so many stretching videos saved, and I'm still stiff."},
                 {"inicio": 30, "fim": 36, "texto": CTA}]
        code, out, err = self.entregar(self.longo, brief="3", extra=["--confirmo", "verdade"], textos=self.escrever(itens))
        self.assertEqual(code, 0, err)
        self.assertIn("RASCUNHO", out)
        self.assertIn("NÃO foram validados", self.ler(self.pastas()[0], "pacote.md"))

    def test_brief3_cta_errado_bloqueia(self):
        itens = [{"inicio": 0, "fim": 4, "texto": "Okay, I'll be honest."}, {"inicio": 30, "fim": 36, "texto": "Link in my bio."}]
        code, _, err = self.entregar(self.longo, brief="3", extra=["--confirmo", "verdade"], textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn("CTA", err)

    def test_brief4_alegacao_de_estudo(self):
        self.assertEqual(self.entregar(self.curto, brief="4")[0], 2)

    def test_brief5_idade_plausivel(self):
        for idade in ("5", "150", "abc"):
            code, _, err = self.entregar(self.vert, brief="5", extra=["--confirmo", "verdade", "--param", "idade=" + idade])
            self.assertEqual(code, 2, idade)

    def test_confirmacao_desconhecida(self):
        code, _, err = self.entregar(self.vert, extra=["--param", "nivel=3", "--confirmo", "verdadee"], textos=self.textos_moves(nivel=3))
        self.assertEqual(code, 2)
        self.assertIn("desconhecida", err)

    def test_brief1_nivel_idade_e_cartoes(self):
        ref = ["--estilo-texto", "referencia", "--sem-audio"]
        tm = lambda **p: self.escrever(roteiro.textos_modelo("movesmethod", "1", p, 36, "referencia"))
        clip = self.cinza(36)
        # sem idade: abertura precisa de idade ou de texto próprio confirmado
        code, _, err = self.entregar(clip, brief="1", extra=["--param", "nivel=2"] + ref, textos=tm(nivel=2, idade=40))
        self.assertEqual(code, 2)
        self.assertIn("idade", err)
        code, out, err = self.entregar(clip, brief="1", extra=["--param", "nivel=2", "--param", "idade=40"] + ref,
                                       textos=tm(nivel=2, idade=40))
        self.assertEqual(code, 0, err + out)
        textos = json.load(open(os.path.join(self.out, self.pastas()[0], "textos.json"), encoding="utf-8"))
        seq = [c["texto"] for c in textos]
        self.assertIn("What level did you get? Tell me in the comments.", seq)
        self.assertEqual(seq[-1], CTA)
        self.assertNotIn("LEVEL 3", seq)                      # não passa do nível tentado
        for n in ("0", "6"):
            self.assertEqual(self.entregar(clip, brief="1", extra=["--param", "nivel=" + n, "--param", "idade=40"] + ref,
                                           textos=tm(nivel=2, idade=40), saida=tempfile.mkdtemp(dir=self.d))[0], 2)


class TestPerfilGenerico(Base):
    PG = "exemplo-produto-afiliado"

    def test_perfil_generico_sem_regras_da_moves(self):
        itens = [{"inicio": 0, "fim": 4, "texto": "Achei isso na semana passada"}, {"inicio": 4, "fim": 18, "texto": "Funciona assim, passo a passo"}]
        code, out, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste", "--confirmo", "divulgacao_afiliado"],
                                       textos=self.escrever(itens))
        self.assertEqual(code, 0, err)
        pasta = self.pastas()[0]
        self.assertIn("exemplo-produto-afiliado", pasta)
        leg = self.ler(pasta, "legenda.txt")
        self.assertTrue(leg.startswith("#publi"))
        self.assertNotIn("movesmethod", (self.ler(pasta, "pacote.md") + leg).lower())   # nenhuma regra/CTA da Moves vaza
        self.assertNotIn("Watch the free", self.ler(pasta, "pacote.md"))

    def test_formato_exige_confirmacao(self):
        code, _, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste"])
        self.assertEqual(code, 2)
        self.assertIn("divulgacao_afiliado", err)

    def test_preco_exige_confirmacao(self):
        itens = [{"inicio": 0, "fim": 4, "texto": "Hoje por R$ 49 no site"}]
        base = ["--param", "produto=Garrafa Teste", "--confirmo", "divulgacao_afiliado"]
        code, _, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=base, textos=self.escrever(itens))
        self.assertEqual(code, 2)
        self.assertIn("preco_ou_numero_confirmado", err)
        self.assertEqual(self.entregar(self.vert, brief=None, perfil=self.PG, extra=base + ["--confirmo", "preco_ou_numero_confirmado"],
                                       textos=self.escrever(itens))[0], 0)

    def test_promessa_enganosa_bloqueada(self):
        itens = [{"inicio": 0, "fim": 4, "texto": "Resultado garantido em 7 dias"}]
        code, _, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste", "--confirmo", "divulgacao_afiliado"],
                                     textos=self.escrever(itens))
        self.assertEqual(code, 2)

    def test_legendas_srt_e_16x9(self):
        srt = os.path.join(self.d, "l.srt")
        open(srt, "w", encoding="utf-8").write("1\n00:00:01,000 --> 00:00:04,000\nOlá, teste de legenda\n\n2\n00:00:05,000 --> 00:00:08,000\nSegunda legenda\n")
        code, out, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste", "--confirmo", "divulgacao_afiliado", "--srt", srt])
        self.assertEqual(code, 0, err)
        self.assertIn("Legendas gravadas no vídeo: 2", self.ler(self.pastas()[0], "pacote.md"))
        ruim = os.path.join(self.d, "r.srt")
        open(ruim, "w").write("1\n00:01:00,000 --> 00:01:04,000\nfora do vídeo\n")
        code, _, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste", "--confirmo", "divulgacao_afiliado", "--srt", ruim],
                                     saida=tempfile.mkdtemp(dir=self.d))
        self.assertEqual(code, 2)

    def test_saida_16x9_a_partir_do_horizontal(self):
        code, out, err = self.entregar(self.horiz, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste", "--confirmo", "divulgacao_afiliado", "--formato-saida", "16:9"])
        self.assertEqual(code, 0, err)
        self.assertIn("1920x1080", out)

    def test_talking_head_sem_audio_bloqueia(self):
        code, _, err = self.entregar(self.mudo, brief=None, perfil=self.PG, extra=["--param", "produto=Garrafa Teste", "--formato", "talking_head"])
        self.assertEqual(code, 2)
        self.assertIn("áudio", err)

    def test_nivel_nao_existe_em_brief_sem_niveis(self):
        code, _, err = self.entregar(self.vert, brief=None, perfil=self.PG, extra=["--param", "produto=X", "--param", "nivel=2"])
        self.assertEqual(code, 2)


class TestEstruturaEPerfis(Base):
    def test_nucleo_nao_tem_regra_de_marca(self):
        for nome in os.listdir(os.path.join(RAIZ, "ugc")):
            if nome.endswith((".py", ".json")):
                txt = open(os.path.join(RAIZ, "ugc", nome), encoding="utf-8").read().lower()
                for proibido in ("movesmethod", "moves method", "sideshift"):
                    self.assertNotIn(proibido, txt, "%s menciona %s" % (nome, proibido))

    def test_perfis_validos(self):
        for pid in ("movesmethod", "exemplo-produto-afiliado", os.path.join(RAIZ, "campanhas", "_modelo", "perfil.json")):
            P.carregar(pid)

    def test_cta_unico_no_repositorio(self):
        for pasta, _, arqs in os.walk(RAIZ):
            if ".git" in pasta or "tests" in pasta:
                continue
            for a in arqs:
                if a.endswith((".md", ".py", ".json")):
                    txt = open(os.path.join(pasta, a), encoding="utf-8").read()
                    self.assertNotIn("I'm learning how with the free Movesmethod training. Link in my bio.", txt.replace(
                        '"I\'m learning how with the free Movesmethod training"', ""), a)

    def test_textos_modelo_validam_para_todos_os_niveis(self):
        for n in (1, 2, 3):
            itens = roteiro.textos_modelo("movesmethod", "2", {"nivel": n}, 20)
            self.assertEqual(itens[-1]["texto"], CTA)
            self.assertEqual(len(itens), 3 + n)

    def test_roteiro_e_formatos(self):
        code, out, _ = self.cmd("roteiro", "--perfil", "movesmethod", "--brief", "2", "--param", "nivel=3")
        self.assertEqual(code, 0)
        self.assertIn(MOTIVO, out)
        code, out, _ = self.cmd("formatos")
        self.assertEqual(len(out.strip().splitlines()), 13)
        code, out, _ = self.cmd("roteiro", "--perfil", "exemplo-produto-afiliado", "--falando", "--param", "produto=X")
        self.assertEqual(code, 0)

    def test_verificar_e_sugerir_cortes(self):
        code, out, _ = self.cmd("verificar")
        self.assertEqual(code, 0, out)
        code, out, _ = self.cmd("sugerir-cortes", "--raw", self.lead)
        self.assertEqual(code, 0)
        self.assertIn("SUGESTÕES", out)

    def test_perfil_novo_nao_sobrescreve(self):
        with mock.patch.dict(os.environ, {"HOME": self.d, "USERPROFILE": self.d}):
            code, out, err = self.cmd("perfil-novo", "campanha-teste")
            self.assertEqual(code, 0, err)
            self.assertEqual(self.cmd("perfil-novo", "campanha-teste")[0], 2)
            self.assertEqual(self.cmd("perfil-novo", "../fora")[0], 2)

    def test_script_antigo_compatibilidade(self):
        t = self.textos_moves(nivel=3)
        r = subprocess.run([sys.executable, os.path.join(RAIZ, "scripts", "preparar_entrega.py"), "--raw", self.vert, "--brief", "2",
                            "--nivel", "3", "--textos", t, "--saida", self.out, "--data", "2026-12-21", "--sem-ficha", "--preset", "rapido"],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        self.assertEqual(len(self.pastas()), 1)


if __name__ == "__main__":
    unittest.main()

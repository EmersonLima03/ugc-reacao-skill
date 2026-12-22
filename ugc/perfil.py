"""Perfis de campanha: leitura, validação, parâmetros, cartões obrigatórios, legenda e alegações.

Todo o conhecimento de marca vem de campanhas/<id>/perfil.json. Este módulo não tem
nenhuma regra específica de campanha.
"""
import json
import os
import re

from .util import RAIZ, ErroUsuario

RE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
RE_BRIEF = re.compile(r"^[a-z0-9][a-z0-9_-]{0,19}$")
RE_VERSAO = re.compile(r"^\d{2}$")
CABECALHO_MODELO = "(copie para ficha.md e preencha)"


def pastas_de_busca():
    pastas = []
    extra = os.environ.get("UGC_CAMPANHAS_DIR")
    if extra:
        pastas.append(extra)
    pastas.append(os.path.join(RAIZ, "campanhas"))
    pastas.append(os.path.join(os.path.expanduser("~"), ".ugc-reacao", "campanhas"))
    return pastas


def localizar(ref):
    """`ref` é um id de campanha ou o caminho de um perfil.json."""
    if ref and (ref.endswith(".json") or os.sep in ref or "/" in ref):
        if os.path.isfile(ref):
            return os.path.abspath(ref)
        raise ErroUsuario("Perfil não encontrado: %s" % ref)
    if not ref or not RE_ID.match(ref):
        raise ErroUsuario("Id de campanha inválido: %r (use letras minúsculas, números, - e _)." % ref)
    for pasta in pastas_de_busca():
        cand = os.path.join(pasta, ref, "perfil.json")
        if os.path.isfile(cand):
            return cand
    raise ErroUsuario("Perfil da campanha %r não encontrado. Crie um com: python scripts/ugc.py perfil-novo %s"
                      % (ref, ref))


def carregar(ref):
    caminho = localizar(ref)
    try:
        with open(caminho, encoding="utf-8") as f:
            p = json.load(f)
    except ValueError as e:
        raise ErroUsuario("perfil.json inválido (%s): %s" % (caminho, e))
    erros = validar_perfil(p)
    if erros:
        raise ErroUsuario("Perfil %s tem problemas:\n- %s" % (caminho, "\n- ".join(erros)))
    p["_caminho"] = caminho
    p["_pasta"] = os.path.dirname(caminho)
    return p


def validar_perfil(p):
    e = []
    if not isinstance(p, dict):
        return ["o perfil precisa ser um objeto JSON"]
    if not RE_ID.match(str(p.get("id", ""))):
        e.append("campo 'id' ausente ou inválido")
    if not p.get("marca"):
        e.append("campo 'marca' ausente")
    if p.get("formato_saida", "9:16") not in ("9:16", "4:5", "1:1", "16:9"):
        e.append("formato_saida deve ser 9:16, 4:5, 1:1 ou 16:9")
    briefs = p.get("briefs")
    if not isinstance(briefs, dict) or not briefs:
        e.append("o perfil precisa de ao menos um item em 'briefs'")
        return e
    for chave, b in briefs.items():
        if not RE_BRIEF.match(str(chave)):
            e.append("chave de brief inválida: %r" % chave)
            continue
        if not isinstance(b, dict):
            e.append("brief %s precisa ser objeto" % chave)
            continue
        mn, mx = b.get("min"), b.get("max")
        if not all(isinstance(x, (int, float)) for x in (mn, mx)) or not 0 < mn <= mx:
            e.append("brief %s: 'min' e 'max' (segundos) inválidos" % chave)
        for pid, pd in (b.get("parametros") or {}).items():
            if not RE_BRIEF.match(pid) and not re.match(r"^[a-z][a-z0-9_]*$", pid):
                e.append("brief %s: nome de parâmetro inválido %r" % (chave, pid))
            if pd.get("tipo", "inteiro") == "inteiro" and not all(k in pd for k in ("min", "max")):
                e.append("brief %s: parâmetro %s precisa de min e max" % (chave, pid))
        cartoes = b.get("cartoes") or []
        ids = [c.get("id") for c in cartoes]
        if len(ids) != len(set(ids)):
            e.append("brief %s: ids de cartão repetidos" % chave)
        for c in cartoes:
            if not c.get("cta") and not c.get("en"):
                e.append("brief %s: cartão %r sem texto 'en'" % (chave, c.get("id")))
        if cartoes and cartoes[-1].get("cta") is not True and p.get("cta_final", {}).get("obrigatorio"):
            e.append("brief %s: o último cartão deve ser o CTA final (cta: true)" % chave)
    if p.get("cta_final", {}).get("obrigatorio") and not p["cta_final"].get("en"):
        e.append("cta_final.obrigatorio exige cta_final.en")
    al = p.get("alegacoes") or {}
    for item in al.get("exigem_confirmacao", []):
        try:
            re.compile(item["padrao"])
            item["confirmacao"]
        except (re.error, KeyError):
            e.append("alegacoes.exigem_confirmacao: item inválido %r" % item)
    for pad in al.get("padroes_proibidos", []):
        try:
            re.compile(pad)
        except re.error:
            e.append("alegacoes.padroes_proibidos: regex inválida %r" % pad)
    return e


def escolher_brief(p, chave):
    briefs = p["briefs"]
    if chave is None:
        if len(briefs) == 1:
            return next(iter(briefs)), next(iter(briefs.values()))
        raise ErroUsuario("Esta campanha tem vários briefs (%s). Escolha com --brief." % ", ".join(sorted(briefs)))
    chave = str(chave)
    if not RE_BRIEF.match(chave) or chave not in briefs:
        raise ErroUsuario("Brief %r não existe na campanha %s. Opções: %s" % (chave, p["id"], ", ".join(sorted(briefs))))
    return chave, briefs[chave]


def resolver_parametros(brief, valores):
    """Valida `--param nome=valor`. Devolve dict nome -> valor (int ou str)."""
    defs = brief.get("parametros") or {}
    out = {}
    for nome, v in (valores or {}).items():
        if nome not in defs:
            raise ErroUsuario("O parâmetro %r não existe neste brief. Parâmetros válidos: %s"
                              % (nome, ", ".join(defs) or "nenhum"))
    for nome, d in defs.items():
        v = (valores or {}).get(nome)
        rotulo = d.get("rotulo", nome)
        if v is None:
            if d.get("obrigatorio", True):
                raise ErroUsuario("Falta --param %s=... (%s)." % (nome, rotulo))
            continue
        if d.get("tipo", "inteiro") == "inteiro":
            try:
                n = int(str(v))
            except ValueError:
                raise ErroUsuario("--param %s precisa ser um número inteiro (recebi %r)." % (nome, v))
            if not d["min"] <= n <= d["max"]:
                raise ErroUsuario("--param %s=%d fora do permitido (%d a %d): %s." % (nome, n, d["min"], d["max"], rotulo))
            out[nome] = n
        else:
            s = str(v).strip()
            if not s or len(s) > d.get("max", 60) or re.search(r"[\[\]{}\n\r]", s):
                raise ErroUsuario("--param %s inválido (vazio, longo demais ou com [ ] { })." % nome)
            out[nome] = s
    for nome, d in defs.items():
        if nome in out and d.get("ao_menos"):
            base = out.get(d["ao_menos"])
            if base is None or not base <= out[nome] <= base + d.get("no_maximo_mais", 0):
                raise ErroUsuario("--param %s=%s precisa ficar entre %s e %s+%s (%s)." % (
                    nome, out[nome], d["ao_menos"], d["ao_menos"], d.get("no_maximo_mais", 0), d.get("rotulo", nome)))
    return out


def _preencher(txt, params):
    def sub(m):
        return str(params[m.group(1)]) if m.group(1) in params else m.group(0)
    return re.sub(r"\{([a-z_]+)\}", sub, txt or "")


def cartoes_esperados(p, brief, params, substituicoes):
    """Lista de cartões que o vídeo deve mostrar, na ordem. Cartão cujo 'nivel_min' passa do
    nível alcançado não é esperado (e não pode aparecer)."""
    cta = p.get("cta_final") or {}
    nivel = params.get("tentado", params.get("nivel"))
    saida, proibidos = [], []
    for c in brief.get("cartoes") or []:
        if c.get("nivel_min") is not None and (nivel is None or nivel < c["nivel_min"]):
            proibidos.append(_preencher(c.get("en", ""), params))
            continue
        if c.get("cta"):
            en, pt = cta.get("en", ""), cta.get("pt", "")
        else:
            en, pt = _preencher(c["en"], params), _preencher(c.get("pt", ""), params)
        subst = False
        if c["id"] in substituicoes:
            if not c.get("substituivel"):
                raise ErroUsuario("O cartão %r não pode ser substituído neste brief." % c["id"])
            en, pt, subst = substituicoes[c["id"]], "(texto próprio; sem tradução automática)", True
        if re.search(r"\{[a-z_]+\}", en):
            raise ErroUsuario(
                "O cartão %r precisa de um dado que você não informou (%s). Informe com --param, "
                "ou troque o texto com --substituir %s=\"...\" --confirmo texto_proprio."
                % (c["id"], re.search(r"\{([a-z_]+)\}", en).group(1), c["id"]))
        saida.append({"id": c["id"], "en": en, "pt": pt, "substituivel": bool(c.get("substituivel")),
                      "substituido": subst, "cta": bool(c.get("cta")), "rotulo": c.get("rotulo"), "opcional": bool(c.get("opcional"))})
    return saida, proibidos


def legenda(p, brief, params):
    modelo = brief.get("legenda")
    if not modelo:
        return None
    txt = _preencher(modelo, params)
    return txt


def checar_legenda(p, txt, params=None):
    """Devolve lista de erros da legenda segundo o perfil."""
    erros = []
    if txt is None:
        return erros
    if re.search(r"\{[a-z_]+\}|\[[a-z ]+\]", txt):
        erros.append("a legenda ainda tem campo sem preencher: %s" % txt)
    div = p.get("divulgacao") or {}
    if div.get("obrigatoria") and not txt.startswith(div.get("prefixo", "#ad")):
        erros.append("a legenda precisa começar com %s" % div.get("prefixo", "#ad"))
    leg = p.get("legenda") or {}
    for w in leg.get("palavras_obrigatorias", []):
        w = _preencher(w, params or {})
        if w.lower() not in txt.lower():
            erros.append("a legenda precisa conter %r" % w)
    for h in leg.get("hashtags_obrigatorias", []):
        if h.lower() not in txt.lower():
            erros.append("a legenda precisa conter %s" % h)
    return erros


def checar_alegacoes(p, textos, confirmacoes_dadas):
    """textos: lista de strings (cartões + legenda). Devolve lista de erros."""
    erros = []
    al = p.get("alegacoes") or {}
    for t in textos:
        baixo = t.lower()
        for f in al.get("frases_proibidas", []):
            if f.lower() in baixo:
                erros.append("texto com expressão proibida pelo perfil: %r em %r" % (f, t))
        for pad in al.get("padroes_proibidos", []):
            if re.search(pad, t, re.I):
                erros.append("texto com expressão proibida pelo perfil (padrão %s): %r" % (pad, t))
        for item in al.get("exigem_confirmacao", []):
            if re.search(item["padrao"], t, re.I) and item["confirmacao"] not in confirmacoes_dadas:
                erros.append("o texto %r contém algo que exige confirmação (%s). Se for verdade e permitido, "
                             "use --confirmo %s." % (t, item.get("motivo", item["confirmacao"]), item["confirmacao"]))
    return erros


def ficha_status(p):
    """('ok'|'ausente'|'modelo', caminho)"""
    for pasta in (p["_pasta"], os.path.join(os.path.expanduser("~"), ".ugc-reacao", "campanhas", p["id"])):
        cand = os.path.join(pasta, "ficha.md")
        if os.path.isfile(cand):
            with open(cand, encoding="utf-8", errors="replace") as f:
                if CABECALHO_MODELO in f.read(400):
                    return "modelo", cand
            return "ok", cand
    return "ausente", os.path.join(p["_pasta"], "ficha.md")


def formatos():
    with open(os.path.join(RAIZ, "ugc", "formatos.json"), encoding="utf-8") as f:
        return json.load(f)

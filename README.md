# ugc-reacao — skill de edição de vídeos UGC (Claude Code)

Skill do Claude Code que transforma uma gravação bruta de criador em um **pacote pronto para o upload** numa campanha de vídeos curtos (Reels, TikTok, Shorts): confere o formato, apara silêncio do começo e do fim, coloca texto em inglês na tela, exporta em 9:16 e monta a legenda e o checklist.

Foi feita para uma campanha de criadores na SideShift. Os briefs, as legendas e os textos de tela de exemplo vêm do documento dessa campanha; para outra campanha, edite os dicionários `BRIEFS`, `LEGENDAS` e `TELA` em `scripts/preparar_entrega.py`.

## O que tem aqui

| Arquivo | Para quê |
|---|---|
| `SKILL.md` | Fluxo de uso, regras fixas e regras de edição |
| `scripts/preparar_entrega.py` | Confere o bruto, apara começo e fim, exporta, mede o loudness e cria a pasta de entrega |
| `scripts/texto_tela.py` | Texto na tela (faixa superior) com tempos definidos num JSON |
| `referencias/movesmethod/padroes.md` | Padrão visual de edição (área segura, texto, gancho, CTA) |
| `referencias/movesmethod/checklist-conformidade.md` | Checklist por brief |
| `referencias/movesmethod/pacote-entrega.md` | Modelo do pacote, nomeação dos arquivos e comandos |
| `referencias/movesmethod/roteiro-gravacao.md` | Roteiro de gravação com cuidados de segurança |
| `referencias/movesmethod/ficha-brief.template.md` | Modelo da ficha da campanha (copie e preencha) |

## Requisitos

- Windows (o texto na tela usa `C:/Windows/Fonts/arial.ttf`).
- Python 3.10+ (só biblioteca padrão).
- FFmpeg e FFprobe no `PATH` (testado com FFmpeg 9.1).

## Instalação (Claude Code)

Copie a pasta para `~/.claude/skills/ugc-reacao` (no Windows: `%USERPROFILE%\.claude\skills\ugc-reacao`).

## Uso

```powershell
python scripts/preparar_entrega.py --raw "bruto.mp4" --brief 2 --nivel 3 --textos "textos.json"
```

Cria `~/Downloads/movesmethod-entregas/AAAA-MM-DD_brief2_v01/` com o MP4 final, `pacote.md` (legenda pronta, textos EN/PT, checklist), `checagem.json` e `textos.json`. Detalhes e outros exemplos em `referencias/movesmethod/pacote-entrega.md`.

Briefs que dependem de uma frase pessoal ou de uma alegação (3, 4 e 5) só rodam com `--confirmo-verdade` ou `--confirmo-alegacao`, de propósito.

## Estado dos testes

**Testado:** Brief 2 com um clipe vertical; corte de silêncio no começo; texto na tela com quebra de linha; recusa do Brief 3 sem `--confirmo-verdade`; recusa de duração fora do brief.

**Não testado:** Briefs 1, 4 e 5 com bruto real; vídeo com trilha; vídeo horizontal; macOS e Linux.

## Avisos

- A skill não posta nada e não envia nada para nenhuma plataforma.
- Verifique cada alegação e cada regra no briefing oficial da sua campanha. Este repositório não substitui o documento da marca.
- Não copie fala, legenda, música ou história de outros criadores.
- Não é um projeto oficial da SideShift nem de nenhuma marca.

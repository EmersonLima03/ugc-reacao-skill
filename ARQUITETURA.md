# Arquitetura e plano de migração

Objetivo: a `ugc-reacao` deixa de ser "a skill da Moves Method" e passa a ser uma skill geral de edição de vídeo UGC. A Moves Method vira **um perfil de campanha** (exemplo real). Nenhuma regra de marca fica dentro do código do núcleo.

## 1. Camadas

```
ugc-reacao-skill/
├─ SKILL.md                    núcleo geral: fluxo, regras de honestidade, comandos
├─ README.md                   uso geral primeiro; Moves Method como exemplo
├─ ARQUITETURA.md              este arquivo
├─ ugc/                        NÚCLEO (Python, só biblioteca padrão; sem nome de marca)
│  ├─ util.py                  ffprobe/ffmpeg, rotação, loudness, true peak, fonte
│  ├─ perfil.py                carregar/validar perfil, parâmetros, cartões, legenda, alegações
│  ├─ textos.py                validação e desenho de texto (área segura, quebra, 2 linhas)
│  ├─ entrega.py               pipeline: cortes, enquadramento, áudio, export, conferência, pacote
│  ├─ roteiro.py               roteiro de gravação, ficha de briefing, perfil novo, esqueleto de textos
│  └─ formatos.json            os 13 formatos UGC (fala?, estrutura, cuidados, confirmações)
├─ scripts/
│  ├─ ugc.py                   CLI única (subcomandos)
│  ├─ preparar_entrega.py      COMPATIBILIDADE: interface antiga da Moves Method
│  └─ texto_tela.py            COMPATIBILIDADE: interface antiga do texto na tela
├─ campanhas/                  PERFIS (regras da marca, fora do núcleo)
│  ├─ _modelo/                 perfil genérico + ficha de briefing em branco
│  ├─ movesmethod/             exemplo real (perfil.json + docs da campanha)
│  └─ exemplo-produto-afiliado/  segundo perfil (fictício) para provar que o núcleo é geral
├─ docs/                       briefing → ficha, formatos, conferência, limitações
└─ tests/                      testes com clipes sintéticos (ffmpeg), 2 perfis
```

Campanhas particulares do usuário ficam fora do git: `~/.ugc-reacao/campanhas/<id>/perfil.json` (o CLI procura lá também) ou `campanhas/<id>/` local (ignorado pelo `.gitignore`).

## 2. O que é núcleo e o que é perfil

| Núcleo (`ugc/`) | Perfil (`campanhas/<id>/perfil.json`) |
|---|---|
| Cortes, junção de takes, enquadramento, rotação | Duração por brief |
| Texto na tela, legendas SRT, área segura | Textos obrigatórios (cartões), CTA final |
| Áudio: ruído, música, loudness, true peak | Alvo de loudness, regra de música |
| Presets de saída (9:16, 4:5, 1:1, 16:9) | Formato de saída exigido, limite de MB |
| Pacote, conferência, "não verificado" | Legenda, `#ad`/`#publi`, hashtags |
| Gating genérico (`--confirmo X`) | Alegações proibidas e as que exigem confirmação |
| Validações de entrada | Caminho de upload, regra de aprovação e postagem |

## 3. Plano de migração (sem apagar o que já funcionava)

| Antes | Agora | Compatibilidade |
|---|---|---|
| `scripts/preparar_entrega.py --brief N` | `scripts/ugc.py entregar --perfil movesmethod --brief N` | O script antigo continua existindo e repassa para o novo (mesmas flags principais) |
| `scripts/texto_tela.py` | `ugc/textos.py` | O CLI antigo continua, agora com validação |
| `referencias/movesmethod/*.md` | `campanhas/movesmethod/*.md` (movidos com `git mv`) | Histórico preservado |
| Dicionários `BRIEFS`/`LEGENDAS`/`TELA` no script | `campanhas/movesmethod/perfil.json` | Mesmo conteúdo, CTA do Brief 2 corrigida |
| `ficha-brief.md` privada | `campanhas/<id>/ficha.md` (ignorada pelo git) | Copie a ficha antiga para o novo caminho |

## 4. Etapas de implementação (cada uma testável sozinha)

1. Núcleo de utilidades e leitura de perfil (`util.py`, `perfil.py`) e perfil Moves Method.
2. Validação e desenho de texto (`textos.py`).
3. Pipeline de entrega (`entrega.py`) + CLI `ugc.py` + scripts de compatibilidade.
4. Roteiro, ficha de briefing, perfil novo, formatos.
5. Testes com clipes sintéticos (2 perfis).
6. Documentação, `.gitignore`, revisão de privacidade.

## 5. Decisões que o usuário deve confirmar

Ver o resumo final. As principais: cartão do CTA com fonte reduzida para caber em 2 linhas; significado de "número alcançado"; licença do repositório; sincronizar a skill instalada em `~/.claude/skills/ugc-reacao`.

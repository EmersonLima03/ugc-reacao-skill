# ugc-reacao — skill de edição de vídeos UGC (Claude Code)

Você grava, a skill edita. Serve para **qualquer campanha, marca, produto, app ou conteúdo seu**: corta, junta takes, enquadra (9:16, 4:5, 1:1, 16:9), coloca texto e legendas, ajusta áudio e monta um **pacote de entrega** com legenda, textos, quadros de conferência e a lista do que **não** foi verificado.

As regras de cada marca ficam em **perfis** (`campanhas/<id>/perfil.json`), não no código. A campanha **Moves Method** é o perfil de exemplo real; `exemplo-produto-afiliado` (fictício) prova que o núcleo é geral. Arquitetura e plano de migração: [`ARQUITETURA.md`](ARQUITETURA.md).

A skill **não posta nada, não envia nada a plataforma nenhuma e não mexe em contas.**

## Uso geral (qualquer campanha)

```powershell
python scripts/ugc.py verificar                       # ffmpeg, filtros, fonte, dependências opcionais
python scripts/ugc.py perfil-novo minha-campanha      # cria perfil + ficha em ~/.ugc-reacao/campanhas (fora do git)
python scripts/ugc.py formatos                        # 13 formatos UGC
python scripts/ugc.py roteiro --perfil minha-campanha # roteiro de gravação (--falando para a versão com fala)
python scripts/ugc.py sugerir-cortes --raw bruto.mp4  # sugere trechos parados/silenciosos (não corta)
python scripts/ugc.py entregar --perfil minha-campanha --raw bruto.mp4 --inicio 2 --fim 30 --textos textos.json
```

Recursos de `entregar`: `--cortes` (vários takes), `--aparar-auto` (conservador, avisa), `--enquadramento bloquear|centro|barras`, `--formato-saida`, `--srt`, `--musica-arquivo/--musica/--musica-fonte`, `--reduzir-ruido`, `--ia`, `--confirmo`, `--param`, `--substituir`, `--permitir-nao-pronto`. Tudo é validado **antes** de exportar; a exportação acontece numa pasta temporária e só vira entrega se terminar. Detalhes: `python scripts/ugc.py entregar --help`.

Briefing novo: [`docs/briefing-para-ficha.md`](docs/briefing-para-ficha.md) (fato confirmado × inferência × ponto em aberto). Conferência: [`docs/conferencia.md`](docs/conferencia.md). Limites: [`docs/limitacoes.md`](docs/limitacoes.md).

## Exemplo: Moves Method

```powershell
python scripts/ugc.py textos-modelo --perfil movesmethod --brief 2 --param nivel=3 --duracao 20 --saida textos.json
python scripts/ugc.py entregar --perfil movesmethod --brief 2 --param nivel=3 --raw bruto.mp4 --inicio 3.5 --fim 24 --textos textos.json
```

Brief 2 (sem falar): cartões na ordem abertura → motivo pessoal ("I'm practising because I sit a lot.", só se for verdade) → números até o alcançado → CTA exato "Watch the free Movesmethod training through the link in my bio.". A interface antiga (`scripts/preparar_entrega.py --brief 2 --nivel 3`) continua funcionando. Docs da campanha: `campanhas/movesmethod/`. A ficha da campanha é privada: crie com `ugc.py ficha-nova movesmethod` (ou `--sem-ficha`, registrado no pacote).

## Requisitos

Python 3.9+ (só biblioteca padrão); FFmpeg e FFprobe no `PATH` (filtros drawtext e loudnorm; `subtitles` para `--srt`). Fonte: Arial Bold do Windows ou DejaVu/Liberation/Arial no macOS/Linux, ou `--fonte`. Opcional: skill `cut-silences` (esperas no meio de vídeo com fala).

## Instalação (Claude Code)

Copie a pasta para `~/.claude/skills/ugc-reacao` (Windows: `%USERPROFILE%\.claude\skills\ugc-reacao`).

## Estado dos testes

`python -m unittest discover -s tests -v` (≈ 4–5 min; gera clipes sintéticos com ffmpeg, nenhum vídeo real): **56 testes, 56 passam** no Windows 11, Python 3.12, FFmpeg 9.1, na última execução registrada antes do commit. Cobrem: Brief 2 válido, nível inválido, CTA exato, motivo pessoal, textos sobrepostos / fora da duração / longos, vídeo horizontal (bloqueio, recorte, barras), rotação de celular, sem áudio, música com nome e fonte, loudness fora do alvo, limite de MB, duração fora do brief, Brief 3 sem confirmação, pasta existente, falha no meio sem entrega parcial, path traversal, vários takes, corte manual/automático, legendas .srt, saída 16:9, formato que exige áudio, preço sem confirmação, promessa enganosa, perfil genérico sem vazar regras da Moves Method.

**Não testado:** Briefs 1, 4 e 5 com **bruto real** (o Brief 1 foi testado com clipe sintético); Briefs 3–5 não têm cartões validados no perfil (saem como RASCUNHO); macOS e Linux; vídeos reais de celular (só sintéticos); legibilidade real do texto em tela de celular (cálculo de largura é estimado); mix de música com voz real; `--reduzir-ruido` com ruído real; a skill `cut-silences`.

## Privacidade e licença

- O `.gitignore` bloqueia vídeos, áudios, imagens, legendas, fichas preenchidas, campanhas particulares, entregas e temporários. Contas, links e documentos da campanha **não** vão no repositório: use `~/.ugc-reacao/campanhas/`.
- **Este repositório não tem licença definida.** Sem licença, ninguém além do autor tem permissão de reutilizar o código. A escolha da licença é do autor.
- Os textos de campanha em `campanhas/movesmethod/perfil.json` vêm do briefing da marca; confira sempre o documento atual. Não é projeto oficial da SideShift nem de marca nenhuma.
- Não copie fala, legenda, música ou história de outros criadores.

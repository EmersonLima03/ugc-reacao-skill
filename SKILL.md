---
name: ugc-reacao
description: Edição de vídeos UGC (criador grava, a skill edita) para qualquer campanha, marca, produto ou conteúdo. Corta, junta takes, enquadra 9:16/4:5/1:1/16:9, coloca texto e legendas, normaliza áudio, gera pacote de entrega com legenda, textos, quadros de conferência e lista do que NÃO foi verificado. Regras da marca ficam em perfis (campanhas/<id>/perfil.json); Moves Method é o perfil de exemplo. Use quando o usuário mandar vídeo bruto, briefing, pedir roteiro de gravação, conferir conformidade ou preparar o envio.
---

# ugc-reacao — núcleo geral de edição UGC + perfis de campanha

Não posta nada, não envia nada a plataforma nenhuma, não mexe em contas. Quem faz upload e postagem é o criador.

## Camadas
- **Núcleo** (`ugc/`, `scripts/ugc.py`): edição e conferência. Sem regra de marca.
- **Perfis** (`campanhas/<id>/perfil.json`): duração, textos obrigatórios, CTA, legenda, #ad/#publi, música, alegações, caminho de upload, checklist. Particulares ficam em `~/.ugc-reacao/campanhas/` (fora do git).
- **Formatos** (`ugc/formatos.json`, `python scripts/ugc.py formatos`): talking head, sem falar + texto, voiceover + b-roll, reação, demonstração, unboxing, review, antes/depois, problema→tentativa→resultado, desafio com níveis, rotina, cortes de live, achadinhos/afiliados.

## Fluxo

1. **Briefing → ficha.** Briefing novo (texto colado, PDF, doc): `python scripts/ugc.py perfil-novo <id>` e preencha `ficha.md` separando **fato confirmado (com fonte)**, **inferência** e **ponto em aberto**; conflito entre briefing antigo e mensagem nova: vale a nova e o conflito é sinalizado. Nunca invente duração, CTA, legenda, alegação, preço, resultado, prazo, regra de música ou exigência de plataforma. **Antes de editar, mostre um resumo curto do que entendeu e do que falta** (se a falta mudar o vídeo, pergunte).
2. **Roteiro.** `ugc.py roteiro --perfil <id> --brief <n> [--falando]`. Ofereça versão falando e sem falar quando o brief permitir; não obrigue inglês falado se texto na tela vale. Pesquise referências só se o usuário pedir ou o brief exigir, e só para estrutura, nunca para copiar fala, legenda, música ou história.
3. **Receber o bruto.** Pergunte: arquivo(s), brief, parâmetros reais (ex.: nível alcançado, idade), música usada (nome e fonte).
4. **Cortes.** Olhe o vídeo. `ugc.py sugerir-cortes` lista parados/silêncios (só sugere). Decida `--inicio/--fim` ou `--cortes`. `--aparar-auto` é opcional, conservador e avisa. Esperas no meio em vídeo com fala: skill opcional `cut-silences`; sem ela use `--cortes`. Cortar não pode mudar o sentido nem esconder falha que o brief pede para manter.
5. **Textos.** `ugc.py textos-modelo ...` gera o esqueleto; ajuste os tempos (contam no vídeo **já cortado**).
6. **Entregar.** `ugc.py entregar --perfil <id> --brief <n> --raw ... --textos ...` (opções: `--help`). Valida tudo antes de exportar; erro crítico = nada publicado.
7. **Conferir de verdade.** Abra os PNG de `conferencia/` (≥720 px) e confira texto, área segura, ortografia, ação, falha mantida, CTA. Só então diga o que foi **conferido automaticamente**, **conferido visualmente** e **não verificado**.

Nunca diga "perfeito" ou "pronto para postar" com item crítico sem conferir.

## Regras fixas (honestidade)
1. Rosto, corpo, voz e resultado reais do criador. Sem criador por IA, troca de rosto, resultado simulado ou antes/depois falso.
2. IA só para transcrição, limpeza de áudio ou sugestão de corte; declare (`--ia "..."`) e confira o resultado.
3. Música só com direito de uso confirmado; registre nome e fonte (`--musica`, `--musica-fonte`). Sem música é válido. A skill nunca inventa nome.
4. Alegações de saúde, dinheiro, estudo, preço, desconto, garantia ou resultado só com fonte/confirmação e dentro do brief (o perfil define; `--confirmo <nome>` só se for verdade).
5. Segurança física: parar se doer; nada forçado.
6. Não copiar fala, legenda, música, história ou identidade de outro criador.

## Dependências
- Obrigatórias: Python 3.9+, ffmpeg e ffprobe (com drawtext, loudnorm). Cheque com `python scripts/ugc.py verificar`.
- Opcional: skill `cut-silences` (esperas no meio, com transcrição). Ausente: `verificar` avisa e vale o fluxo manual (`sugerir-cortes` + `--cortes`).
- Perfil com `exige_ficha: true` bloqueia sem `ficha.md` (crie com `ficha-nova`); `--sem-ficha` dispensa e registra no pacote.

## Comandos
```powershell
python scripts/ugc.py verificar
python scripts/ugc.py roteiro --perfil movesmethod --brief 2 --param nivel=3
python scripts/ugc.py textos-modelo --perfil movesmethod --brief 2 --param nivel=3 --duracao 20 --saida textos.json
python scripts/ugc.py entregar --perfil movesmethod --brief 2 --param nivel=3 --raw bruto.mp4 --inicio 3.5 --fim 24 --textos textos.json
```

## Limites reais
Veja `docs/limitacoes.md` (o que faz sozinha, o que precisa de escolha, o que exige olho humano) e o estado dos testes no `README.md`. Perfil Moves Method: Briefs 3, 4 e 5 não foram testados com bruto real e têm cartões não validados (saem como RASCUNHO).

# Padrão visual de edição — Moves Method

Este arquivo é de **estilo e de formato**. Para conteúdo, valem `ficha-brief.md` e `checklist-conformidade.md`.

## 1. Formato técnico (o script já faz)

- **9:16, 1080x1920**, 30 fps, H.264 + AAC, `yuv420p`, `faststart`.
- **Loudness -14 LUFS** (tolerância ±1).
- **Até 60 MB.**
- Preparar com `scripts/preparar_entrega.py`. Ele confere e exporta.

## 2. Área segura (onde o texto pode e não pode ficar)

Em 1080x1920, use a faixa de **y = 150 a y = 1520** para conteúdo. Fora dela fica a interface das plataformas.

| Faixa | Uso |
|---|---|
| y 0–150 | Reservada (barra de status e topo da interface). Nada aqui. |
| **y 180–600** | **Texto principal** (cartão de texto, nome do nível, gancho). |
| y 600–1400 | Corpo e movimento. **Nada de texto aqui**, para não cobrir corpo nem rosto. |
| y 1400–1520 | Legenda do app, se houver. Evitar texto. |
| y 1520–1920 | Interface das plataformas. Nada aqui. |

## 3. Texto na tela

- **Tamanho:** 60 px no mínimo em 1080 de largura, fonte sem serifa (Arial), branca.
- **Fundo:** caixa preta semitransparente (`box=1`, `boxcolor=black@0.55`), para ler em qualquer fundo.
- **Quebra:** automática em 26 caracteres por linha. Máximo de 2 linhas por cartão.
- **Um cartão por vez.** Os tempos não podem se sobrepor.
- **Entrada e saída no tempo da ação:** o cartão entra quando o movimento começa e sai quando termina.
- **Texto em inglês** (EN). A tradução (PT) fica no `pacote.md` para você conferir. Não entra no vídeo.
- **Nome do nível ou movimento** no cartão: "Level 1: Deep squat", "1. Both knees", etc.

## 4. Gancho (primeiros 2 segundos)

- O texto do gancho **aparece no frame 0** (não depois de 1 s).
- Gancho = pergunta ou problema em uma linha curta (Brief 2: "If you can't do this now, how will you do it at 70?").
- Mantém o texto por 3 s e sai antes do primeiro movimento.

## 5. Movimento e câmera

- **Enquadramento:** corpo inteiro, câmera parada, sem cortes nos movimentos.
- **Nunca cobrir o corpo ou o rosto** com texto, logo ou sobreposição.
- **Cada movimento: 3 a 8 s.** O cartão do nível fica no movimento inteiro.
- **Tentativa e falha** ficam no vídeo quando o brief pede. Não cortar a falha para parecer melhor.
- **Zoom** só para destacar um detalhe, nunca para esconder a falha.

## 6. Silêncio e espera

- O script corta **silêncio e espera do começo e do fim** (`silencedetect`, -35 dB, mínimo 0,3 s).
- **Esperas no meio** (ex.: pausa para respirar): cortar com a skill `cut-silences`, mantendo a respiração se o movimento precisar.
- Não cortar o movimento em si. Cortar só o tempo parado.

## 7. Final (CTA)

- Pose parada **1 a 2 s** com o texto de fechamento.
- Texto em inglês: "Watch the free Movesmethod training through the link in my bio."
- Brief 1 pede também: "Which level did you get to? Tell me in the comments." (é a CTA do brief, não da referência)
- Brief 2 não pede comentário.

## 8. Música e áudio

- **Liberada para uso comercial** (ex.: Pixabay Music). Nome anotado na nota de envio.
- Nada de música popular, em alta ou de terceiros (o brief proíbe).
- Trilha baixa e sem fala (se houver fala, ela fica no topo).
- Sem trilha, o texto precisa estar bem sincronizado com o movimento.

## 9. O que NÃO copiar das referências

Reels de referência servem só para **ritmo e formato**. Nunca copiar:
- a fala, o texto exato, a legenda ou as hashtags de outro criador;
- a história pessoal ou o gancho de outro criador (use só se for verdade para você);
- o CTA de outras marcas (ex.: "comente uma palavra para receber um guia");
- a música.

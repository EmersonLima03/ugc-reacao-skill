# Checklist de conformidade — Moves Method (perfil `movesmethod`)

Usar antes de cada upload. O `pacote.md` já traz o que foi medido; **tudo aqui que não é número você confere olhando**. Se o briefing atual da marca divergir deste arquivo, vale o briefing mais recente e o conflito deve ser sinalizado.

## A. Todos os briefs

**Técnico (o script mede; falha crítica bloqueia a entrega)**
- [ ] 9:16, 1080x1920, MP4, até 60 MB, 30 fps
- [ ] Loudness -14 LUFS (±1) e true peak até -1 dBTP; sem áudio = "sem áudio", não "aprovado"
- [ ] Duração dentro do brief
- [ ] Metadados de local/aparelho removidos
- [ ] Sem barras pretas (conteúdo preenche o quadro)

**Conteúdo (você confere)**
- [ ] Tudo em inglês: texto na tela e legenda (falar não é obrigatório; texto na tela vale)
- [ ] "Movesmethod" dito ou mostrado
- [ ] Último cartão, exato: "Watch the free Movesmethod training through the link in my bio."
- [ ] Legenda começa com **#ad** e tem **Movesmethod** e **#movesmethod**
- [ ] Nenhuma promessa de cura, nenhuma garantia de resultado
- [ ] Challenge de 28 dias, se citado, nunca chamado de grátis
- [ ] Sem IA gerando pessoa, voz ou resultado
- [ ] Nada copiado de referência (fala, legenda, história, música, CTA)
- [ ] Música opcional. Se houver: direito de uso comercial confirmado, nome e fonte registrados. Sem música é válido

**Visual (olhar os quadros em `conferencia/`)**
- [ ] Texto no topo (y 180–600), nada entre y 600–1400
- [ ] Texto não cobre corpo nem rosto
- [ ] Gancho visível já no começo
- [ ] Todo texto legível no celular (cartões longos, como o CTA, são reduzidos automaticamente até 44 px)
- [ ] Nenhum caractere faltando

**Segurança**
- [ ] Nenhum movimento forçado; parar se doer
- [ ] Parede ou cadeira por perto

## B. Brief 2 — Get up off the floor 3 ways (15–25 s)

Ordem exata dos cartões (o script recusa outra ordem ou outro texto):
1. "If you can't do this now, how will you do it at 70?"
2. "I'm practising because I sit a lot." — **motivo pessoal: tem de ser verdadeiro.** Outro motivo real: `--substituir motivo="..." --confirmo texto_proprio`
3. rótulos WAY 1 · WAY 2 · WAY 3 + "Get up using both knees." · "Get up using one knee." · "No hands, no knees." — só até o número alcançado
4. "Watch the free Movesmethod training through the link in my bio."

- [ ] Mostra as formas na ordem: dois joelhos → um joelho → sem mãos e sem joelhos
- [ ] **Parar onde falhar e manter a tentativa** no vídeo
- [ ] `--param nivel=N`: último número **concluído** com sucesso (vai na legenda). Se você tentou e falhou o seguinte, acrescente `--param tentado=N+1`: os cartões vão até o tentado, a legenda usa o concluído
- [ ] Legenda exata do brief, só com o número real: `#ad If you can't do this now, how will you do it at 70? I got to number N, and I'm learning the rest with Movesmethod. Which one gets you? #movesmethod`
- [ ] Não pede comentário (o brief 2 não tem esse CTA)

## C. Brief 1 — Squat levels (30–45 s)

Cartões: abertura com idade real → níveis até o alcançado → "Which level did you get to? Tell me in the comments." → CTA exato.
- Abertura do perfil: "There are 5 squat levels, and I'm {idade}. Let's see how far I get." **Só com idade verdadeira** (`--param idade=N`). Sem idade: `--substituir abertura="..." --confirmo texto_proprio` (o brief também prevê uma variação para quem treina bastante: confira no documento da marca).
- Níveis: 1 Deep squat (5 s) · 2 Horse stance (5 s) · 3 Toe squat · 4 Side to side squat · 5 Sit on the floor, no hands.
- [ ] Parar onde falhar e manter a falha
- [ ] Legenda: `#ad I got to level N of these 5 Movesmethod squat levels. Where do you fail? Save this and try it tomorrow. #movesmethod`
- [ ] Pede comentário (o brief 1 tem esse CTA)

## D. Briefs 3, 4 e 5 — NÃO testados com bruto real, perfil incompleto

O perfil só valida o CTA final e a legenda; os cartões do meio **não são validados** e o pacote sai marcado como **RASCUNHO**.
- **Brief 3** (`--confirmo verdade`): só se for verdade que você tem muitos vídeos de alongamento salvos e continua rígido.
- **Brief 4** (`--confirmo alegacao`): só com a fonte do estudo recebida da marca. Sem fonte, não gravar.
- **Brief 5** (`--confirmo verdade --param idade=N`): só se for verdade, com idade real.
- Garantia/dinheiro de volta só com confirmação escrita da marca (`--confirmo garantia_escrita`).

## E. O que dizer na entrega

Sempre listar **conferido automaticamente**, **conferido visualmente** (quais quadros foram vistos) e **não verificado**. Nunca "perfeito" ou "pronto para postar" com item crítico sem conferência.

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

## Lições de edição (valem para qualquer campanha)
Aprendidas na edição real dos Briefs 1 e 2 (detalhes em `docs/licoes-de-edicao.md`).
1. **Identifique cada clipe pelo movimento**, não pela ordem/nome do arquivo. Faça uma folha de contato (`ffmpeg ... fps=2,tile`) e confirme detalhes pequenos olhando de perto (calcanhar no chão? pés na largura dos ombros?).
2. **Descarte clipe que não pertence ao brief** e **troque a tomada fraca** quando houver regravação melhor. Registre no resumo quais arquivos entraram e quais foram descartados.
3. **Troca de texto sem sobreposição**: o fim de um cartão é exclusivo (um some exatamente quando o outro entra). Nunca duas frases ao mesmo tempo na mesma zona da tela. A validação recusa sobreposição por zona.
4. **Rótulo do topo nunca cobre o rosto** (estilo `referencia`): a skill renderiza o vídeo sem texto e confere a 10 quadros/s se há cabeça/cabelo sob cada rótulo (`rotulo_livre_do_rosto`, crítico). Quando você está em pé o rosto sobe: esconda o rótulo nesse trecho (divida o cartão) em vez de cobrir. Texto grande sobre o corpo também começa abaixo do rosto (`y` no cartão).
5. **Gesto de falha antes do CTA**: mostre a reação/gesto de falha ainda no momento da falha; no CTA, mãos neutras ou apontando para baixo (para o link). Nunca deixe um polegar para baixo coincidir com o CTA. Se o corte do gesto invadir o CTA, termine o corte antes do gesto acabar e abra o CTA em outro trecho neutro.
6. **Número da legenda = último nível CONCLUÍDO**, não o tentado que falhou (`--param nivel=4 --param tentado=5`). Corte antes de apoiar a mão/chão se o brief pede falha honesta.
7. **Música só com licença comercial registrada** (nome, fonte, link, licença no pacote). Sem licença clara não é "pronto".
8. **Quadros de conferência e checklist honesto antes de chamar o pacote de utilizável**: abertura, cada nível/movimento, falha e CTA; status sempre "CONFERÊNCIA HUMANA PENDENTE".
9. **Abertura com movimento**: pode usar até 2 s de aquecimento/preparação (ex.: elevação de joelhos) como fundo do texto de abertura, **sem** rótulo de nível e cortando para o primeiro nível antes de parecer um exercício do brief. Se confundir a leitura dos quadros de conferência, use o começo do primeiro nível (posicionando/descendo).
10. **Texto de abertura não cobre o rosto**: comece abaixo da cabeça (`y` no cartão) e reduza um pouco o tamanho se precisar; o texto grande sai antes de o rosto descer para a zona dele.
11. **Movimento definido pelos pés** (ponta dos pés, calcanhar no chão, largura dos pés): pés e calcanhares inteiros visíveis e a instrução não cobre a parte decisiva. Suba a instrução (`y`, `tamanho` no cartão) e segure o melhor quadro tempo suficiente para entender o movimento.
12. **Nenhuma tela fora do brief**: só os cartões do perfil (o perfil marca `opcional` o que pode faltar). Tela extra pedida em versão anterior sai se o usuário pedir.
13. PC com pouca memória livre: `UGC_FFMPEG_THREADS=1`; abra o mesmo arquivo duas vezes (`--raw` repetido) se um trecho for voltar no tempo dentro do mesmo clipe.
14. **Teste de níveis/movimentos: execução completa**: cada etapa começa na posição inicial visível por 0,7–1 s (ex.: em pé), mostra a entrada, a posição final e o retorno quando o nível pede. Nunca corte direto para a posição final só para encurtar. Com limite de duração, encurte pausas, tempo ocioso, aquecimento e telas, **não** a execução (nem a descida nem a posição inicial; não acelere o movimento).
15. **Um texto grande por vez**: ao entrar o primeiro nível, o texto de abertura sai; abertura + rótulo + instrução nunca juntos. O rótulo do nível entra com o usuário já em pé; se a cabeça encostar no rótulo (check `rotulo_livre_do_rosto`), atrase o rótulo até a cabeça sair e deixe a instrução entrar no começo do nível.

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

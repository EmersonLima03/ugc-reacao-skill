# Lições de edição (gerais)

Cada regra nasceu de um erro real e tem uma checagem ou um item de checklist.

| Regra | Como a skill ajuda | Você precisa |
|---|---|---|
| Troca de textos sem sobreposição | cartões usam `gte(t,ini)*lt(t,fim)` (fim exclusivo); `validar()` recusa sobreposição na mesma zona; teste `test_troca_de_texto_sem_sobreposicao` | conferir o quadro da troca (`--quadro troca=T`) |
| Rótulo do topo não cobre o rosto | check crítico `rotulo_livre_do_rosto` (vídeo sem texto, 10 quadros/s); teste `test_rotulo_nao_cobre_rosto` | dividir o cartão do rótulo quando o rosto sobe; olhar os quadros |
| Texto grande sobre o corpo fora do rosto | campo `y` (px) no cartão; zona 10%–75% da altura | escolher o `y` abaixo da cabeça |
| Gesto de falha antes do CTA | nada automático (depende da imagem) | olhar o quadro "falha" e o do CTA |
| Número da legenda = concluído | `--param nivel` (legenda) e `--param tentado` (cartões); teste `test_tentado_diferente_de_concluido` | informar os dois corretamente |
| Música com licença | `--musica-arquivo` exige `--musica-licenca`; pacote registra nome/fonte/link/licença | só usar música com direito comercial |
| Clipe pela cena, não pelo nome | `sugerir-cortes` e folha de contato | confirmar o movimento olhando |
| Descartar/substituir tomada | `--cortes` por clipe; `pacote.md` lista cortes | registrar o que foi descartado |
| Conferência honesta | `conferencia/*.png` (+ `--quadro rotulo=tempo`), `pacote.md` com 3 listas | marcar o que olhou |
| Abertura com aquecimento (até 2 s) | nada automático; o cartão de abertura não leva rótulo, e o primeiro nível começa com rótulo | cortar para o 1º nível antes de parecer um exercício do brief |
| Texto de abertura fora do rosto | `y` e `tamanho` no cartão; o check de rosto vale só para o rótulo | olhar o quadro da abertura |
| Pés/calcanhares visíveis, instrução não os cobre | `y` e `tamanho` no cartão da instrução (zona 60%–87%) | olhar o quadro dos pés (`--quadro`) |
| Nenhuma tela fora do brief | `validar`: cartão que o perfil não prevê é recusado (exceto os marcados `opcional`) | não pedir/adicionar telas extras |
| Execução completa por etapa | nada automático (depende da imagem) | quadros `--quadro` de cada etapa: em pé no início (0,7–1 s), entrada, posição final, retorno; sob limite de tempo, cortar pausas/telas, não a execução |
| Um texto grande por vez | `validar` recusa sobreposição por zona; o check de rosto sinaliza rótulo sobre a cabeça | abertura sai quando entra o nível 1; atrasar o rótulo se a cabeça tocar nele |

Limite honesto do check de rosto: ele procura pixels escuros (cabelo/cabeça) sob o rótulo; funciona melhor com fundo claro. Fundo escuro pode gerar falso alarme; cabelo claro pode passar. Sempre confira os quadros.

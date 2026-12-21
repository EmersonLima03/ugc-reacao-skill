---
name: ugc-reacao
description: Pipeline de edição de vídeos de campanha (hoje: Moves Method na SideShift). Use quando o usuário mandar um vídeo bruto para editar, pedir roteiro de gravação, checar conformidade com o briefing, preparar o pacote de envio (MP4, legenda, textos EN/PT) ou editar UGC de reação para outras campanhas.
---

# ugc-reacao — pipeline de edição por campanha

Objetivo: receber a gravação real do criador, editar e entregar um **pacote pronto para o upload** na SideShift, sem enganar ninguém.

## Fluxo de uso (Moves Method)

1. **Receber o vídeo bruto.** Pedir: caminho do arquivo, **qual brief**, **até que nível/número chegou**, nome da **música** (se houver).
2. **Identificar o brief** e ler `referencias/movesmethod/ficha-brief.md` (criada a partir do modelo; fatos confirmados e pontos em aberto). Briefs 3, 4 e 5 só com a confirmação exigida (ver ficha).
3. **Editar:** aparar começo e fim, cortar esperas, aplicar texto na tela em inglês (seguindo `padroes.md`). Esperas no meio: skill `cut-silences`.
4. **Revisar:** conferir quadros em tamanho real, textos EN e tradução PT, legenda e checklist (`checklist-conformidade.md`). Passar no script não prova qualidade.
5. **Exportar** com `scripts/preparar_entrega.py` (9:16, 1080x1920, 30 fps, -14 LUFS, até 60 MB).
6. **Preparar o pacote** de envio: pasta `AAAA-MM-DD_brief<N>_v<VV>` com MP4, `pacote.md`, `checagem.json`, `textos.json`.

**Não postar nada e não enviar nada para a SideShift.** Quem faz o upload e a postagem é o criador.

## Regras fixas

1. **A gravação é do criador.** Rosto, voz e corpo reais. Sem IA gerando o criador. Política de IA da campanha ainda não confirmada: **sem IA**.
2. **Só resultado real.** Não inventar resultado, não prometer cura, não garantir resultado, não chamar o challenge de grátis.
3. **Manter a tentativa e a falha honesta** quando o brief pedir. Não cortar a falha para parecer melhor.
4. **Não copiar** fala, legenda, música, hashtags nem história das referências. Referências servem só de estilo.
5. **Música:** só liberada para uso comercial (ex.: Pixabay Music), com o nome na nota de envio. **Nunca música popular ou de terceiros** sem direito confirmado.
6. **Parar se doer.** Nenhum movimento forçado.
7. **Declarar o que foi e o que não foi verificado.** Se não conseguiu ouvir o áudio ou abrir o app, dizer.

## Regras de edição

- Cortar silêncio e espera do começo e do fim (o script faz). Esperas no meio: `cut-silences`.
- Gancho visível já no frame 0 (primeiros 2 s).
- Texto no topo (y 180–600), 60 px ou mais, nada sobre corpo ou rosto, nada nas faixas de interface (0–150 e 1520–1920).
- Nome do nível ou movimento na tela durante o movimento inteiro.
- Final com a CTA do brief (ver `padroes.md`, seção 7).
- Textos em inglês; tradução em português só no `pacote.md`.

## Arquivos

| Arquivo | Para quê |
|---|---|
| `referencias/movesmethod/ficha-brief.template.md` | Modelo da ficha: copie para `ficha-brief.md` e preencha com os fatos confirmados |
| `referencias/movesmethod/padroes.md` | Padrão visual de edição |
| `referencias/movesmethod/checklist-conformidade.md` | Checklist por brief (Briefs 2 e 1 em detalhe) |
| `referencias/movesmethod/pacote-entrega.md` | Modelo do pacote, nomeação, comandos |
| `referencias/movesmethod/roteiro-gravacao.md` | Roteiro de gravação (Brief 2, depois Brief 1) |
| `scripts/preparar_entrega.py` | Confere, apara, exporta e monta o pacote |
| `scripts/texto_tela.py` | Texto na tela com tempos (usado pelo script acima) |

## Comando principal

```powershell
python "$env:USERPROFILE\.claude\skills\ugc-reacao\scripts\preparar_entrega.py" --raw "C:\caminho\bruto.mp4" --brief 2 --nivel 3 --textos "C:\caminho\textos.json"
```

Saída: `%USERPROFILE%\Downloads\movesmethod-entregas\AAAA-MM-DD_brief2_v01\`. Opções e exemplos em `pacote-entrega.md`.

**Testado em 2026-12-20:** brief 2 com clipe vertical; corte de silêncio no começo; texto na tela; erros esperados (Brief 3 sem `--confirmo-verdade`; duração fora do brief). **Não testado:** Briefs 1, 4 e 5 com bruto real; vídeo com trilha; vídeo horizontal.

## Portão de qualidade antes de dizer "pronto"

Antes de entregar: abrir quadros em ≥ 720 px (início, meio de cada cartão, final), conferir texto EN, sobreposição e área segura, medir o áudio e **listar o que não foi verificado**.


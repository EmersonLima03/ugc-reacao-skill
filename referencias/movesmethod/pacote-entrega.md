# Pacote de entrega por vídeo — Moves Method

Cada vídeo vira **uma pasta** com tudo para você revisar e enviar. O script `preparar_entrega.py` cria a pasta e o `pacote.md`.

## 1. Nomeação padrão

```
AAAA-MM-DD_brief<N>_v<VV>
```

Exemplos:
- `2026-12-21_brief2_v01`: primeiro vídeo do Brief 2 do dia 21/12.
- `2026-12-21_brief1_v01`: primeiro vídeo do Brief 1 do mesmo dia.
- `2026-12-21_brief2_v02`: segunda versão do Brief 2 no mesmo dia (outra gravação ou ajuste).

Regras:
- **Data** = o dia do envio (e da postagem).
- **Brief** = número do brief (1 a 5).
- **Versão** = 01, 02, ... **dentro do mesmo dia e brief**.
- Para 2 vídeos por dia, use **dois briefs diferentes** ou o mesmo brief com `v01` e `v02` (vídeos novos, nunca o mesmo vídeo reaproveitado).
- Pasta e MP4 têm o mesmo nome base.

## 2. Conteúdo da pasta

```
2026-12-21_brief2_v01/
├── 2026-12-21_brief2_v01.mp4   arquivo final (é este que vai no Upload)
├── pacote.md                   legenda, textos EN/PT, nota de envio, checklist
├── checagem.json               medições técnicas (para consulta)
└── textos.json                 cartões de texto (se foram aplicados)
```

## 3. O que tem no pacote.md

1. **Envio na SideShift:** caminho do upload.
2. **Legenda pronta** (copiada do briefing, com o número preenchido), em um bloco para copiar.
3. **Texto da tela em inglês** com a **tradução em português** ao lado, para você conferir.
4. **Fim obrigatório** (fala/texto final do brief).
5. **Nota de envio:** nome da música (preencher).
6. **Checklist antes do upload** (técnico já marcado pelo script; o resto você confere).
7. **Avisos do export.**

## 4. Comandos prontos

Variável útil (PowerShell):

```powershell
$S = "$env:USERPROFILE\.claude\skills\ugc-reacao\scripts"
```

**Preparar o vídeo e criar a pasta de entrega** (aparar começo e fim, exportar, conferir, gerar pacote):

```powershell
python "$S\preparar_entrega.py" --raw "C:\caminho\bruto.mp4" --brief 2 --nivel 3
```

**Com texto na tela** (cartões em um JSON; tempos contados no vídeo já aparado):

```powershell
python "$S\preparar_entrega.py" --raw "C:\caminho\bruto.mp4" --brief 2 --nivel 3 --textos "C:\caminho\textos.json"
```

Formato do `textos.json`:

```json
[
  {"inicio": 0.0, "fim": 3.0, "texto": "If you can't do this now, how will you do it at 70?"},
  {"inicio": 3.0, "fim": 8.0, "texto": "1. Both knees"},
  {"inicio": 8.0, "fim": 13.0, "texto": "2. One knee"},
  {"inicio": 13.0, "fim": 18.0, "texto": "3. No hands, no knees"},
  {"inicio": 18.0, "fim": 22.0, "texto": "I'm learning how with the free Movesmethod training. Link in my bio."}
]
```

**Brief 1** (nível alcançado no lugar de `--nivel`):

```powershell
python "$S\preparar_entrega.py" --raw "C:\caminho\bruto.mp4" --brief 1 --nivel 4 --textos "C:\caminho\textos.json"
```

**Só o texto na tela** (se quiser reaplicar sem refazer o export):

```powershell
python "$S\texto_tela.py" --video "entrada.mp4" --textos "textos.json" --saida "saida.mp4"
```

Opções úteis: `--versao 02`, `--data AAAA-MM-DD`, `--saida <pasta>`, `--sem-aparar`, `--forcar`.

Saída padrão das entregas: `%USERPROFILE%\Downloads\movesmethod-entregas\`.

**Estado dos testes (2026-12-20):** testado em um clipe vertical de 15,6 s e em um bruto com 3 s de silêncio no começo (corte e export corretos). Testado também os erros (Brief 3 sem `--confirmo-verdade`; duração fora do brief). **Não testado:** Briefs 1, 4 e 5 com bruto real; vídeo com trilha; vídeo horizontal.

## 5. Antes do upload (resumo)

- [ ] Abrir o MP4 no celular e assistir inteiro
- [ ] Ler os textos EN e a tradução PT
- [ ] Conferir o nome da música e anotar na nota de envio
- [ ] Conferir a legenda (começa com #ad)
- [ ] Enviar: SideShift > Minhas campanhas > Moves Method > Submissions > Upload > Video
- [ ] Postar nas 4 plataformas **só depois da aprovação, no mesmo dia**
- [ ] Mesmo nome de usuário em todas

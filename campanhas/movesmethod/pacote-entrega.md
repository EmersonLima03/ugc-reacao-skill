# Pacote de entrega — Moves Method (perfil `movesmethod`)

Cada vídeo vira **uma pasta** com tudo para revisar e enviar. Quem cria a pasta é `scripts/ugc.py entregar`.

## 1. Nomeação

```
AAAA-MM-DD_movesmethod_brief<N>_v<VV>
```
Ex.: `2026-12-21_movesmethod_brief2_v01`. Data e versão são validadas (versão = 2 dígitos); nada de `..` ou `/` passa. Uma pasta existente **nunca é sobrescrita**: use `--versao 02`, ou `--forcar` (a antiga é renomeada `__anterior_<data-hora>`, não apagada). Se houver falha técnica crítica e você usar `--permitir-nao-pronto`, a pasta termina em `__NAO-PRONTO`.

## 2. Conteúdo

```
<pasta>/
├── <pasta>.mp4      arquivo final
├── pacote.md        status, legenda, textos EN/PT, áudio/música, cortes, conferido / a conferir / não verificado
├── legenda.txt      legenda para copiar
├── textos.json      cartões com tempos e tamanhos finais
├── projeto.json     cortes, parâmetros e confirmações (para refazer)
├── checagem.json    medições e itens não verificados
└── conferencia/     quadros PNG: início, cada cartão, meio, final (e cortes automáticos)
```

## 3. Comandos (PowerShell)

```powershell
$S = "$env:USERPROFILE\.claude\skills\ugc-reacao\scripts"
python "$S\ugc.py" textos-modelo --perfil movesmethod --brief 2 --param nivel=3 --duracao 20 --saida textos.json
python "$S\ugc.py" entregar --perfil movesmethod --brief 2 --param nivel=3 --raw "C:\caminho\bruto.mp4" --inicio 3.5 --fim 24 --textos textos.json
```

- Tempos de `textos.json` contam no vídeo **já cortado**.
- Música (opcional): `--musica-arquivo x.mp3 --musica "Nome" --musica-fonte "site e licença"`.
- Brief 1: `--param nivel=4 --param idade=40`. Briefs 3–5: `--confirmo verdade` / `--confirmo alegacao`.
- A interface antiga (`preparar_entrega.py --brief 2 --nivel 3`) continua funcionando.
- Saída padrão: `%USERPROFILE%\Downloads\movesmethod-entregas\`.

## 4. Antes do upload

- [ ] Abrir o MP4 no celular e assistir inteiro
- [ ] Ver os quadros de `conferencia/` e ler textos EN e tradução PT
- [ ] Conferir a legenda (começa com #ad)
- [ ] Enviar: SideShift > Minhas campanhas > Moves Method > Submissions > Upload > Video
- [ ] Postar nas 4 plataformas **só depois da aprovação, no mesmo dia**

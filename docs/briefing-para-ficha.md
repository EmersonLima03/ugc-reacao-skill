# Do briefing à ficha

1. Cole o briefing (texto, PDF, link de doc, resumo) na conversa.
2. A skill preenche `campanhas/<id>/ficha.md` (modelo: `campanhas/_modelo/ficha.template.md`) em 3 colunas de certeza:
   - **Fato confirmado**: está escrito no briefing ou numa mensagem da marca, com fonte e data.
   - **Inferência**: parece verdade, ninguém confirmou (nunca vira regra).
   - **Ponto em aberto**: falta saber. Marque se muda o vídeo.
3. Conflito entre briefing antigo e mensagem nova: vale a mais recente; registre na seção 4 da ficha e avise.
4. **Antes de editar**, mostre ao usuário o resumo curto (seção 5 da ficha). Se um ponto em aberto muda o vídeo (duração, CTA, alegação, música), pergunte antes de editar.
5. Só então crie/atualize o `perfil.json` (`ugc.py perfil-novo <id>`), copiando apenas fatos confirmados. Campo desconhecido fica com "PREENCHA", nunca com palpite.

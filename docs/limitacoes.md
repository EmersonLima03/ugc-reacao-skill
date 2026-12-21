# Limitações reais

## A skill faz sozinha (e mede)
Validação de entrada e parâmetros; cortes manuais; junção de takes; rotação de celular; enquadramento 9:16/4:5/1:1/16:9; texto na tela com tempos, 2 linhas e área segura (cálculo geométrico); legendas .srt gravadas; mix de música com abaixamento sob a voz; redução de ruído opcional; loudness em duas passadas + true peak; remoção de metadados; limite de tamanho; quadros de conferência; pacote com legenda, textos e listas.

## Precisa da SUA escolha
Onde cortar; quais takes; parâmetros reais (nível, idade); texto próprio de cartões substituíveis; música e licença; confirmações (`--confirmo`) de veracidade e de alegações; modo de enquadramento para vídeo na proporção errada; se `--aparar-auto` serve naquele vídeo.

## Exige conferência HUMANA (a skill não faz)
Ortografia e naturalidade do inglês de textos livres; texto cobrindo rosto/corpo (só se sabe olhando); ação completa e falha mantida; se a fala continua com o mesmo sentido após cortes; como o áudio soa; direito real de uso da música; veracidade; briefing atual da marca; regras da plataforma de hoje.

## Não implementado
- Transcrição automática e geração de legendas: use uma ferramenta própria (ex.: Whisper), revise e passe o `.srt`; declare com `--ia`.
- Detecção de rosto/corpo para evitar sobreposição do texto.
- Remoção automática de esperas no MEIO (só sugestões; veja `cut-silences` para vídeo com fala).
- Pesquisa de tendências/referências (o agente faz quando você pedir, fora dos scripts).
- Upload e postagem (de propósito).

## Medição
O corte automático usa `freezedetect` + `silencedetect`; câmera com ruído raramente "congela", então tende a não cortar nada (o lado seguro). Largura de texto é estimada (Arial Bold ≈ 0,56 × tamanho): confira os quadros. Testado no Windows com ffmpeg 9.1; macOS/Linux não testados.

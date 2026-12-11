# Apresentação individual — Mihael Reinaldo

## Corredores laterais e fundos

O foco da minha parte é observar os corredores laterais e os acessos aos fundos, mesmo com as árvores frutíferas. A proposta posiciona câmeras PoE para cobrir passagens e entradas, excluindo copas e áreas vizinhas por zonas de detecção e máscaras de privacidade. Sensores nos acessos complementam a imagem. As posições C2–C4 e P2–P4 aparecem na planta esquemática; o posicionamento precisa ser confirmado no local.

## Operação e evidências locais

Na arquitetura, os eventos passam por MQTT e são gravados no MySQL local. Assim, a rede local pode registrar eventos sem depender de um serviço remoto. Neste protótipo, a API injeta eventos de demonstração e o worker registra a decisão. Não há câmeras, gravação de vídeo ou sensores reais conectados.

## Continuidade das notificações

Quando o estado da Internet é marcado como indisponível, eventos de risco continuam sendo gravados localmente e os avisos permanecem numa fila persistente do MySQL. Quando a conectividade é restaurada, o serviço libera cada aviso no tópico MQTT local `casa/notificacoes/saida`, em ordem de chegada. Um integrador futuro poderia consumir esse tópico e enviar push, e-mail ou outro aviso remoto.

No protótipo, a conectividade é **simulada manualmente pela API**. A publicação do aviso no tópico local comprova o processamento da fila, mas não significa que uma notificação externa foi enviada ou recebida. MQTT QoS 1 admite reentrega; um integrador real deve deduplicar usando `event_id`.

## Segurança e limites

O serviço fica publicado somente em `localhost`. A proposta final prevê segmentação de rede, acesso remoto por VPN e proteção de privacidade. Isso ainda não configura VLANs, WireGuard, câmeras ou máscaras nos equipamentos.

O UPS não é monitorado e sua autonomia não foi medida. Uma falha de energia acima da autonomia do UPS pode interromper os serviços; a fila persistente não substitui uma estratégia de energia e cópia de segurança. A continuidade elétrica deve ser verificada com carga real.

## Demonstração

1. Iniciar o Compose e confirmar a saúde da API.
2. Simular Internet indisponível.
3. Enviar evento de risco com dois sinais diferentes e verificar que evento e aviso ficaram no banco/fila.
4. Restaurar Internet e confirmar que o aviso passou a `released` e foi publicado em `casa/notificacoes/saida`.
5. Mostrar que todo esse fluxo foi testado com mensagens simuladas, não com hardware nem serviço de notificação externo.

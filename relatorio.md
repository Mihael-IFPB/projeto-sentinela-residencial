# Projeto de Redes Convergentes
## Sistema Inteligente de Segurança Residencial

**Integrantes:** Guilherme Manoel e Mihael Reinaldo  
**Disciplina:** Redes Convergentes  
**Data:** 30/11/2026  
**Versão:** 1.0 — proposta e protótipo didático

> **Estado do trabalho:** o fluxo Docker com eventos de teste foi executado em 30/11/2026. Node-RED publicou pelo MQTT, o worker decidiu, os resultados apareceram no Debug e os dois eventos foram registrados no MySQL. Foram observadas as decisões esperadas para portão e animal/folhagem. Custos e medições de campo continuam pendentes; não foram testados dispositivos físicos, vídeo ou notificações.
>
> **Equipe de dois:** os cenários individuais abaixo cobrem os dois integrantes; se o formulário exigir também os campos 3 e 4, marcar como “não se aplica — equipe com dois integrantes” após confirmar com o professor.

## 1. Visão geral e problema da equipe

Uma residência em um terreno de 12 m × 30 m precisa identificar tentativas de acesso sem tratar como invasão todo movimento no jardim. Há três árvores — uma na parte frontal e duas nos fundos —, além de animais, folhas, galhos e frutos que podem produzir alertas falsos. Uma câmera ou sirene isolada não resolve o problema: é preciso correlacionar sensores, vídeo, rede, armazenamento e comunicação, inclusive durante falhas de Internet.

**Objetivo geral:** projetar e demonstrar um sistema local e integrado que registre eventos, diferencie movimentos de baixo risco de indícios de invasão, acione medidas não lesivas de dissuasão e notifique o proprietário por um canal remoto protegido quando a conectividade estiver disponível.

**Premissas:** a casa fica aproximadamente no centro do lote, com 1,5 m de afastamento lateral. Os dispositivos, pontos de energia e rotas de cabo da planta são propostas. A solução não promete impedir uma invasão nem substituir fechaduras, iluminação adequada ou resposta humana.

### Objetivos específicos

1. Detectar eventos em portão, portas e zonas externas, sem disparar sirene por um único movimento compatível com animal ou vegetação.
2. Correlacionar sensores distintos em uma janela curta, guardar evidência local e acionar luz, sirene e aviso de voz de forma segura.
3. Manter automação e gravação locais quando a Internet cair, enfileirando notificações remotas para envio posterior.
4. Proteger o acesso administrativo e remoto por segmentação, autenticação individual, atualizações e VPN.

## 2. Divisão e especificação dos integrantes

### Guilherme Manoel — frente, portão e jardim frontal

- **Problema específico:** distinguir entrada pelo portão de movimento de gatos, folhas e da árvore central da frente.
- **Objetivo individual:** propor cobertura de portão/jardim e regras para reduzir falsos alarmes sem perder o registro de evidência.
- **Cenário:** contato magnético protegido no portão; sensor PIR/Zigbee em posição voltada à aproximação; câmera IP PoE com zona de detecção limitada ao portão e caminho de entrada; luminária e sirene na fachada. A copa da árvore fica fora das zonas de classificação.
- **Diferencial apresentado:** regra de projeto correlaciona abertura do portão e movimento próximo em até 30 s; um único PIR no jardim registra como baixo risco, sem sirene. No protótipo, o evento de teste já chega com os dois sinais no mesmo JSON: a janela de 30 s não é implementada nem medida.

### Mihael Reinaldo — corredores laterais, fundos e continuidade

- **Problema específico:** monitorar os corredores laterais e os fundos apesar das duas árvores frutíferas, mantendo evidência e alertas locais durante interrupção da Internet.
- **Objetivo individual:** projetar cobertura lateral/fundos, armazenamento local, rede segmentada e retorno seguro das notificações após a falha.
- **Cenário:** câmeras PoE voltadas às passagens e acessos, com máscaras de privacidade sobre áreas vizinhas e exclusão das copas; sensores nos acessos da casa; servidor local/mini-PC com Home Assistant, broker MQTT e banco de eventos; roteador com VPN.
- **Diferencial apresentado:** a arquitetura proposta mantém automação e gravação na LAN e prevê fila de notificações após a reconexão. Essa continuidade e a autonomia do UPS ainda precisam ser testadas; o protótipo não implementa uma fila de notificações nem monitora um UPS.

## 3. Cenário, planta e posicionamento

O terreno tem 360 m². A proposta visual identifica portão, casa, árvores, câmeras, sensores, sirene/luz, ponto de rede e alimentação. M1 representa o contato do portão e M2 um contato proposto para a porta de entrada, correspondendo aos dois contatos da lista de custos. Ela não é planta executiva: confirmem a posição das portas, obstáculos, muros e árvores antes de instalar.

![Planta esquemática do terreno](planta.svg)

**Energia e meio físico:** câmeras e pontos fixos usam Ethernet/PoE pelo switch; switch, roteador e servidor ficam no rack/armário interno ligado ao UPS. Sensores Zigbee usam bateria e rádio local até o coordenador; especifique e teste autonomia conforme modelo. Sirene e luminária recebem alimentação fixa e circuito protegido, instalados por profissional qualificado. O cabo externo deve ser apropriado para intempéries e protegido em eletroduto. O desenho não é instrução de ligação elétrica.

## 4. Equipamentos e custo preliminar

Faixas abaixo são **estimativas de planejamento**, não preço confirmado nem recomendação de compra. Os links de mercado são buscas para comparar modelos equivalentes; conferir compatibilidade, disponibilidade, especificação, garantia e valor no dia da consulta. Para o GPSC, preencher a data e os valores efetivamente encontrados. **Data da consulta/cotação da equipe:** [preencher]. **Preços cotados e fornecedor:** [preencher].

| Item e quantidade de referência | Especificação mínima proposta | Estimativa (R$) | Referência |
|---|---|---:|---|
| Câmera IP PoE externa, 4 un. | 1080p ou superior, H.265, RTSP/ONVIF, IR, IP66; gravação local | 1.200–2.000 | [Busca de câmeras IP PoE](https://lista.mercadolivre.com.br/camera-ip-poe-1080p-ip66) |
| Sensor de movimento Zigbee, 4 un. | PIR com imunidade a pet quando disponível; uso interno/abrigado | 400–720 | [Busca de sensores Zigbee](https://lista.mercadolivre.com.br/sensor-presenca-zigbee-pir) |
| Contato magnético, 2 un. | Para portão/porta; modelo próprio para a exposição do local | 120–240 | [Busca de contato magnético](https://lista.mercadolivre.com.br/contato-magnetico-portao-alarme) |
| Coordenador Zigbee, 1 un. | Compatível com Home Assistant/Zigbee2MQTT | 150–300 | [Busca de coordenador Zigbee](https://lista.mercadolivre.com.br/coordenador-zigbee-usb) |
| Switch PoE gerenciável, 1 un. | 8 portas, VLAN 802.1Q, orçamento PoE compatível com câmeras | 700–1.200 | [TP-Link Omada — catálogo](https://www.tp-link.com/br/business-networking/omada-switch/) |
| Roteador/firewall, 1 un. | VLAN, regras de firewall e WireGuard; exemplo de família: MikroTik hEX S | 400–700 | [MikroTik hEX S](https://mikrotik.com/product/hex_s) |
| Mini-PC/servidor local, 1 un. | CPU x86 4 núcleos, RAM 8 GB ou mais, SSD 256 GB ou mais | 900–1.500 | [Busca de mini-PC](https://lista.mercadolivre.com.br/mini-pc-n100-8gb) |
| Disco para gravações, 1 un. | 2 TB; dimensionar pela taxa real e retenção | 500–800 | [Busca de HDD 2 TB para vigilância](https://lista.mercadolivre.com.br/hd-2tb-surveillance) |
| UPS, 1 un. | 600–1.200 VA, compatível com a carga calculada e teste de autonomia | 350–650 | [Busca de UPS 700 VA](https://lista.mercadolivre.com.br/nobreak-700va) |
| Sirene e iluminação externa | Acionamento seguro por módulo apropriado; instalação fixa | 300–600 | [Busca de sirene e refletor LED](https://lista.mercadolivre.com.br/sirene-alarme-refletor-led) |
| Alto-falante/terminal de voz | Equipamento compatível com a solução TTS/SIP escolhida | 300–700 | [Busca de alto-falante IP SIP](https://lista.mercadolivre.com.br/alto-falante-ip-sip) |
| Cabos, conectores, caixas e eletrodutos | Quantidade a medir na residência | 300–600 | [Busca de cabo Cat6 externo](https://lista.mercadolivre.com.br/cabo-cat6-externo) |
| **Total estimado** | Sem mão de obra, Internet, instalação elétrica ou custos recorrentes | **5.620–10.010** | Cotar localmente |

O total é a soma das faixas por item. Itens gratuitos/open source (Mosquitto, Home Assistant, Node-RED, Asterisk, WireGuard e MySQL Community) não têm custo de licença nesta proposta; hardware, energia e manutenção continuam tendo custo. A página `demo.html` e o fluxo de teste Docker podem ser executados sem comprar os dispositivos.

## 5. Arquitetura e configuração de rede

### Topologia lógica

```text
Sensores Zigbee ── coordenador ──┐
Câmeras IP/PoE ── switch gerenciável ── roteador/firewall ── Internet
                                  │             │
                                  │             └── WireGuard (acesso remoto autorizado)
                                  └── servidor local em VLAN de serviços
                                       ├── Home Assistant / Node-RED
                                       ├── Mosquitto (MQTT)
                                       ├── MySQL (eventos)
                                       ├── NVR/arquivos de vídeo
                                       └── Asterisk/SIP (evolução de voz)
```

### Endereçamento e segmentação propostos

| VLAN | Sub-rede exemplo | Nós/serviços | Regras principais |
|---|---|---|---|
| 10 — IoT | `192.168.10.0/24` | sensores via gateway, automações e relés | sem acesso direto à Internet; só serviços necessários |
| 20 — Câmeras | `192.168.20.0/24` | câmeras IP PoE | sem acesso à Internet; RTSP/ONVIF apenas para NVR/servidor |
| 30 — Servidores | `192.168.30.0/24` | Home Assistant, MQTT, MySQL, NVR e Node-RED | portas internas mínimas; administração somente da VLAN 40 |
| 40 — Administração | `192.168.40.0/24` | computador do responsável e clientes WireGuard autorizados | acesso autenticado e registrado |

O roteador é o gateway de cada VLAN. Usar DHCP com reserva por MAC para câmeras, servidor e coordenador; endereços fixos devem ficar fora do pool DHCP. O switch liga câmeras e servidor por Ethernet; o coordenador Zigbee se comunica por rádio local e USB/rede com o servidor. O plano definitivo depende do equipamento real.

**Protocolos e serviços:** Ethernet (IEEE 802.3), IPv4, DHCP, DNS interno, VLAN 802.1Q, MQTT 3.1.1 com QoS 1 na rede local, Zigbee para sensores, RTSP/ONVIF entre câmeras e NVR, HTTPS para administração, WireGuard para acesso remoto. O MQTT-SN é avaliado como opção para nós muito restritos, mas não faz parte do protótipo inicial: precisa de gateway MQTT-SN↔MQTT, que deve ser especificado e testado à parte. SIP/Asterisk/URA são uma expansão para chamada de voz; chamadas à rede pública exigem provedor SIP e não estão habilitadas na demonstração.

### Serviços e fluxo de dados

1. O sensor ou a câmera gera evento. Um evento normalizado contém `event_id`, timestamp, ID do dispositivo, zona, tipo/sinais e referência de mídia.
2. Na arquitetura proposta, o Home Assistant/Node-RED normaliza e correlaciona os sinais e publica o evento em `casa/eventos` (QoS 1). No fluxo de demonstração atual, botões Inject do Node-RED enviam diretamente JSONs de exemplo já montados; não há sensores reais, integração de sensores no Home Assistant nem cálculo de janela temporal.
3. O worker assina `casa/eventos`, usa a classificação e a quantidade de IDs de sinais distintos para decidir, registra o evento no MySQL e publica uma intenção em `casa/acoes`. Dois sinais distintos geram a decisão de alto risco, exceto quando a classe é animal/folhagem. O worker não verifica se os sinais ocorreram em até 30 s nem valida a origem independente deles.
4. Para risco confirmado, a arquitetura final prevê luz/sirene, TTS local, referência do vídeo e notificação ao proprietário. No protótipo, o worker publica apenas a intenção em MQTT; não aciona hardware, não sintetiza voz, não envia notificação externa e não grava vídeo. O texto TTS enviado é neutro e não afirma que alguém foi notificado.
5. A gravação é mantida pelo NVR em disco local; o banco guarda metadados e caminho/ID da mídia, não o vídeo binário.

Tópicos previstos: `casa/eventos`, `casa/acoes`, `casa/dispositivos/+/estado`. Usar JSON com campos definidos, QoS 1 para eventos importantes e IDs únicos para evitar duplicidade. No protótipo local, MQTT está sem TLS/autenticação somente dentro da rede Docker isolada; produção requer contas por serviço, ACL por tópico, TLS, senhas fortes e bloqueio das portas para Internet.

### Home Assistant, Containers, TTS, SIP e VPN

- **Home Assistant:** previsto para integração dos sensores e automações locais, mas não participa do fluxo de teste Node-RED → MQTT → worker → MySQL. A configuração presente contém apenas `default_config`; adicionar a integração MQTT à interface não conecta, por si só, sensores nem o worker.
- **Containers:** isolam broker, automação, worker e banco. Restringir portas, volumes e privilégios; fixar imagens por versão após validar atualizações e fazer backup de configuração/dados.
- **TTS:** a arquitetura final prevê voz local com aviso neutro, sem acusar pessoa ou revelar informações sensíveis. A página demo usa o sintetizador do navegador; o worker Docker publica somente o texto como intenção e não produz áudio.
- **SIP/Asterisk/URA:** fase avançada: Asterisk inicia chamada SIP a um terminal da casa, reproduz mensagem/URA e registra resultado. Não é necessário para o MVP e não foi configurado no protótipo abaixo.
- **VPN:** WireGuard termina no roteador/firewall ou equipamento dedicado. Acesso remoto só após autenticação individual e por rota restrita; não abrir painel, SSH, banco, RTSP ou MQTT para a Internet.

## 6. Regras de detecção, prevenção e dissuasão

**Níveis de decisão (proposta a calibrar no local):**

- **Informativo:** um PIR isolado na área do jardim, evento identificado como animal/folhagem, ou atividade dentro da zona excluída da copa. Registrar conforme política de retenção; não tocar sirene.
- **Suspeito:** contato de portão/porta ou sensor isolado na zona de acesso. Registrar snapshot/clipe e notificar localmente; confirmar com segundo sensor.
- **Alto risco:** dois sinais independentes na mesma zona em até 30 s (ex.: contato do portão aberto + PIR do acesso), ou contato de acesso seguido de movimento no corredor. Ligar luz e sirene por tempo limitado, emitir TTS, gravar clipe e enviar aviso remoto se a Internet estiver disponível.

**Redução de falsos positivos:** limitar máscaras de câmera às áreas do imóvel; excluir copas e rua; instalar PIR fora do alcance de vento e incidência direta do sol; usar imunidade a animais quando disponível; ajustar sensibilidade e horários somente após observar os eventos. Não usar reconhecimento facial. A classificação por IA, se adicionada, é auxiliar e não substitui a regra de correlação.

**Dissuasão segura:** iluminação e sirene respeitam horários, legislação e limite de duração; voz usa frases neutras, como “Área monitorada. Verifique a ocorrência.” Não acionar mecanismos que possam ferir, prender ou perseguir alguém. O sistema não substitui o contato com serviços de emergência.

**Limite do protótipo:** a decisão implementada usa os IDs distintos listados em um evento já recebido; não correlaciona timestamps, zonas diferentes nem fontes autenticadas. O teste de portão injeta um exemplo que já contém `contato_portao` e `pir_acesso`. A ação resultante é uma mensagem MQTT de demonstração, não uma sirene, chamada, TTS ou notificação real.

## 7. Dados, extração, variáveis e armazenamento

### Origem e procedimento de extração

- **Origem prevista:** eventos de contato magnético e PIR/Zigbee, eventos analíticos básicos de câmera/NVR, estado de conectividade, estado do UPS e ações do sistema.
- **Procedimento:** sensor publica estado no gateway; integração converte para JSON; automação publica MQTT; worker valida campos e grava metadados no MySQL. O NVR grava mídia em arquivo local e disponibiliza caminho/ID, horário e câmera. Notificações emitidas e falhas são associadas ao mesmo `event_id`.
- **Protótipo de sala:** os eventos são gerados por botões de injeção do Node-RED, sem sensores reais. A página `demo.html` é uma simulação ainda mais simples e independente da pilha MQTT/MySQL.

### Variáveis configuradas e observadas

| Categoria | Variáveis |
|---|---|
| Configuradas/propostas | regra-alvo de correlação (30 s; proposta, não implementada no fluxo de teste); zonas; decisão do worker com 2 IDs distintos; QoS 1; máscaras de vegetação; duração máxima da sirene; retenção de vídeo; VLANs; endereços/reservas; política de UPS |
| A observar no teste | horário do sensor; zona; dispositivo; sinais correlacionados; classe/decisão; latência sensor→ação; tempo para notificação; pacote/evento perdido; estado Internet/UPS; tamanho diário de mídia |
| A preencher após teste | número de eventos por cenário; falsos positivos; latência medida; autonomia real do UPS; resultado com e sem Internet; espaço consumido pelo NVR |

### Exemplo do registro de ocorrência

Exemplo **fictício, para ilustrar o formato**:

```json
{
  "event_id": "gerado-pelo-prototipo",
  "occurred_at": "preenchido-na-execucao",
  "device_id": "contato_portao",
  "zone": "portao",
  "signals": ["contato_portao", "pir_acesso"],
  "classification": "suspeito_correlacionado",
  "decision": "dissuadir_e_notificar",
  "actions": ["luz", "sirene_temporizada", "tts", "notificacao"],
  "media_ref": "id-ou-caminho-local-do-nvr",
  "notification_status": "nao_integrada_no_prototipo"
}
```

Campos mínimos no banco: ID único, data/hora UTC, dispositivo, zona, classificação, sinais, decisão, ações, referência e hash opcional da mídia, resultado da notificação. A mídia fica em diretório NVR com acesso restrito; aplicar política de retenção e exclusão. Não armazenar imagens em nuvem sem consentimento e base legal apropriada.

### Estimativa de armazenamento

Para estimar, adota-se **apenas como hipótese** 4 câmeras H.265, cada uma com média de 2 Mbit/s e gravação por eventos equivalente a 10% do dia:

- por câmera: `2 Mbit/s × 86.400 s ÷ 8 ÷ 1.000 = 21.600 MB/dia` em gravação contínua;
- a 10% de atividade: aproximadamente `2.160 MB/dia` por câmera;
- quatro câmeras: aproximadamente `8.640 MB/dia` (8,64 GB/dia decimal), ou `259,2 GB` em 30 dias, antes de margem e overhead.

Se as câmeras gravarem continuamente, seriam cerca de **86,4 GB/dia** para as quatro. A taxa real depende de codec, resolução, FPS, cena e movimento; medir por 24 h no NVR e recalcular. Disco de 2 TB é uma estimativa inicial, não garantia de retenção.

## 8. Segurança e continuidade

- Senhas individuais e únicas; MFA quando suportado; bloquear contas padrão; atualizar firmware e imagens após validar compatibilidade.
- Segmentar IoT, câmeras, servidores e administração em VLANs; firewall com negação por padrão e liberações pontuais.
- Sem port-forward de serviços do sistema. Acesso remoto por WireGuard, chaves individuais e revogação de dispositivos perdidos.
- MQTT de produção com autenticação, TLS e ACL; MySQL sem porta publicada para usuários externos; painel administrativo acessível apenas na VLAN de gestão/VPN.
- Cópia de segurança criptografada dos eventos e configurações; teste de restauração. Logs com relógio sincronizado; controle de acesso e retenção compatíveis com privacidade.
- **Meta para a arquitetura final — Internet indisponível:** detecção, automações, sirene, gravação local e banco continuam na LAN; notificação remota deverá ser enfileirada. Isso não está implementado nem testado no protótipo.
- **Meta para a arquitetura final — energia indisponível:** UPS dimensionado deverá manter servidor, roteador, switch PoE e NVR durante a autonomia verificada; sensores a bateria seguem ativos enquanto suas baterias durarem. Medir autonomia com a carga real e alertar bateria baixa.
- Após queda do broker, MySQL ou servidor, registrar indisponibilidade, recuperar os serviços e testar reconexão; evitar que um alarme seja silenciosamente descartado.

## 9. Plano de teste e medição

As metas são valores de projeto; os resultados realmente observados aparecem na última coluna. Testes não executados estão identificados como pendentes.

| Teste | Procedimento | Métrica/meta inicial | Resultado real |
|---|---|---|---|
| Falso positivo (animal/folhagem) | injetar evento de teste de um PIR no jardim | evento salvo; sem sirene/luz de invasão | **PASS no protótipo simulado** — Debug mostrou `registrar_e_monitorar`, ação `registrar`, sem ações de alarme; linha correspondente no MySQL. Não foi um teste com animal ou sensor físico. |
| Portão + PIR (protótipo) | injetar evento de teste com dois IDs de sinais | decisão e publicação de intenção em até 5 s; linha no banco | **PASS** — Debug mostrou `dissuadir_e_notificar` com ações de intenção; evento registrado no MySQL. O JSON de teste já continha os dois sinais. Latência não medida. |
| Latência (protótipo) | comparar timestamp de injeção, saída em `casa/acoes` e `created_at` | mediana e p95; meta p95 ≤ 5 s na LAN | **Não medida** |
| Banco | consultar a linha pelo `event_id` | 100% dos eventos de teste aparecem uma única vez | **PASS neste ensaio** — as duas linhas consultadas correspondem aos dois cenários injetados, cada uma com seu `event_id`. |
| Internet desligada (arquitetura final) | desconectar WAN sem desligar LAN em instalação com sensores/NVR | verificar serviços locais e fila real; não coberto pelo protótipo Docker nem pelos botões da demo | **Não executado** |
| Energia | simular queda controlada com UPS e carga reais | medir minutos até desligamento; não estimar sem teste | **Não executado** |
| Vídeo | medir pasta/armazenamento do NVR após 24 h | comparar MB reais/dia com estimativa; NVR não está no Compose | **Não executado** |
| Recuperação | interromper e restaurar broker/rede no protótipo | observar reconexão e duplicidade; não há fila de notificação implementada | **Pendente** |

**Execução integrada observada em 30/11/2026:** Docker Engine 29.1.3; Compose 2.40.3; Node-RED 4.1.4; Mosquitto 2.1.2; MySQL 8.4.13. Foram acionados `SIMULAR tentativa no portao` e `SIMULAR animal / folhagem` pela interface Node-RED. O Debug exibiu `dissuadir_e_notificar` para portão e `registrar_e_monitorar` com `["registrar"]` para animal/folhagem. A consulta MySQL retornou uma linha por cenário com as mesmas decisões e ações. O caminho verificado foi Node-RED Inject → Mosquitto → worker → MySQL e `casa/acoes` → Debug do Node-RED. O Compose avisou que buildx não está instalado, mas o worker foi construído e os serviços iniciaram. Home Assistant, NVR, sensores, TTS Docker, sirene, luz e notificação externa não participaram. Nenhuma latência foi medida.

**Pendências de medição/campo:** latência; teste de falha de Internet e fila de avisos; UPS; armazenamento de vídeo; recuperação/reentrega do broker; custos cotados pela equipe. Os testes integrados usaram somente eventos simulados e não substituem testes físicos.

## 10. Roteiro da demonstração

1. Mostrar a planta, os pontos de câmera/sensor, as árvores e as zonas excluídas.
2. Na página `demo.html`, acionar **Animal/folhagem** e **Tentativa no portão**; identificar como interface simulada, sem MQTT ou MySQL.
3. O fluxo Docker foi validado em 30/11/2026 com os dois Injects: mostrar os resultados registrados no Debug e no MySQL. Se repetir a execução, confirmar que animal/folhagem resulta em `registrar_e_monitorar` sem ação de alarme e que portão resulta em `dissuadir_e_notificar`.
4. Explicar que o evento de portão é um JSON de teste com sinais pré-correlacionados; não demonstrar isso como detecção de sensores ou validação de janela de 30 s. No Docker, o TTS, luz, sirene e notificação são apenas intenções/mensagens; áudio disponível apenas na demo do navegador.
5. Apresentar falha de Internet e energia como requisitos/propostas, não como resultados: os botões da página apenas simulam estados e filas.
6. Encerrar com limitações: falsos positivos, custos, armazenamento e autonomia exigem cotação ou medição reais.

## 11. Conclusão e evolução

A proposta integra sensores, vídeo, rede segmentada, automação, mensageria MQTT e histórico em banco local. O fluxo Docker foi validado com eventos simulados, decisão do worker, Debug no Node-RED e registros MySQL. Próximos passos: integrar sensores e automações reais, implementar TTS/notificações com segurança, medir latência/armazenamento e testar falhas/UPS. SIP/Asterisk/URA e gateway MQTT-SN são expansões. O sucesso será avaliado por evidências e medições reais, não somente pela lista de tecnologias planejadas.

## Referências técnicas

- [Home Assistant — controle local e documentação](https://www.home-assistant.io/)
- [Eclipse Mosquitto — broker MQTT](https://mosquitto.org/)
- [MikroTik hEX S — especificação do fabricante](https://mikrotik.com/product/hex_s)
- [WireGuard — VPN](https://www.wireguard.com/)
- [Asterisk — telefonia IP/SIP](https://www.asterisk.org/)
- [Node-RED — automação por fluxos](https://nodered.org/)
- [MySQL — documentação](https://dev.mysql.com/doc/)

# Projeto de Redes Convergentes — Segurança Residencial Inteligente

Pacote de trabalho da equipe **Guilherme Manoel** e **Mihael Reinaldo**.

> Esta cópia do README preserva a documentação do projeto em equipe. Para executar o protótipo independente desta pasta, siga [roteiro.md](roteiro.md); as instruções originais do Compose abaixo se referem à raiz do projeto da equipe.

## Arquivos

- `relatorio.md`: texto-base para revisar, entregar e transcrever nos campos do GPSC.
- `apresentacao.md`: roteiro da apresentação individual do Mihael.
- `../apresentacao.html` e `../demo.html`: materiais originais da equipe; a demo usa histórico do navegador e TTS, quando suportado.
- `planta.svg`: cópia da planta esquemática compartilhada, com dispositivos, zonas, energia e rede.
- `docker-compose.yml`, `app.py` e `logic.py`: protótipo isolado com MQTT, API local e MySQL.
- `algoritmo_entrada.py`: valida e publica um evento simulado em `casa/eventos`.
- `algoritmo_saida.py`: escuta `casa/notificacoes/saida` e exibe avisos no terminal.
- `roteiro.md`: instruções de execução, demonstração offline/reconexão e testes.

**Validação integrada:** em 30/11/2026, com Docker Engine 29.1.3, Compose 2.40.3, Node-RED 4.1.4, Mosquitto 2.1.2 e MySQL 8.4.13, foram executados os dois Injects do Node-RED. Os resultados apareceram no Debug e no MySQL: portão → `dissuadir_e_notificar`; animal/folhagem → `registrar_e_monitorar`, sem ação de alarme. Isso valida apenas o fluxo de eventos simulados no Compose; não valida sensores, vídeo, TTS Docker, sirene/luz físicas, notificações externas, latência ou autonomia do UPS.

## Interface gráfica do protótipo isolado

Com os serviços iniciados, abra `http://localhost:8080/`. O painel mostra conectividade simulada, estado do broker, eventos recentes com descrição e fila de avisos. Use os botões para gerar um evento suspeito nos fundos, simular animal/folhagem, criar um evento personalizado ou marcar a conexão como indisponível/restaurada. **Limpar histórico** pede confirmação e apaga todos os eventos e avisos do banco; **Baixar CSV** exporta o histórico completo de eventos, sinais, descrições, decisões e dados associados da fila. A descrição personalizada é opcional; se omitida, o serviço a gera com base na zona, classificação e sinais. A atualização do esquema preserva e preenche os eventos já armazenados. As ações são de demonstração e não controlam equipamentos nem enviam notificações externas.

## Demonstração rápida, sem instalar ferramentas

1. Abra `demo.html` no navegador.
2. Acione **Animal/folhagem**: o evento deve ser registrado, sem alarme.
3. Acione **Tentativa no portão**: deve aparecer a sequência de dissuasão e o TTS, se disponível.
4. Mostre o histórico e o JSON do evento.

Essa página é uma **simulação de interface**: usa o sintetizador de voz do navegador e salva o histórico no armazenamento local do navegador. Não se conecta a MQTT, Home Assistant nem MySQL. Não apresentem essa página como se esses serviços tivessem sido executados.

## Protótipo integrado opcional (requer Docker Desktop ou Docker Engine + Compose)

1. Requer Docker Engine/Desktop com Docker Compose v2. Se `.env` ainda não existir, copie `.env.example` para `.env` e substitua os dois valores de exemplo por senhas locais fortes. Se já existir, preserve-o. Não compartilhe nem entregue `.env`.
2. No terminal, dentro desta pasta, execute `docker compose up --build -d` e confira os serviços com `docker compose ps`. Se algum serviço não iniciar, consulte `docker compose logs --tail=100 db mosquitto nodered worker`.
3. Abra `http://localhost:1880`. Aguarde o Node-RED conectar ao broker; se solicitado, clique **Deploy**. No fluxo **Seguranca residencial - demo**, acione o botão à esquerda de `SIMULAR animal / folhagem` e depois `SIMULAR tentativa no portao`.
4. No painel Debug do Node-RED, confirme que o evento de animal/folhagem resulta em `registrar_e_monitorar`, com ação `registrar`, e que o evento de portão resulta em `dissuadir_e_notificar`. Essas mensagens são intenções simuladas; nenhum equipamento é acionado. A validação de 30/11/2026 observou os dois resultados no Debug e no MySQL.
5. Consulte os últimos eventos no MySQL:

   `docker compose exec db mysql -udemo -p seguranca -e "SELECT event_id, occurred_at, zone, classification, decision, actions, notification_status FROM events ORDER BY created_at DESC LIMIT 10;"`

   O cliente solicitará `MYSQL_PASSWORD` de `.env`. Cada acionamento gera um novo `event_id`; confirme uma linha para cada evento enviado. No ensaio de 30/11/2026, `animal_ou_folhagem` resultou em `registrar_e_monitorar` e `["registrar"]`; `suspeito` resultou em `dissuadir_e_notificar` e nas intenções de luz, sirene, TTS e notificação. O status foi `nao_integrada_no_prototipo`; nenhuma notificação foi enviada.
6. Home Assistant em `http://localhost:8123` é opcional para esse teste e não faz parte do fluxo de eventos do Node-RED. A configuração contém apenas `default_config`; adicionar MQTT pela interface não integra sensores nem liga automações ao protótipo.
7. Para parar preservando o banco: `docker compose down`. **Não use `docker compose down -v`** se quiser manter o histórico; `-v` remove os volumes persistentes.

O caminho de demonstração é **Node-RED Inject → MQTT `casa/eventos` → worker → MySQL e MQTT `casa/acoes` → Debug do Node-RED**. Os JSONs do fluxo são eventos pré-montados; o protótipo não implementa a janela de correlação de 30 s. Ele não usa sensores reais, Home Assistant, NVR ou vídeo, não aciona sirene/luz física, não sintetiza TTS e não envia notificações externas.

As portas publicadas ficam em `localhost`; o broker permite conexão anônima somente na rede isolada do Compose. Isso é uma configuração didática, não de produção. Não exponha portas, não use essas configurações em uma residência real e não coloque senhas reais no material da disciplina.

## Testes locais sem Docker

O teste unitário da regra de decisão não precisa instalar as dependências MQTT/MySQL:

`python3 -m unittest discover -s worker -p "test_*.py"`

Ele verifica os casos de animal/folhagem, sinais repetidos e dois sinais distintos. **Não** testa broker, contêineres ou persistência MySQL. Para validar o fluxo integrado, execute os passos Docker acima em um computador com Docker; confira tanto Debug quanto a consulta SQL.

## Limites e conferências antes da entrega

- O fluxo Docker integrado da raiz foi validado em 30/11/2026; não foram testados sensores, Home Assistant no fluxo, NVR, TTS Docker, sirene/luz, notificação externa, latência, falha WAN, UPS ou medições de armazenamento. Registrem resultados desses itens somente após testes reais.
- A planta é esquemática; confirmem dimensões, portas e a posição real das árvores.
- A lista de custos usa faixas preliminares e links de busca de mercado, não cotações confirmadas. Atualizem preços, fornecedor e data da consulta no relatório e na apresentação.
- O cronograma registrado no enunciado é entrega do projeto completo em **01/12/2026** e apresentação individual do diferencial em **11/12/2026**; confirmem com o professor se datas e formato permanecem válidos.
- O GPSC requer acesso da equipe. Não compartilhem senha aqui; usem o relatório para preencher o sistema.

## Protótipo isolado — parte do Mihael

O protótipo desta pasta é independente dos serviços da raiz do projeto:

- MQTT local com Mosquitto recebe eventos e publica avisos liberados no tópico `casa/notificacoes/saida`.
- MySQL guarda os eventos e a fila durável de notificações pendentes.
- API local em `http://localhost:8080` permite simular eventos e a disponibilidade da Internet.
- A fila só é liberada quando o estado simulado da Internet volta a disponível. A emissão MQTT é local; não há envio real de SMS, push, e-mail ou chamada.

Execute os testes e siga [roteiro.md](roteiro.md). O protótipo não integra câmeras, sensores, Home Assistant, VPN ou UPS e não detecta automaticamente uma queda real de Internet. As configurações são didáticas, limitadas a `localhost` na máquina hospedeira e não devem ser expostas à Internet.

**Teste integrado deste protótipo em 11/12/2026:** Docker Engine 29.10.1 e Compose 5.8.1. Mosquitto, MySQL e API iniciaram; `/health` retornou `{"ok":true}`. Durante a indisponibilidade simulada, o evento suspeito dos fundos foi gravado e a notificação ficou `pending`; animal/folhagem foi registrado sem notificação. Após marcar a reconexão, a fila passou a `released`, o aviso foi observado em `casa/notificacoes/saida` por um assinante MQTT e as linhas foram confirmadas diretamente no MySQL. Isso não testa uma falha WAN real nem entrega a um serviço externo.

**Interface gráfica adicionada e testada em 11/12/2026:** a página raiz carrega no navegador; foram testados os controles de queda/reconexão, os dois cenários rápidos e o formulário personalizado para um corredor lateral.

**Descrições dos eventos adicionadas e testadas em 11/12/2026:** a descrição automática e a descrição manual aparecem na lista; a coluna foi migrada e preenchida para os registros anteriores sem apagar os dados.

**Exportação CSV adicionada e testada em 11/12/2026:** o endpoint de download retornou `text/csv` como anexo e exportou o histórico completo do MySQL, incluindo a descrição personalizada e as colunas de notificação.

**Limpeza do histórico adicionada e testada em 11/12/2026:** após confirmação, foram apagados os 7 eventos de demonstração e 5 avisos; a API e o MySQL confirmaram as duas tabelas vazias, sem remover volumes.

## Algoritmos Python de entrada e saída

Os dois scripts podem ser executados dentro do container `app`, que já tem acesso ao broker pela rede Docker:

```powershell
docker compose exec app python algoritmo_entrada.py --zone fundos --classification suspeito --signals contato_porta pir_fundos
docker compose exec app python algoritmo_entrada.py --zone jardim --classification animal_ou_folhagem --signals pir_jardim
docker compose exec app python algoritmo_saida.py
```

O algoritmo de entrada publica eventos no MQTT; o serviço principal os registra no MySQL e, quando aplicável, publica um aviso de saída. Inicie `algoritmo_saida.py` antes de gerar o evento se quiser observar o aviso em tempo real. Encerre a escuta com Ctrl+C. Os eventos permanecem simulados.

**Teste integrado dos algoritmos em 11/12/2026:** o algoritmo de saída recebeu no tópico MQTT o aviso correspondente ao evento publicado pelo algoritmo de entrada. O evento foi persistido no MySQL e removido após o teste, sem apagar os demais registros. Os dez testes automatizados passaram.

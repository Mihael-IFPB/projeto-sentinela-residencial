# Roteiro de execução e testes

Este protótipo demonstra processamento local e fila de avisos durante uma interrupção **simulada** da Internet. Ele não envia notificações externas nem monitora um UPS.

## Requisitos

- Docker Desktop com Docker Compose v2.
- PowerShell.
- Porta local 8080 disponível.

## Subir os serviços

No PowerShell, entre nesta pasta e execute:

```powershell
docker compose up --build -d
docker compose ps
```

Espere até o serviço `app` ficar ativo. Consulte o endpoint de saúde:

```powershell
Invoke-RestMethod http://localhost:8080/health
```

O resultado esperado é `{ "ok": true }`. Se a inicialização falhar, examine os logs:

```powershell
docker compose logs --tail=100 app db mosquitto
```

Abra `http://localhost:8080/` para usar o painel gráfico. Os dois botões de cenário geram eventos prontos; o formulário permite escolher zona, classificação, sinais e uma descrição opcional. Se ficar vazia, a descrição é criada automaticamente e salva com o evento. O botão **Baixar CSV** exporta o histórico completo, incluindo eventos, sinais, decisões e informações da fila. **Limpar histórico** exige confirmação e remove todos os registros das tabelas `events` e `notification_queue`, zerando os contadores sem apagar volumes Docker nem o estado de conectividade. O botão de conectividade altera apenas o estado simulado usado pela fila.

## Testes automatizados

Os testes de lógica não precisam de Docker nem de dependências externas:

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

O resultado esperado é `OK`, com dez testes: validação/normalização do evento, UUID e sinais, serialização MQTT, classificação, descrições automáticas, validação de descrição personalizada e formatação dos algoritmos de entrada/saída.

## Demonstrar a fila offline e a reconexão

1. Marque a Internet como indisponível:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/internet -ContentType 'application/json' -Body '{"available":false}'
   ```

2. Envie um evento de risco dos fundos com dois sinais diferentes:

   ```powershell
   $event = @{
     device_id = 'sensor_fundos'
     zone = 'fundos'
     classification = 'suspeito'
     signals = @('contato_porta', 'pir_fundos')
     media_ref = 'demo://fundos-evento'
   } | ConvertTo-Json
   Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/events -ContentType 'application/json' -Body $event
   ```

   A resposta deve conter `accepted: true` e um `event_id`. O serviço gera o UUID quando não é fornecido.

3. Aguarde um instante e consulte o estado:

   ```powershell
   Invoke-RestMethod http://localhost:8080/api/status | ConvertTo-Json -Depth 6
   ```

   Confirme um evento com decisão `dissuadir_e_notificar` e uma notificação com estado `pending`. Isso mostra que a automação local gravou a evidência e guardou o aviso enquanto a conectividade estava marcada como indisponível.

4. Restaure a conectividade:

   ```powershell
   Invoke-RestMethod -Method Post -Uri http://localhost:8080/api/internet -ContentType 'application/json' -Body '{"available":true}'
   ```

5. Consulte novamente `/api/status`. A notificação deve estar como `released`, com `released_at` preenchido. O aviso foi publicado no MQTT local, tópico `casa/notificacoes/saida`; confira também:

   ```powershell
   docker compose logs --tail=50 app
   ```

   O log confirma a publicação, não a entrega a um celular ou a outro destino remoto.

6. Verifique o caso de baixo risco usando `classification = 'animal_ou_folhagem'` e `signals = @('pir_jardim')`. O evento deve ser registrado como `registrar_e_monitorar`, sem criar item na fila de notificações.

## Inspecionar o banco e encerrar

O banco não publica sua porta no host; para consultar pelo contêiner:

```powershell
docker compose exec db mysql -uapp -pdemo-local-only continuidade -e "SELECT event_id, zone, classification, decision FROM events ORDER BY created_at DESC LIMIT 10;"
docker compose exec db mysql -uapp -pdemo-local-only continuidade -e "SELECT event_id, status, queued_at, released_at FROM notification_queue ORDER BY queued_at DESC LIMIT 10;"
```

As senhas padrão são apenas para demonstração em rede isolada do Compose; substitua-as com variáveis locais se necessário e nunca exponha o serviço. Para parar sem apagar o histórico:

```powershell
docker compose down
```

Não use `docker compose down -v` se quiser conservar o banco e o estado persistido.

## Limites do teste

- A API apenas simula o estado da Internet; não faz sondagem real de conectividade WAN.
- A fila e os avisos são persistidos/transportados localmente; nenhum SMS, push, e-mail ou chamada é realizado.
- MQTT QoS 1 pode reentregar mensagens. Consumidores reais devem deduplicar por `event_id`.
- Não há sensores, câmeras/NVR, máscaras aplicadas a equipamentos, Home Assistant, VPN ou hardware de alarme integrados.
- UPS e autonomia não são monitorados nem testados.

## Validação integrada realizada

Em 11/12/2026, com Docker Engine 29.10.1 e Compose 5.8.1, os três serviços iniciaram e `/health` retornou `{"ok":true}`. Com a Internet marcada como indisponível pela API:

- Um evento `suspeito` nos `fundos`, com `contato_porta` e `pir_fundos`, foi gravado no MySQL e sua notificação ficou `pending`.
- Um evento `animal_ou_folhagem` foi gravado com decisão `registrar_e_monitorar`, sem entrar na fila.
- Após restaurar o estado de conectividade, o aviso de risco ficou `released`; um assinante recebeu o payload no tópico `casa/notificacoes/saida`.
- As decisões e o estado final da fila também foram verificados por consultas SQL diretas.

Essa execução valida o fluxo local com conectividade **simulada**; não equivale a teste de WAN, hardware, câmera ou entrega de notificação externa.

## Interface gráfica

O painel em `http://localhost:8080/` apresenta o estado MQTT, a conectividade simulada, os contadores, os eventos recentes e o estado dos avisos. Para demonstrar a fila, primeiro clique em **Simular queda da Internet**, gere **Tentativa nos fundos** e confirme `Pendente`; depois clique em **Simular reconexão** e confirme `Liberado`. O cenário **Animal ou folhagem** deve aparecer como registrado sem criar aviso.

Validação manual realizada no navegador em 11/12/2026: carregamento do painel, alternância de conectividade, evento suspeito pendente/liberado, evento animal/folhagem sem aviso, envio pelo formulário personalizado para `corredor_lateral`, descrição automática e descrição manual persistida. O endpoint da exportação CSV foi validado como anexo com todos os eventos e colunas da fila. O botão de limpeza foi confirmado no navegador; a API e consulta MySQL verificaram zero linhas em `events` e `notification_queue`, preservando os volumes. Ao atualizar o container, o serviço adicionou a coluna e preencheu as descrições dos registros antigos sem apagar o banco.

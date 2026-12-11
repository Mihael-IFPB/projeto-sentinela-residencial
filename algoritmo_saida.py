import argparse
import json
import logging
import os

import paho.mqtt.client as mqtt


NOTIFICATION_TOPIC = "casa/notificacoes/saida"
MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))


def format_notification(payload):
    if not isinstance(payload, dict):
        raise ValueError("A notificação precisa ser um objeto JSON.")

    event_id = payload.get("event_id")
    message = payload.get("message")
    if not isinstance(event_id, str) or not event_id.strip():
        raise ValueError("A notificação não contém event_id válido.")
    if not isinstance(message, str) or not message.strip():
        raise ValueError("A notificação não contém message válido.")

    mode = "simulada" if payload.get("simulated", False) else "recebida"
    return f"[{mode}] {message.strip()} (evento {event_id})"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Escuta e exibe notificações de casa/notificacoes/saida."
    )
    parser.add_argument(
        "--host",
        default=MQTT_HOST,
        help="Host do broker MQTT (padrão: MQTT_HOST ou localhost).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=MQTT_PORT,
        help="Porta do broker MQTT (padrão: MQTT_PORT ou 1883).",
    )
    return parser.parse_args()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = parse_args()
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="mihael-algoritmo-saida",
    )

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logging.error("Conexão MQTT recusada: %s", reason_code)
            return
        result, _ = client.subscribe(NOTIFICATION_TOPIC, qos=1)
        if result != mqtt.MQTT_ERR_SUCCESS:
            logging.error("Falha na inscrição MQTT: código %s.", result)
            return
        logging.info("Escutando avisos em %s. Pressione Ctrl+C para encerrar.", NOTIFICATION_TOPIC)

    def on_message(client, userdata, message):
        try:
            payload = json.loads(message.payload.decode("utf-8"))
            logging.info(format_notification(payload))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            logging.exception("Mensagem inválida recebida em %s.", message.topic)

    client.on_connect = on_connect
    client.on_message = on_message
    try:
        client.connect(args.host, args.port, keepalive=60)
        client.loop_forever()
    except KeyboardInterrupt:
        logging.info("Escuta encerrada pelo usuário.")
    except OSError as error:
        logging.error("%s", error)
        return 1
    finally:
        if client.is_connected():
            client.disconnect()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

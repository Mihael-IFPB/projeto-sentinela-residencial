import argparse
import logging
import os
import threading

import paho.mqtt.client as mqtt

from logic import normalize_event, serialize_for_mqtt


EVENT_TOPIC = "casa/eventos"
MQTT_HOST = os.environ.get("MQTT_HOST", "localhost")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))


def build_event(zone, classification, signals, description="", device_id=None):
    return normalize_event(
        {
            "device_id": device_id or f"demo_{zone}",
            "zone": zone,
            "classification": classification,
            "signals": signals,
            "description": description,
        }
    )


def publish_event(event, host=MQTT_HOST, port=MQTT_PORT, timeout=10):
    connected = threading.Event()
    connection_error = []
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="mihael-algoritmo-entrada",
    )

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            connection_error.append(str(reason_code))
        else:
            connected.set()

    client.on_connect = on_connect
    try:
        client.connect(host, port, keepalive=60)
        client.loop_start()
        if not connected.wait(timeout):
            detail = connection_error[0] if connection_error else "tempo esgotado"
            raise RuntimeError(f"Falha ao conectar ao broker MQTT: {detail}.")

        info = client.publish(EVENT_TOPIC, serialize_for_mqtt(event), qos=1)
        if info.rc != mqtt.MQTT_ERR_SUCCESS:
            raise RuntimeError(f"Falha ao publicar evento MQTT: código {info.rc}.")
        info.wait_for_publish(timeout=timeout)
        if not info.is_published():
            raise RuntimeError("O broker MQTT não confirmou a publicação do evento.")
        return event["event_id"]
    finally:
        if client.is_connected():
            client.disconnect()
        client.loop_stop()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Valida um evento de demonstração e o publica em casa/eventos."
    )
    parser.add_argument(
        "--zone",
        required=True,
        choices=("corredor_lateral", "fundos", "jardim"),
        help="Zona onde o evento simulado ocorreu.",
    )
    parser.add_argument(
        "--classification",
        choices=("suspeito", "animal_ou_folhagem"),
        default="suspeito",
        help="Classificação do evento (padrão: suspeito).",
    )
    parser.add_argument(
        "--signals",
        nargs="+",
        required=True,
        help="Um ou mais identificadores de sinais, por exemplo pir_fundos.",
    )
    parser.add_argument(
        "--description",
        default="",
        help="Descrição opcional; se omitida, será criada automaticamente.",
    )
    parser.add_argument(
        "--device-id",
        default=None,
        help="Identificador opcional do dispositivo de demonstração.",
    )
    return parser.parse_args()


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args = parse_args()
    try:
        event = build_event(
            zone=args.zone,
            classification=args.classification,
            signals=args.signals,
            description=args.description,
            device_id=args.device_id,
        )
        event_id = publish_event(event)
    except (ValueError, OSError, RuntimeError) as error:
        logging.error("Evento não enviado: %s", error)
        return 1

    logging.info("Evento enviado para %s. ID: %s", EVENT_TOPIC, event_id)
    logging.info("Descrição: %s", event["description"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

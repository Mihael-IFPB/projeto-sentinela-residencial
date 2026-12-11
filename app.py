import csv
import io
import json
import logging
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import mysql.connector
import paho.mqtt.client as mqtt

from logic import describe_event, evaluate_event, normalize_event, serialize_for_mqtt


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)

MQTT_HOST = os.environ.get("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MYSQL_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "db"),
    "database": os.environ.get("MYSQL_DATABASE", "continuidade"),
    "user": os.environ.get("MYSQL_USER", "app"),
    "password": os.environ["MYSQL_PASSWORD"],
    "connection_timeout": 5,
}
EVENT_TOPIC = "casa/eventos"
NOTIFICATION_TOPIC = "casa/notificacoes/saida"


SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS events (
        event_id CHAR(36) NOT NULL PRIMARY KEY,
        occurred_at DATETIME(6) NOT NULL,
        device_id VARCHAR(64) NOT NULL,
        zone VARCHAR(64) NOT NULL,
        classification VARCHAR(64) NOT NULL,
        description VARCHAR(255) NOT NULL,
        signals JSON NOT NULL,
        decision VARCHAR(64) NOT NULL,
        actions JSON NOT NULL,
        media_ref VARCHAR(255) NULL,
        created_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
        INDEX idx_events_time (occurred_at),
        INDEX idx_events_zone (zone)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS notification_queue (
        event_id CHAR(36) NOT NULL PRIMARY KEY,
        message VARCHAR(255) NOT NULL,
        status VARCHAR(16) NOT NULL DEFAULT 'pending',
        queued_at TIMESTAMP(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
        released_at TIMESTAMP(6) NULL,
        INDEX idx_queue_status (status, queued_at)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS system_state (
        state_key VARCHAR(64) NOT NULL PRIMARY KEY,
        state_value VARCHAR(16) NOT NULL
    )
    """,
)


class ContinuityService:
    def __init__(self):
        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id="mihael-continuity",
            clean_session=False,
        )
        self.client.manual_ack_set(True)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        self.connected = threading.Event()
        self.dispatch_lock = threading.Lock()

    def connect_database(self):
        return mysql.connector.connect(**MYSQL_CONFIG)

    def initialize_database(self):
        for attempt in range(1, 21):
            try:
                connection = self.connect_database()
                try:
                    with connection.cursor() as cursor:
                        for statement in SCHEMA:
                            cursor.execute(statement)
                        cursor.execute("SHOW COLUMNS FROM events LIKE 'description'")
                        if not cursor.fetchone():
                            cursor.execute(
                                """
                                ALTER TABLE events
                                ADD COLUMN description VARCHAR(255) NOT NULL DEFAULT ''
                                AFTER classification
                                """
                            )
                        cursor.execute(
                            """
                            SELECT event_id, zone, classification, signals
                            FROM events WHERE description = ''
                            """
                        )
                        for event_id, zone, classification, raw_signals in cursor.fetchall():
                            signals = (
                                json.loads(raw_signals)
                                if isinstance(raw_signals, str)
                                else raw_signals
                            )
                            cursor.execute(
                                "UPDATE events SET description = %s WHERE event_id = %s",
                                (
                                    describe_event(zone, classification, signals),
                                    event_id,
                                ),
                            )
                        cursor.execute(
                            """
                            INSERT IGNORE INTO system_state (state_key, state_value)
                            VALUES ('internet_available', '1')
                            """
                        )
                    connection.commit()
                finally:
                    connection.close()
                return
            except mysql.connector.Error:
                if attempt == 20:
                    raise
                logging.warning("MySQL ainda indisponível (%s/20).", attempt)
                time.sleep(3)

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logging.error("Conexão MQTT recusada: %s", reason_code)
            return
        result, _ = client.subscribe(EVENT_TOPIC, qos=1)
        if result != mqtt.MQTT_ERR_SUCCESS:
            logging.error("Não foi possível assinar o tópico %s.", EVENT_TOPIC)
            return
        logging.info("Conectado ao MQTT e inscrito em %s.", EVENT_TOPIC)
        self.connected.set()
        threading.Thread(target=self.release_pending, daemon=True).start()

    def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        self.connected.clear()
        if reason_code.is_failure:
            logging.warning("Conexão MQTT encerrada: %s", reason_code)

    def on_message(self, client, userdata, message):
        try:
            raw_event = json.loads(message.payload.decode("utf-8"))
            event = normalize_event(raw_event)
            decision, actions = evaluate_event(event["classification"], event["signals"])
            connection = self.connect_database()
            try:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT IGNORE INTO events
                            (event_id, occurred_at, device_id, zone, classification,
                             description, signals, decision, actions, media_ref)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        (
                            event["event_id"],
                            event["occurred_at"],
                            event["device_id"],
                            event["zone"],
                            event["classification"],
                            event["description"],
                            json.dumps(event["signals"], ensure_ascii=False),
                            decision,
                            json.dumps(actions, ensure_ascii=False),
                            event["media_ref"],
                        ),
                    )
                    is_new = cursor.rowcount == 1
                    if is_new and decision == "dissuadir_e_notificar":
                        cursor.execute(
                            """
                            INSERT INTO notification_queue (event_id, message)
                            VALUES (%s, %s)
                            """,
                            (event["event_id"], "Verifique a ocorrência na área monitorada."),
                        )
                connection.commit()
            finally:
                connection.close()

            client.ack(message.mid, message.qos)
            if is_new:
                logging.info("Evento %s registrado: %s.", event["event_id"], decision)
                if decision == "dissuadir_e_notificar" and self.internet_available():
                    threading.Thread(target=self.release_pending, daemon=True).start()
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            logging.exception("Evento MQTT inválido; mensagem descartada.")
            client.ack(message.mid, message.qos)
        except mysql.connector.Error:
            logging.exception("Falha ao persistir evento; será solicitada nova entrega.")
            client.disconnect()

    def internet_available(self):
        connection = self.connect_database()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT state_value FROM system_state WHERE state_key = 'internet_available'"
                )
                row = cursor.fetchone()
                return row is not None and row[0] == "1"
        finally:
            connection.close()

    def set_internet_available(self, available):
        connection = self.connect_database()
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE system_state SET state_value = %s
                    WHERE state_key = 'internet_available'
                    """,
                    ("1" if available else "0",),
                )
            connection.commit()
        finally:
            connection.close()
        if available:
            self.release_pending()

    def release_pending(self):
        if not self.connected.is_set() or not self.dispatch_lock.acquire(blocking=False):
            return
        try:
            if not self.internet_available():
                return
            connection = self.connect_database()
            try:
                with connection.cursor(dictionary=True) as cursor:
                    cursor.execute(
                        """
                        SELECT event_id, message FROM notification_queue
                        WHERE status = 'pending' ORDER BY queued_at
                        """
                    )
                    pending = cursor.fetchall()
            finally:
                connection.close()

            for item in pending:
                if not self.internet_available():
                    break
                payload = json.dumps(
                    {
                        "event_id": item["event_id"],
                        "message": item["message"],
                        "simulated": True,
                    },
                    ensure_ascii=False,
                )
                info = self.client.publish(NOTIFICATION_TOPIC, payload, qos=1)
                if info.rc != mqtt.MQTT_ERR_SUCCESS:
                    logging.error("Falha ao publicar notificação %s.", item["event_id"])
                    break
                info.wait_for_publish(timeout=5)
                if not info.is_published():
                    logging.error("Falha ao publicar notificação %s.", item["event_id"])
                    break

                connection = self.connect_database()
                try:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            UPDATE notification_queue
                            SET status = 'released', released_at = CURRENT_TIMESTAMP(6)
                            WHERE event_id = %s AND status = 'pending'
                            """,
                            (item["event_id"],),
                        )
                    connection.commit()
                finally:
                    connection.close()
                logging.info(
                    "Notificação %s liberada no MQTT (entrega externa não integrada).",
                    item["event_id"],
                )
        except mysql.connector.Error:
            logging.exception("Falha ao consultar/atualizar a fila local.")
        finally:
            self.dispatch_lock.release()

    def status(self):
        connection = self.connect_database()
        try:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    "SELECT state_value FROM system_state WHERE state_key = 'internet_available'"
                )
                state = cursor.fetchone()
                cursor.execute(
                    """
                    SELECT event_id, occurred_at, zone, classification, description, decision, signals
                    FROM events ORDER BY created_at DESC LIMIT 20
                    """
                )
                events = cursor.fetchall()
                for event in events:
                    if isinstance(event["signals"], str):
                        event["signals"] = json.loads(event["signals"])
                cursor.execute(
                    """
                    SELECT event_id, message, status, queued_at, released_at
                    FROM notification_queue ORDER BY queued_at DESC LIMIT 50
                    """
                )
                notifications = cursor.fetchall()
            return {
                "internet_available_simulated": bool(state and state["state_value"] == "1"),
                "mqtt_connected": self.connected.is_set(),
                "events": events,
                "notifications": notifications,
                "notification_topic": NOTIFICATION_TOPIC,
            }
        finally:
            connection.close()

    def clear_history(self):
        connection = self.connect_database()
        try:
            with connection.cursor() as cursor:
                cursor.execute("DELETE FROM notification_queue")
                deleted_notifications = cursor.rowcount
                cursor.execute("DELETE FROM events")
                deleted_events = cursor.rowcount
            connection.commit()
            return {
                "deleted_events": deleted_events,
                "deleted_notifications": deleted_notifications,
            }
        except mysql.connector.Error:
            connection.rollback()
            raise
        finally:
            connection.close()


class APIHandler(BaseHTTPRequestHandler):
    server_version = "MihaelContinuity/1.0"

    def send_json(self, status_code, body):
        encoded = json.dumps(body, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def send_html(self, status_code, body):
        encoded = body.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(encoded)

    def send_csv(self, rows):
        output = io.StringIO(newline="")
        writer = csv.writer(output, lineterminator="\r\n")
        writer.writerow(
            [
                "event_id",
                "occurred_at_utc",
                "device_id",
                "zone",
                "classification",
                "description",
                "signals",
                "decision",
                "actions",
                "media_ref",
                "notification_status",
                "notification_message",
                "notification_queued_at",
                "notification_released_at",
            ]
        )
        for row in rows:
            signals = row["signals"]
            actions = row["actions"]
            if isinstance(signals, str):
                signals = json.loads(signals)
            if isinstance(actions, str):
                actions = json.loads(actions)
            values = [
                row["event_id"],
                row["occurred_at"],
                row["device_id"],
                row["zone"],
                row["classification"],
                row["description"],
                ", ".join(signals or []),
                row["decision"],
                ", ".join(actions or []),
                row["media_ref"],
                row["notification_status"],
                row["notification_message"],
                row["notification_queued_at"],
                row["notification_released_at"],
            ]
            writer.writerow(self.csv_safe(value) for value in values)

        encoded = ("\ufeff" + output.getvalue()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/csv; charset=utf-8")
        self.send_header(
            "Content-Disposition",
            'attachment; filename="eventos-seguranca.csv"',
        )
        self.send_header("Content-Length", str(len(encoded)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(encoded)

    @staticmethod
    def csv_safe(value):
        if value is None:
            return ""
        text = str(value)
        if text.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + text
        return text

    def read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 1 or length > 65536:
            raise ValueError("Envie um corpo JSON de até 64 KB.")
        value = json.loads(self.rfile.read(length).decode("utf-8"))
        if not isinstance(value, dict):
            raise ValueError("O corpo precisa ser um objeto JSON.")
        return value

    def do_GET(self):
        if self.path in {"/", "/index.html"}:
            try:
                page = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
                self.send_html(200, page)
            except OSError:
                logging.exception("Não foi possível carregar a interface web.")
                self.send_json(500, {"error": "Interface web indisponível."})
        elif self.path == "/health":
            try:
                self.server.service.status()
                self.send_json(200, {"ok": True})
            except mysql.connector.Error:
                logging.exception("Verificação de saúde não conseguiu consultar MySQL.")
                self.send_json(503, {"error": "Banco de dados indisponível."})
        elif self.path == "/api/status":
            try:
                self.send_json(200, self.server.service.status())
            except mysql.connector.Error:
                logging.exception("Falha ao consultar estado do sistema.")
                self.send_json(503, {"error": "Banco de dados indisponível."})
        elif self.path == "/api/export.csv":
            connection = None
            try:
                connection = self.server.service.connect_database()
                with connection.cursor(dictionary=True) as cursor:
                    cursor.execute(
                        """
                        SELECT e.event_id, e.occurred_at, e.device_id, e.zone,
                               e.classification, e.description, e.signals, e.decision,
                               e.actions, e.media_ref, q.status AS notification_status,
                               q.message AS notification_message, q.queued_at AS notification_queued_at,
                               q.released_at AS notification_released_at
                        FROM events e
                        LEFT JOIN notification_queue q ON q.event_id = e.event_id
                        ORDER BY e.created_at DESC
                        """
                    )
                    self.send_csv(cursor.fetchall())
            except mysql.connector.Error:
                logging.exception("Falha ao exportar histórico CSV.")
                self.send_json(503, {"error": "Banco de dados indisponível."})
            finally:
                if connection is not None:
                    connection.close()
        else:
            self.send_json(404, {"error": "Rota não encontrada."})

    def do_POST(self):
        try:
            body = self.read_json()
            if self.path == "/api/clear":
                deleted = self.server.service.clear_history()
                self.send_json(200, deleted)
            elif self.path == "/api/events":
                event = normalize_event(body)
                info = self.server.service.client.publish(
                    EVENT_TOPIC, serialize_for_mqtt(event), qos=1
                )
                if info.rc != mqtt.MQTT_ERR_SUCCESS:
                    self.send_json(503, {"error": "Broker MQTT indisponível."})
                    return
                info.wait_for_publish(timeout=5)
                if not info.is_published():
                    self.send_json(503, {"error": "Broker MQTT indisponível."})
                    return
                self.send_json(202, {"accepted": True, "event_id": event["event_id"]})
            elif self.path == "/api/internet":
                available = body.get("available")
                if not isinstance(available, bool):
                    raise ValueError("available precisa ser true ou false.")
                self.server.service.set_internet_available(available)
                self.send_json(
                    200,
                    {
                        "internet_available_simulated": available,
                        "message": (
                            "Conectividade marcada como disponível; a fila será liberada ao conectar ao MQTT."
                            if available
                            else "Notificações ficarão na fila local."
                        ),
                    },
                )
            else:
                self.send_json(404, {"error": "Rota não encontrada."})
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self.send_json(400, {"error": str(error)})
        except mysql.connector.Error:
            logging.exception("Falha de banco ao processar requisição HTTP.")
            self.send_json(503, {"error": "Banco de dados indisponível."})

    def log_message(self, format_string, *args):
        logging.info("%s - %s", self.address_string(), format_string % args)


def main():
    service = ContinuityService()
    service.initialize_database()
    service.client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    service.client.loop_start()
    if not service.connected.wait(timeout=15):
        raise RuntimeError("Não foi possível conectar ao broker MQTT.")

    service.release_pending()
    server = ThreadingHTTPServer(("0.0.0.0", 8080), APIHandler)
    server.service = service
    logging.info("API local pronta na porta 8080.")
    try:
        server.serve_forever()
    finally:
        server.server_close()
        service.client.loop_stop()
        service.client.disconnect()


if __name__ == "__main__":
    main()

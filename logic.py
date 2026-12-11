import json
import uuid
from datetime import datetime, timezone


LOW_RISK_CLASSIFICATIONS = {"animal_ou_folhagem", "animal_or_foliage"}
SIGNAL_LABELS = {
    "contato_porta": "contato da porta",
    "pir_fundos": "sensor de movimento nos fundos",
    "pir_lateral": "sensor de movimento lateral",
    "pir_jardim": "sensor de movimento no jardim",
    "camera_acesso": "câmera do acesso",
}
ZONE_LABELS = {
    "corredor_lateral": "corredor lateral",
    "fundos": "fundos",
    "jardim": "jardim",
}


def describe_event(zone, classification, signals):
    zone_label = ZONE_LABELS.get(zone, zone.replace("_", " "))
    signal_labels = [SIGNAL_LABELS.get(signal, signal.replace("_", " ")) for signal in signals]
    signal_summary = ", ".join(signal_labels) if signal_labels else "atividade não especificada"

    if classification in LOW_RISK_CLASSIFICATIONS:
        return (
            f"Movimento compatível com animal ou folhagem em {zone_label}; "
            "registrado sem gerar aviso."
        )
    if len(set(signals)) >= 2:
        return (
            f"Evento suspeito em {zone_label}, confirmado pelos sinais: "
            f"{signal_summary}."
        )
    return f"Sinal de atividade em {zone_label}: {signal_summary}; registrado para monitoramento."


def normalize_event(event):
    if not isinstance(event, dict):
        raise ValueError("O evento precisa ser um objeto JSON.")

    signals = event.get("signals", [])
    if not isinstance(signals, list) or not all(
        isinstance(signal, str) and signal.strip() for signal in signals
    ):
        raise ValueError("signals precisa ser uma lista de textos não vazios.")

    occurred_at = event.get("occurred_at")
    if occurred_at:
        try:
            parsed = datetime.fromisoformat(str(occurred_at).replace("Z", "+00:00"))
        except ValueError as error:
            raise ValueError("occurred_at precisa ser uma data ISO válida.") from error
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        occurred_at = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    else:
        occurred_at = datetime.now(timezone.utc).replace(tzinfo=None)

    normalized = {
        "event_id": str(event.get("event_id") or uuid.uuid4()),
        "occurred_at": occurred_at,
        "device_id": str(event.get("device_id") or "sensor_sem_id")[:64],
        "zone": str(event.get("zone") or "zona_nao_informada")[:64],
        "classification": str(event.get("classification") or "nao_classificado")[:64],
        "signals": list(dict.fromkeys(signal.strip() for signal in signals)),
        "media_ref": str(event["media_ref"])[:255] if event.get("media_ref") else None,
    }
    description = event.get("description", "")
    if description is not None and not isinstance(description, str):
        raise ValueError("description precisa ser um texto.")
    description = description.strip() if description else ""
    if len(description) > 255:
        raise ValueError("description deve ter no máximo 255 caracteres.")
    normalized["description"] = description or describe_event(
        normalized["zone"], normalized["classification"], normalized["signals"]
    )

    try:
        normalized["event_id"] = str(uuid.UUID(normalized["event_id"]))
    except ValueError as error:
        raise ValueError("event_id precisa ser um UUID válido.") from error

    return normalized


def evaluate_event(classification, signals):
    confirmed = (
        len(set(signals)) >= 2
        and classification not in LOW_RISK_CLASSIFICATIONS
    )
    if confirmed:
        return "dissuadir_e_notificar", ["luz", "sirene_temporizada", "notificacao"]
    return "registrar_e_monitorar", ["registrar"]


def serialize_for_mqtt(event):
    payload = dict(event)
    payload["occurred_at"] = event["occurred_at"].replace(tzinfo=timezone.utc).isoformat()
    return json.dumps(payload, ensure_ascii=False)

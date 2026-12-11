import unittest
import json
import uuid

from algoritmo_entrada import build_event
from algoritmo_saida import format_notification
from logic import describe_event, evaluate_event, normalize_event, serialize_for_mqtt


class EventLogicTests(unittest.TestCase):
    def test_confirmed_event_is_classified_for_notification(self):
        decision, actions = evaluate_event("suspeito", ["contato_porta", "pir_fundos"])
        self.assertEqual(decision, "dissuadir_e_notificar")
        self.assertIn("notificacao", actions)

    def test_one_signal_and_foliage_do_not_create_notification(self):
        self.assertEqual(
            evaluate_event("suspeito", ["pir_lateral"]),
            ("registrar_e_monitorar", ["registrar"]),
        )
        self.assertEqual(
            evaluate_event("animal_ou_folhagem", ["pir_lateral", "camera"]),
            ("registrar_e_monitorar", ["registrar"]),
        )

    def test_normalize_event_generates_uuid_and_deduplicates_signals(self):
        event = normalize_event(
            {
                "zone": "fundos",
                "classification": "suspeito",
                "signals": ["pir_fundos", "pir_fundos", "contato_porta"],
            }
        )
        self.assertEqual(str(uuid.UUID(event["event_id"])), event["event_id"])
        self.assertEqual(event["signals"], ["pir_fundos", "contato_porta"])

    def test_invalid_signal_shape_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_event({"signals": "pir_fundos"})

    def test_mqtt_serialization_preserves_generated_event_id(self):
        event = normalize_event({"signals": ["pir_fundos"]})
        payload = json.loads(serialize_for_mqtt(event))
        self.assertEqual(payload["event_id"], event["event_id"])
        self.assertTrue(payload["occurred_at"].endswith("+00:00"))

    def test_suspected_event_gets_description_from_zone_and_signals(self):
        event = normalize_event(
            {
                "zone": "corredor_lateral",
                "classification": "suspeito",
                "signals": ["contato_porta", "pir_lateral"],
            }
        )
        self.assertIn("corredor lateral", event["description"])
        self.assertIn("contato da porta", event["description"])
        self.assertIn("sensor de movimento lateral", event["description"])

    def test_custom_description_is_trimmed_and_length_is_validated(self):
        event = normalize_event({"signals": ["pir_fundos"], "description": "  Teste manual  "})
        self.assertEqual(event["description"], "Teste manual")

        with self.assertRaises(ValueError):
            normalize_event({"signals": [], "description": "x" * 256})

        with self.assertRaises(ValueError):
            normalize_event({"signals": [], "description": 123})

    def test_low_risk_description_does_not_claim_an_alarm(self):
        description = describe_event("jardim", "animal_ou_folhagem", ["pir_jardim"])
        self.assertIn("animal ou folhagem", description)
        self.assertIn("sem gerar aviso", description)

    def test_input_algorithm_builds_a_described_event(self):
        event = build_event(
            "corredor_lateral",
            "suspeito",
            ["pir_lateral", "contato_porta"],
        )
        self.assertEqual(event["zone"], "corredor_lateral")
        self.assertIn("corredor lateral", event["description"])

    def test_output_algorithm_formats_and_validates_notifications(self):
        line = format_notification(
            {
                "event_id": "test-event",
                "message": "Verifique os fundos.",
                "simulated": True,
            }
        )
        self.assertEqual(
            line,
            "[simulada] Verifique os fundos. (evento test-event)",
        )
        with self.assertRaises(ValueError):
            format_notification({"message": "Mensagem sem ID"})


if __name__ == "__main__":
    unittest.main()

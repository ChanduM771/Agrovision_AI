import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import types
import urllib.parse
import unittest
from pathlib import Path
from unittest import mock

from werkzeug.security import check_password_hash

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

for name in ["chromadb", "gtts", "google", "google.genai", "google.genai.types"]:
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["gtts"].gTTS = object
sys.modules["google"].genai = sys.modules["google.genai"]
sys.modules["google.genai"].types = sys.modules["google.genai.types"]
sys.modules["google.genai"].Client = object
sys.modules["google.genai.types"].GenerateContentConfig = lambda **kwargs: kwargs

TMP = tempfile.mkdtemp()
os.environ["AUTH_DB_PATH"] = str(Path(TMP) / "test.db")

import app as backend  # noqa: E402
import contact_utils  # noqa: E402


class AuthTests(unittest.TestCase):
    def setUp(self):
        conn = sqlite3.connect(backend.DB_PATH)
        for table in ["users", "sessions", "login_attempts"]:
            conn.execute(f"DELETE FROM {table}")
        conn.commit()
        conn.close()
        self.client = backend.app.test_client()

    def signup(self, contact, name="Asha", password="correct horse", confirm=None):
        return self.client.post(
            "/api/auth/signup",
            json={
                "name": name,
                "contact": contact,
                "password": password,
                "confirm_password": password if confirm is None else confirm,
            },
        )

    def test_email_signup_creates_user_and_session(self):
        response = self.signup("Asha@Example.com")
        self.assertEqual(response.status_code, 201)
        body = response.get_json()
        self.assertTrue(body["token"])
        self.assertEqual(body["user"]["email"], "asha@example.com")
        self.assertIsNone(body["user"]["phone"])

        conn = sqlite3.connect(backend.DB_PATH)
        password_hash = conn.execute("SELECT password_hash FROM users").fetchone()[0]
        sessions = conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]
        conn.close()
        self.assertTrue(check_password_hash(password_hash, "correct horse"))
        self.assertEqual(sessions, 1)

    def test_phone_signup_and_duplicate_contact(self):
        response = self.signup("98765 43210")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["user"]["phone"], "+919876543210")
        self.assertEqual(self.signup("+91 98765 43210").status_code, 409)

    def test_mismatched_passwords_do_not_create_account(self):
        response = self.signup("asha@example.com", confirm="different password")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error"], "Passwords do not match.")
        conn = sqlite3.connect(backend.DB_PATH)
        self.assertEqual(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)
        conn.close()

    def test_signup_validation(self):
        self.assertEqual(self.signup("asha@example.com", name=" ").status_code, 400)
        self.assertEqual(self.signup("asha@example.com", password="short").status_code, 400)
        self.assertEqual(self.signup("nonsense").status_code, 400)

    def test_legacy_email_field_is_accepted(self):
        response = self.client.post(
            "/api/auth/signup",
            json={
                "name": "Asha",
                "email": "asha@example.com",
                "password": "longenough",
                "confirm_password": "longenough",
            },
        )
        self.assertEqual(response.status_code, 201)

    def test_code_verification_routes_are_removed(self):
        self.assertEqual(
            self.client.post("/api/auth/signup/verify", json={}).status_code, 404
        )
        self.assertEqual(
            self.client.post("/api/auth/signup/resend", json={}).status_code, 404
        )

    def create_account(self, contact):
        response = self.signup(contact)
        self.assertEqual(response.status_code, 201)

    def test_sign_in_with_email_or_phone(self):
        self.create_account("asha@example.com")
        self.create_account("9876543210")
        response = self.client.post(
            "/api/auth/signin",
            json={"contact": "ASHA@example.com", "password": "correct horse"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["token"])
        response = self.client.post(
            "/api/auth/signin",
            json={"contact": "+91 98765 43210", "password": "correct horse"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["user"]["phone"], "+919876543210")

    def test_wrong_password_and_unknown_user_look_the_same(self):
        self.create_account("asha@example.com")
        first = self.client.post(
            "/api/auth/signin",
            json={"contact": "asha@example.com", "password": "nope-nope"},
        )
        second = self.client.post(
            "/api/auth/signin",
            json={"contact": "ghost@example.com", "password": "nope-nope"},
        )
        self.assertEqual((first.status_code, second.status_code), (401, 401))
        self.assertEqual(first.get_json(), second.get_json())

    def test_lockout_after_five_failures(self):
        self.create_account("asha@example.com")
        for _ in range(5):
            response = self.client.post(
                "/api/auth/signin",
                json={"contact": "asha@example.com", "password": "bad-password"},
            )
            self.assertEqual(response.status_code, 401)
        response = self.client.post(
            "/api/auth/signin",
            json={"contact": "asha@example.com", "password": "correct horse"},
        )
        self.assertEqual(response.status_code, 429)
        conn = sqlite3.connect(backend.DB_PATH)
        conn.execute(
            "UPDATE login_attempts SET locked_until = ?", (time.time() - 1,)
        )
        conn.commit()
        conn.close()
        response = self.client.post(
            "/api/auth/signin",
            json={"contact": "asha@example.com", "password": "correct horse"},
        )
        self.assertEqual(response.status_code, 200)


class ContactNormalization(unittest.TestCase):
    def test_email_and_phone_formats(self):
        normalize = contact_utils.normalize_contact
        self.assertEqual(normalize(" Asha@Example.COM "), ("email", "asha@example.com"))
        self.assertEqual(normalize("98765 43210"), ("phone", "+919876543210"))
        self.assertEqual(normalize("+91 98765-43210"), ("phone", "+919876543210"))
        self.assertEqual(normalize("919876543210"), ("phone", "+919876543210"))
        self.assertEqual(normalize("0091 9876543210"), ("phone", "+919876543210"))
        self.assertEqual(normalize("+1 (415) 555-0100"), ("phone", "+14155550100"))

    def test_rejects_invalid_contact(self):
        for value in ["", "abc", "12345", "1234567890", "a@b", "+0123456789"]:
            with self.subTest(value=value), self.assertRaises(contact_utils.ContactError):
                contact_utils.normalize_contact(value)


class AudioRoutes(unittest.TestCase):
    def setUp(self):
        self.client = backend.app.test_client()

    def test_text_to_speech_translates_with_gemini_and_returns_audio(self):
        translated_text = "ಟೊಮೇಟೊ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."

        class FakeTTS:
            def __init__(self, text, lang):
                self.text = text
                self.lang = lang

            def write_to_fp(self, output):
                output.write(b"fake-mp3")

        model = mock.Mock()
        model.models.generate_content.return_value = types.SimpleNamespace(
            text=translated_text
        )
        with (
            mock.patch.object(backend, "get_gemini_client", return_value=model),
            mock.patch.object(backend, "gTTS", FakeTTS),
        ):
            response = self.client.post(
                "/api/tts",
                json={"text": "Check the tomato leaves."},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "audio/mpeg")
        self.assertEqual(response.data, b"fake-mp3")
        self.assertEqual(
            response.headers["X-Kannada-Text"],
            urllib.parse.quote(translated_text),
        )
        self.assertEqual(model.models.generate_content.call_args.kwargs["model"], backend.GEMINI_MODEL)

    def test_text_to_speech_falls_back_when_gemini_model_is_unavailable(self):
        class GeminiUnavailable(Exception):
            code = 503

        translated_text = "ಟೊಮೇಟೊ ಎಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."

        class FakeTTS:
            def __init__(self, text, lang):
                self.text = text
                self.lang = lang

            def write_to_fp(self, output):
                output.write(b"fake-mp3")

        model = mock.Mock()
        model.models.generate_content.side_effect = [
            GeminiUnavailable("temporary overload"),
            types.SimpleNamespace(text=translated_text),
        ]
        with (
            mock.patch.object(backend, "get_gemini_client", return_value=model),
            mock.patch.object(backend, "gTTS", FakeTTS),
        ):
            response = self.client.post(
                "/api/tts",
                json={"text": "Check the tomato leaves."},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [call.kwargs["model"] for call in model.models.generate_content.call_args_list],
            [backend.GEMINI_MODEL, backend.GEMINI_FALLBACK_MODELS[0]],
        )

    def test_text_to_speech_reports_gemini_quota_error(self):
        model = mock.Mock()
        model.models.generate_content.side_effect = RuntimeError("429 quota exceeded")
        with mock.patch.object(backend, "get_gemini_client", return_value=model):
            response = self.client.post("/api/tts", json={"text": "Translate this."})

        self.assertEqual(response.status_code, 502)
        self.assertIn("quota is temporarily exhausted", response.get_json()["error"])

    def test_speech_rejects_non_text_input(self):
        response = self.client.post("/api/speak", json={"text": 42})
        self.assertEqual(response.status_code, 400)


class RagIndexCache(unittest.TestCase):
    def test_collection_reingests_only_when_source_signature_changes(self):
        collection = object()
        signatures = iter([("source-v1",), ("source-v1",), ("source-v2",)])
        with (
            mock.patch.object(backend, "_collection", collection),
            mock.patch.object(backend, "_ingested_source_signature", None),
            mock.patch.object(
                backend, "_source_file_signature", side_effect=lambda: next(signatures)
            ),
            mock.patch.object(backend, "ingest_documents") as ingest,
        ):
            self.assertIs(backend.get_collection(), collection)
            self.assertIs(backend.get_collection(), collection)
            self.assertIs(backend.get_collection(), collection)

        self.assertEqual(ingest.call_count, 2)


class Migration(unittest.TestCase):
    def test_old_users_are_kept_and_pending_signups_removed(self):
        path = Path(TMP) / "old.db"
        conn = sqlite3.connect(path)
        conn.executescript(
            """
            CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE pending_signups (email TEXT PRIMARY KEY, name TEXT NOT NULL,
                password_hash TEXT NOT NULL, otp_code TEXT NOT NULL,
                otp_expires_at REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0);
            INSERT INTO users (name, email, password_hash)
                VALUES ('Old User', 'old@example.com', 'hash');
            INSERT INTO sessions (token, user_id) VALUES ('tok', 1);
            INSERT INTO pending_signups VALUES ('p@example.com', 'P', 'h', '123456', 0, 0);
            """
        )
        conn.commit()
        conn.close()

        with mock.patch.object(backend, "DB_PATH", path):
            backend.init_db()
            conn = backend.get_db()
            columns = [row["name"] for row in conn.execute("PRAGMA table_info(users)")]
            self.assertIn("phone", columns)
            user = conn.execute("SELECT * FROM users").fetchone()
            self.assertEqual(
                (user["name"], user["email"], user["phone"]),
                ("Old User", "old@example.com", None),
            )
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0], 1
            )
            self.assertFalse(
                conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='pending_signups'"
                ).fetchone()
            )
            conn.close()


class RagIndex(unittest.TestCase):
    class Collection:
        def __init__(self):
            self.records = {}
            self.metadata = {}

        def count(self):
            return len(self.records)

        def get(self, include=None):
            return {"ids": list(self.records)}

        def delete(self, ids):
            for record_id in ids:
                self.records.pop(record_id, None)

        def add(self, ids, documents, metadatas):
            for record_id, document, metadata in zip(ids, documents, metadatas):
                self.records[record_id] = (document, metadata)

        def modify(self, metadata):
            self.metadata = metadata

    def test_source_changes_are_synced(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            advice_path = data_dir / "disease_advice.json"
            advice_path.write_text("{}", encoding="utf-8")
            tomato = data_dir / "tomato.md"
            tomato.write_text("## Overview\n" + "Original tomato guidance. " * 3, encoding="utf-8")
            collection = self.Collection()

            with (
                mock.patch.object(backend, "DATA_DIR", data_dir),
                mock.patch.object(backend, "DISEASE_ADVICE_PATH", advice_path),
            ):
                self.assertEqual(backend.ingest_documents(collection), 1)
                initial_manifest = collection.metadata["source_manifest"]
                self.assertIn("Original", collection.records["tomato-0"][0])

                tomato.write_text("## Overview\n" + "Updated tomato guidance. " * 3, encoding="utf-8")
                self.assertEqual(backend.ingest_documents(collection), 1)
                self.assertNotEqual(collection.metadata["source_manifest"], initial_manifest)
                self.assertIn("Updated", collection.records["tomato-0"][0])

                apple = data_dir / "apple.md"
                apple.write_text("## Overview\n" + "Apple guidance. " * 3, encoding="utf-8")
                self.assertEqual(backend.ingest_documents(collection), 2)
                self.assertIn("apple-0", collection.records)

                tomato.unlink()
                self.assertEqual(backend.ingest_documents(collection), 1)
                self.assertEqual(list(collection.records), ["apple-0"])

    def test_curated_remedies_are_indexed_with_crop_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory)
            advice_path = data_dir / "disease_advice.json"
            advice_path.write_text(
                json.dumps(
                    {
                        "Corn_(maize)___Common_rust_": {
                            "display_name": "Common Rust",
                            "crop": "Corn",
                            "symptoms": ["Rust-colored leaf pustules"],
                            "treatment_steps": [{"step": 1, "text": "Remove debris"}],
                            "products": [
                                {
                                    "name": "Product A",
                                    "active_ingredient": "Ingredient A",
                                    "type": "Fungicide",
                                    "group": "FRAC M3",
                                    "dose": "2 g per litre",
                                    "interval_days": 7,
                                    "phi_days": 3,
                                }
                            ],
                            "prevention": ["Rotate crops"],
                            "aliases": ["Corn Rust"],
                            "organic_options": ["Neem oil"],
                            "safety": ["Wear protective clothing"],
                            "best_time_to_spray": "Early morning",
                            "consult_expert_if": "Disease continues",
                            "label_note": "Follow label directions.",
                            "sources": ["TNAU - Maize (https://example.test/maize)"],
                        }
                    }
                ),
                encoding="utf-8",
            )
            collection = self.Collection()

            with (
                mock.patch.object(backend, "DATA_DIR", data_dir),
                mock.patch.object(backend, "DISEASE_ADVICE_PATH", advice_path),
            ):
                self.assertEqual(backend.ingest_documents(collection), 1)

            document, metadata = collection.records["disease-advice-corn-maize-common-rust"]
            self.assertIn("Rust-colored leaf pustules", document)
            self.assertIn("Remove debris", document)
            self.assertIn("2 g per litre", document)
            self.assertIn("Wear protective clothing", document)
            self.assertIn("Early morning", document)
            self.assertIn("Corn Rust", document)
            self.assertIn("TNAU - Maize (https://example.test/maize)", document)
            self.assertEqual(metadata["crop"], "corn")
            self.assertEqual(metadata["kind"], "disease_advice")


class DiagnosisAdvice(unittest.TestCase):
    def setUp(self):
        backend._disease_advice = None

    def test_curated_advice_covers_every_model_class(self):
        advice = json.loads(backend.DISEASE_ADVICE_PATH.read_text(encoding="utf-8"))
        normalize = lambda value: "".join(
            character for character in value.lower() if character.isalnum()
        )
        advice_keys = {
            normalize(alias)
            for key, entry in advice.items()
            for alias in (key, *entry.get("aliases", []))
        }
        mappings_dir = (
            backend.BASE_DIR.parent.parent / "AgroVision_Models" / "class_mappings"
        )

        for mapping_path in mappings_dir.glob("*_class_mapping.json"):
            mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
            for disease in mapping:
                with self.subTest(disease=disease):
                    self.assertIn(normalize(disease), advice_keys)
                    result = backend._curated_diagnosis_advice({"disease": disease})
                    self.assertIn("Recommended actions:", result["english"])
                    self.assertTrue(result["sources"])

    def test_crop_management_records_include_source_citations(self):
        advice = json.loads(backend.DISEASE_ADVICE_PATH.read_text(encoding="utf-8"))

        expected_sources = (
            ("Maize_Crop_management", "TNAU - Irrigated maize", "corn"),
            (
                "Apple_Crop_management",
                "Government of India - Package of practices for apple",
                "apple",
            ),
            ("Potato_Crop_management", "NIPHM - IPM package for potato", "potato"),
        )
        for key, source_name, expected_crop in expected_sources:
            with self.subTest(crop=key):
                document, crop = backend._advice_document(key, advice[key])
                self.assertIn(source_name, document)
                self.assertEqual(crop, expected_crop)

    def test_curated_remedy_is_used_without_gemini(self):
        with (
            mock.patch.object(backend.agrovision_service, "available", return_value=True),
            mock.patch.object(
                backend.agrovision_service,
                "predict",
                return_value={
                    "status": "success",
                    "crop": "apple",
                    "disease": "Apple___Apple_scab",
                },
            ),
            mock.patch.object(backend, "generate_grounded_answer") as generate_answer,
        ):
            response = backend.app.test_client().post(
                "/api/diagnose",
                data={"image": (io.BytesIO(b"image"), "leaf.jpg")},
            )

        body = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertIn("Remove fallen leaves and fruit", body["english"])
        self.assertIn("Cornell - Apple scab", body["sources"][0])
        self.assertIn("Mancozeb 75% WP", body["english"])
        self.assertIn("2.5 g per litre", body["english"])
        generate_answer.assert_not_called()

    def test_missing_local_models_do_not_fall_back_to_another_service(self):
        with (
            mock.patch.object(backend.agrovision_service, "available", return_value=False),
            mock.patch.object(backend.agrovision_service, "predict") as predict,
        ):
            response = backend.app.test_client().post(
                "/api/diagnose",
                data={"image": (io.BytesIO(b"image"), "leaf.jpg")},
            )

        self.assertEqual(response.status_code, 503)
        self.assertIn("local crop classifier and disease models", response.get_json()["error"])
        predict.assert_not_called()

    def test_diagnose_always_uses_crop_then_disease_pipeline_without_crop_override(self):
        with (
            mock.patch.object(backend.agrovision_service, "available", return_value=True),
            mock.patch.object(
                backend.agrovision_service,
                "predict",
                return_value={
                    "status": "success",
                    "crop": "apple",
                    "disease": "Apple___Apple_scab",
                },
            ) as predict,
        ):
            response = backend.app.test_client().post(
                "/api/diagnose",
                data={
                    "image": (io.BytesIO(b"image"), "leaf.jpg"),
                    "crop": "tomato",
                },
            )

        self.assertEqual(response.status_code, 200)
        predict.assert_called_once_with(b"image")


if __name__ == "__main__":
    unittest.main()

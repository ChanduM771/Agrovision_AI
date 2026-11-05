import json
import io
import os
import sqlite3
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

for name in ["chromadb", "deep_translator", "gtts", "google", "google.genai", "google.genai.types"]:
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["deep_translator"].GoogleTranslator = object
sys.modules["gtts"].gTTS = object
sys.modules["google"].genai = sys.modules["google.genai"]
sys.modules["google.genai"].types = sys.modules["google.genai.types"]
sys.modules["google.genai"].Client = object

TMP = tempfile.mkdtemp()
os.environ["AUTH_DB_PATH"] = str(Path(TMP) / "test.db")
os.environ["AUTH_SECRET"] = "unit-test-secret"
for key in ["SMTP_HOST", "SMS_PROVIDER", "AUTH_DEV_MODE"]:
    os.environ.pop(key, None)

import app as backend  # noqa: E402
import otp_delivery as od  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        conn = sqlite3.connect(backend.DB_PATH)
        for table in ["users", "sessions", "pending_signups", "login_attempts"]:
            conn.execute(f"DELETE FROM {table}")
        conn.commit()
        conn.close()
        self.client = backend.app.test_client()
        self.sent = []
        patcher = mock.patch.object(od, "deliver", side_effect=lambda ch, c, otp: self.sent.append((ch, c, otp)) or True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def signup(self, contact, name="Asha", password="correct horse"):
        return self.client.post("/api/auth/signup", json={"name": name, "contact": contact, "password": password})

    def verify(self, contact, otp):
        return self.client.post("/api/auth/signup/verify", json={"contact": contact, "otp": otp})

    def expire_cooldown(self, contact):
        conn = sqlite3.connect(backend.DB_PATH)
        conn.execute("UPDATE pending_signups SET last_sent_at = last_sent_at - 100 WHERE contact = ?", (contact,))
        conn.commit()
        conn.close()


class Normalisation(unittest.TestCase):
    def test_cases(self):
        n = od.normalize_contact
        self.assertEqual(n("  Asha@Example.COM "), ("email", "asha@example.com"))
        self.assertEqual(n("98765 43210"), ("phone", "+919876543210"))
        self.assertEqual(n("+91 98765-43210"), ("phone", "+919876543210"))
        self.assertEqual(n("919876543210"), ("phone", "+919876543210"))
        self.assertEqual(n("0091 9876543210"), ("phone", "+919876543210"))
        self.assertEqual(n("+1 (415) 555-0100"), ("phone", "+14155550100"))
        for bad in ["", "abc", "12345", "1234567890", "a@b", "+0123456789", "+12", "98765 4321x"]:
            with self.assertRaises(od.ContactError, msg=bad):
                n(bad)

    def test_mask(self):
        self.assertEqual(od.mask_contact("email", "asha@example.com"), "a•••@example.com")
        self.assertTrue(od.mask_contact("phone", "+919876543210").endswith("210"))
        self.assertNotIn("9876", od.mask_contact("phone", "+919876543210"))


class Signup(Base):
    def test_email_flow(self):
        r = self.signup("Asha@Example.com")
        self.assertEqual(r.status_code, 200)
        body = r.get_json()
        self.assertEqual(body["channel"], "email")
        self.assertEqual(body["contact"], "asha@example.com")
        self.assertNotIn("dev_otp", body)
        self.assertNotIn("asha@example.com", body["message"])
        ch, contact, otp = self.sent[-1]
        self.assertEqual((ch, contact), ("email", "asha@example.com"))
        v = self.verify(body["contact"], otp)
        self.assertEqual(v.status_code, 201)
        user = v.get_json()["user"]
        self.assertEqual((user["email"], user["phone"]), ("asha@example.com", None))

    def test_phone_flow_and_ten_digit_default(self):
        r = self.signup("98765 43210")
        body = r.get_json()
        self.assertEqual((body["channel"], body["contact"]), ("phone", "+919876543210"))
        otp = self.sent[-1][2]
        v = self.verify("+91 98765 43210", otp)
        self.assertEqual(v.status_code, 201)
        user = v.get_json()["user"]
        self.assertEqual((user["email"], user["phone"]), (None, "+919876543210"))

    def test_otp_is_not_stored_in_plaintext(self):
        self.signup("asha@example.com")
        otp = self.sent[-1][2]
        conn = sqlite3.connect(backend.DB_PATH)
        row = conn.execute("SELECT * FROM pending_signups").fetchone()
        conn.close()
        self.assertNotIn(otp, [str(x) for x in row])
        self.assertEqual(len(row[4]), 64)

    def test_wrong_code_then_lockout(self):
        self.signup("asha@example.com")
        real = self.sent[-1][2]
        wrong = "000000" if real != "000000" else "111111"
        for _ in range(5):
            self.assertEqual(self.verify("asha@example.com", wrong).status_code, 401)
        r = self.verify("asha@example.com", real)
        self.assertEqual(r.status_code, 429)
        self.assertEqual(self.verify("asha@example.com", real).status_code, 404)

    def test_code_format_checked(self):
        self.signup("asha@example.com")
        self.assertEqual(self.verify("asha@example.com", "12ab56").status_code, 400)
        self.assertEqual(self.verify("asha@example.com", "").status_code, 400)

    def test_expiry(self):
        self.signup("asha@example.com")
        otp = self.sent[-1][2]
        conn = sqlite3.connect(backend.DB_PATH)
        conn.execute("UPDATE pending_signups SET otp_expires_at = ?", (time.time() - 1,))
        conn.commit()
        conn.close()
        self.assertEqual(self.verify("asha@example.com", otp).status_code, 410)

    def test_resend_cooldown_then_new_code_invalidates_old(self):
        self.signup("asha@example.com")
        first = self.sent[-1][2]
        r = self.client.post("/api/auth/signup/resend", json={"contact": "asha@example.com"})
        self.assertEqual(r.status_code, 429)
        self.expire_cooldown("asha@example.com")
        r = self.client.post("/api/auth/signup/resend", json={"contact": "asha@example.com"})
        self.assertEqual(r.status_code, 200)
        second = self.sent[-1][2]
        if first != second:
            self.assertEqual(self.verify("asha@example.com", first).status_code, 401)
        self.assertEqual(self.verify("asha@example.com", second).status_code, 201)

    def test_hourly_cap(self):
        self.signup("asha@example.com")
        for _ in range(4):
            self.expire_cooldown("asha@example.com")
            self.assertEqual(self.client.post("/api/auth/signup/resend", json={"contact": "asha@example.com"}).status_code, 200)
        self.expire_cooldown("asha@example.com")
        r = self.client.post("/api/auth/signup/resend", json={"contact": "asha@example.com"})
        self.assertEqual(r.status_code, 429)
        self.assertIn("hour", r.get_json()["error"])

    def test_duplicates_per_channel(self):
        self.signup("asha@example.com")
        self.verify("asha@example.com", self.sent[-1][2])
        r = self.signup("asha@example.com")
        self.assertEqual(r.status_code, 409)
        self.signup("9876543210")
        self.verify("9876543210", self.sent[-1][2])
        self.assertEqual(self.signup("+91 98765 43210").status_code, 409)

    def test_validation(self):
        self.assertEqual(self.signup("asha@example.com", password="short").status_code, 400)
        self.assertEqual(self.signup("asha@example.com", name=" ").status_code, 400)
        self.assertEqual(self.signup("nonsense").status_code, 400)

    def test_legacy_email_key_still_works(self):
        r = self.client.post("/api/auth/signup", json={"name": "A", "email": "a@b.co", "password": "longenough"})
        self.assertEqual(r.status_code, 200)


class DeliveryModes(Base):
    def setUp(self):
        super().setUp()
        mock.patch.stopall()
        self.addCleanup(lambda: [os.environ.pop(k, None) for k in ["AUTH_DEV_MODE", "SMTP_HOST", "SMS_PROVIDER"]])

    def test_unconfigured_is_refused_and_never_leaks_code(self):
        for k in ["AUTH_DEV_MODE", "SMTP_HOST", "SMS_PROVIDER"]:
            os.environ.pop(k, None)
        for contact in ["asha@example.com", "9876543210"]:
            r = self.signup(contact)
            self.assertEqual(r.status_code, 503)
            self.assertNotIn("dev_otp", r.get_data(as_text=True))

    def test_dev_mode_returns_code(self):
        os.environ["AUTH_DEV_MODE"] = "1"
        r = self.signup("9876543210")
        body = r.get_json()
        self.assertEqual(r.status_code, 200)
        self.assertRegex(body["dev_otp"], r"^\d{6}$")
        self.assertEqual(self.verify(body["contact"], body["dev_otp"]).status_code, 201)

    def test_delivery_failure_is_generic(self):
        with mock.patch.object(od, "deliver", side_effect=od.DeliveryFailed("smtp password wrong: hunter2")):
            r = self.signup("asha@example.com")
        self.assertEqual(r.status_code, 502)
        self.assertNotIn("hunter2", r.get_data(as_text=True))

    def test_health_reports_channels(self):
        os.environ["SMTP_HOST"] = "smtp.example.com"
        ch = self.client.get("/api/health").get_json()["otp_channels"]
        self.assertTrue(ch["email"])
        self.assertFalse(ch["phone"])


class SmsProviders(unittest.TestCase):
    def test_twilio_request_shape(self):
        env = {"SMS_PROVIDER": "twilio", "TWILIO_ACCOUNT_SID": "ACxxx", "TWILIO_AUTH_TOKEN": "tok", "TWILIO_FROM": "+15005550006"}
        with mock.patch.dict(os.environ, env), mock.patch.object(od.requests, "post") as post:
            post.return_value.status_code = 201
            self.assertTrue(od.deliver("phone", "+919876543210", "123456"))
        args, kwargs = post.call_args
        self.assertEqual(args[0], "https://api.twilio.com/2010-04-01/Accounts/ACxxx/Messages.json")
        self.assertEqual(kwargs["auth"], ("ACxxx", "tok"))
        self.assertEqual((kwargs["data"]["To"], kwargs["data"]["From"]), ("+919876543210", "+15005550006"))
        self.assertIn("123456", kwargs["data"]["Body"])

    def test_twilio_error_becomes_delivery_failed(self):
        env = {"SMS_PROVIDER": "twilio", "TWILIO_ACCOUNT_SID": "ACxxx", "TWILIO_AUTH_TOKEN": "tok", "TWILIO_FROM": "+1"}
        with mock.patch.dict(os.environ, env), mock.patch.object(od.requests, "post") as post:
            post.return_value.status_code = 401
            with self.assertRaises(od.DeliveryFailed):
                od.deliver("phone", "+919876543210", "123456")

    def test_msg91_request_shape(self):
        env = {"SMS_PROVIDER": "msg91", "MSG91_AUTH_KEY": "key", "MSG91_TEMPLATE_ID": "tmpl"}
        with mock.patch.dict(os.environ, env), mock.patch.object(od.requests, "post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"type": "success"}
            self.assertTrue(od.deliver("phone", "+919876543210", "654321"))
        _, kwargs = post.call_args
        self.assertEqual(kwargs["params"]["mobile"], "919876543210")
        self.assertEqual(kwargs["params"]["otp"], "654321")
        self.assertEqual(kwargs["params"]["template_id"], "tmpl")

    def test_msg91_failure(self):
        env = {"SMS_PROVIDER": "msg91", "MSG91_AUTH_KEY": "key", "MSG91_TEMPLATE_ID": "tmpl"}
        with mock.patch.dict(os.environ, env), mock.patch.object(od.requests, "post") as post:
            post.return_value.status_code = 200
            post.return_value.json.return_value = {"type": "error"}
            with self.assertRaises(od.DeliveryFailed):
                od.deliver("phone", "+919876543210", "654321")

    def test_email_goes_through_smtp(self):
        env = {"SMTP_HOST": "smtp.example.com", "SMTP_PORT": "587", "SMTP_USER": "u", "SMTP_PASSWORD": "p"}
        with mock.patch.dict(os.environ, env), mock.patch.object(od.smtplib, "SMTP") as smtp:
            self.assertTrue(od.deliver("email", "asha@example.com", "123456"))
        server = smtp.return_value.__enter__.return_value
        server.starttls.assert_called_once()
        self.assertIn("123456", server.sendmail.call_args[0][2])


class SignIn(Base):
    def make_user(self, contact):
        self.signup(contact)
        self.expire_cooldown(od.normalize_contact(contact)[1])
        self.verify(contact, self.sent[-1][2])

    def test_sign_in_with_email_or_phone(self):
        self.make_user("asha@example.com")
        self.make_user("9876543210")
        r = self.client.post("/api/auth/signin", json={"contact": "ASHA@example.com", "password": "correct horse"})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.get_json()["token"])
        r = self.client.post("/api/auth/signin", json={"contact": "+91 98765 43210", "password": "correct horse"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["user"]["phone"], "+919876543210")

    def test_wrong_password_and_unknown_user_look_the_same(self):
        self.make_user("asha@example.com")
        a = self.client.post("/api/auth/signin", json={"contact": "asha@example.com", "password": "nope-nope"})
        b = self.client.post("/api/auth/signin", json={"contact": "ghost@example.com", "password": "nope-nope"})
        self.assertEqual((a.status_code, b.status_code), (401, 401))
        self.assertEqual(a.get_json(), b.get_json())

    def test_lockout_after_five_failures(self):
        self.make_user("asha@example.com")
        for _ in range(5):
            r = self.client.post("/api/auth/signin", json={"contact": "asha@example.com", "password": "bad-password"})
            self.assertEqual(r.status_code, 401)
        r = self.client.post("/api/auth/signin", json={"contact": "asha@example.com", "password": "correct horse"})
        self.assertEqual(r.status_code, 429)
        conn = sqlite3.connect(backend.DB_PATH)
        conn.execute("UPDATE login_attempts SET locked_until = ?", (time.time() - 1,))
        conn.commit()
        conn.close()
        r = self.client.post("/api/auth/signin", json={"contact": "asha@example.com", "password": "correct horse"})
        self.assertEqual(r.status_code, 200)

    def test_success_clears_failures(self):
        self.make_user("asha@example.com")
        for _ in range(3):
            self.client.post("/api/auth/signin", json={"contact": "asha@example.com", "password": "bad-password"})
        self.client.post("/api/auth/signin", json={"contact": "asha@example.com", "password": "correct horse"})
        conn = sqlite3.connect(backend.DB_PATH)
        left = conn.execute("SELECT COUNT(*) FROM login_attempts").fetchone()[0]
        conn.close()
        self.assertEqual(left, 0)


class Migration(unittest.TestCase):
    def test_old_schema_is_upgraded_and_users_kept(self):
        path = Path(TMP) / "old.db"
        conn = sqlite3.connect(path)
        conn.executescript(
            """
            CREATE TABLE users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE sessions (token TEXT PRIMARY KEY, user_id INTEGER NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id));
            CREATE TABLE pending_signups (email TEXT PRIMARY KEY, name TEXT NOT NULL, password_hash TEXT NOT NULL,
                otp_code TEXT NOT NULL, otp_expires_at REAL NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            INSERT INTO users (name, email, password_hash) VALUES ('Old User', 'old@example.com', 'hash');
            INSERT INTO sessions (token, user_id) VALUES ('tok', 1);
            INSERT INTO pending_signups VALUES ('p@example.com', 'P', 'h', '123456', 0, 0, NULL);
            """
        )
        conn.commit()
        conn.close()
        with mock.patch.object(backend, "DB_PATH", path):
            backend.init_db()
            backend.init_db()
            c = backend.get_db()
            cols = [r["name"] for r in c.execute("PRAGMA table_info(users)")]
            self.assertIn("phone", cols)
            row = c.execute("SELECT * FROM users").fetchone()
            self.assertEqual((row["name"], row["email"], row["phone"]), ("Old User", "old@example.com", None))
            self.assertEqual(c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0], 1)
            self.assertIn("contact", [r["name"] for r in c.execute("PRAGMA table_info(pending_signups)")])
            self.assertEqual(c.execute("SELECT COUNT(*) FROM pending_signups").fetchone()[0], 0)
            c.execute("INSERT INTO users (name, phone, password_hash) VALUES ('Ph', '+911234567890', 'h')")
            c.execute("INSERT INTO users (name, phone, password_hash) VALUES ('Ph2', '+911234567891', 'h')")
            c.commit()
            c.close()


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

                chilli = data_dir / "chilli.md"
                chilli.write_text("## Overview\n" + "Chilli guidance. " * 3, encoding="utf-8")
                self.assertEqual(backend.ingest_documents(collection), 2)
                self.assertIn("chilli-0", collection.records)

                tomato.unlink()
                self.assertEqual(backend.ingest_documents(collection), 1)
                self.assertEqual(list(collection.records), ["chilli-0"])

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

            document, metadata = collection.records[
                "disease-advice-corn-maize-common-rust"
            ]
            self.assertIn("Rust-colored leaf pustules", document)
            self.assertIn("Remove debris", document)
            self.assertIn("2 g per litre", document)
            self.assertIn("Wear protective clothing", document)
            self.assertIn("Early morning", document)
            self.assertIn("Corn Rust", document)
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
            backend.BASE_DIR.parent.parent
            / "AgroVision_Models"
            / "class_mappings"
        )

        for mapping_path in mappings_dir.glob("*_class_mapping.json"):
            mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
            for disease in mapping:
                with self.subTest(disease=disease):
                    self.assertIn(normalize(disease), advice_keys)
                    result = backend._curated_diagnosis_advice(
                        {"disease": disease}
                    )
                    self.assertIn("Recommended actions:", result["english"])
                    self.assertTrue(result["sources"])
                    matching_entry = next(
                        entry
                        for key, entry in advice.items()
                        if normalize(disease)
                        in {
                            normalize(alias)
                            for alias in (key, *entry.get("aliases", []))
                        }
                    )
                    if matching_entry.get("safety"):
                        self.assertIn("Safety:", result["english"])

    def test_curated_remedy_is_used_without_gemini(self):
        with (
            mock.patch.object(backend.student_service, "available", return_value=False),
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
        self.assertEqual(
            body["sources"], ["disease_advice.json"]
        )
        self.assertIn("Mancozeb 75% WP", body["english"])
        self.assertIn("2.5 g per litre", body["english"])
        generate_answer.assert_not_called()


if __name__ == "__main__":
    unittest.main()

import unittest
import tempfile
from pathlib import Path

from app.services import cloud_resource_service as cloud


class CloudResourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_data = cloud._DATA
        cloud._DATA = Path(self.temp.name) / "cloud_test.json"

    def tearDown(self):
        cloud._DATA = self.old_data
        self.temp.cleanup()

    def test_provider_catalog(self):
        self.assertEqual(cloud.list_providers()["count"], 6)
        self.assertEqual(cloud.list_providers("ai")["count"], 6)
        self.assertEqual(cloud.list_providers("anime")["count"], 5)
        self.assertEqual(cloud.list_providers("hosting")["count"], 5)

    def test_invalid_use_case(self):
        with self.assertRaises(ValueError):
            cloud.list_providers("invalid")

    def test_add_and_list_credit(self):
        item = cloud.add_credit("google-cloud", 100, "USD")
        result = cloud.list_credits()["credits"]
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], item["id"])
        self.assertEqual(result[0]["remaining"], 100)

    def test_usage_and_summary(self):
        cloud.set_budget_limit(10, "USD")
        cloud.set_budget_limit(500, "INR")
        cloud.record_usage("cloudflare", 10, "USD", "hosting")
        cloud.record_usage("oracle-cloud", 500, "INR", "compute")
        summary = cloud.get_summary()
        self.assertEqual(summary["usage_count"], 2)
        self.assertEqual(summary["usage_totals"]["USD"], 10)
        self.assertEqual(summary["usage_totals"]["INR"], 500)

    def test_currency_specific_budget(self):
        cloud.set_budget_limit(20, "USD")
        cloud.set_budget_limit(100, "INR")
        cloud.record_usage("aws", 15, "USD")
        cloud.record_usage("oracle-cloud", 80, "INR")
        with self.assertRaises(ValueError):
            cloud.record_usage("aws", 6, "USD")
        with self.assertRaises(ValueError):
            cloud.record_usage("oracle-cloud", 21, "INR")

    def test_budget_limit_rejects_invalid_values_without_changing_existing_limit(self):
        cloud.set_budget_limit(20, "USD")

        invalid_amounts = (True, False, -1, float("nan"), float("inf"), None, "invalid")
        for amount in invalid_amounts:
            with self.subTest(amount=amount), self.assertRaises(ValueError):
                cloud.set_budget_limit(amount, "USD")
            self.assertEqual(cloud.get_summary()["budget_limits"]["USD"], 20.0)

        invalid_currencies = (None, 123, True, "US$", "éUR")
        for currency in invalid_currencies:
            with self.subTest(currency=currency), self.assertRaises(ValueError):
                cloud.set_budget_limit(50, currency)
            self.assertEqual(cloud.get_summary()["budget_limits"]["USD"], 20.0)

    def test_concurrent_credit_additions_are_preserved(self):
        from concurrent.futures import ThreadPoolExecutor

        def add_one(_):
            return cloud.add_credit("aws", 10, "USD")

        with ThreadPoolExecutor(max_workers=20) as executor:
            created = list(executor.map(add_one, range(20)))

        saved = cloud.list_credits()["credits"]
        self.assertEqual(len(saved), 20)
        self.assertEqual(len({item["id"] for item in created}), 20)
        self.assertEqual(sum(item["remaining"] for item in saved), 200)

    def test_concurrent_usage_never_exceeds_budget(self):
        from concurrent.futures import ThreadPoolExecutor

        cloud.set_budget_limit(100, "USD")

        def attempt_usage(_):
            try:
                cloud.record_usage("aws", 10, "USD")
                return True
            except ValueError:
                return False

        with ThreadPoolExecutor(max_workers=20) as executor:
            results = list(executor.map(attempt_usage, range(20)))

        self.assertEqual(sum(results), 10)
        summary = cloud.get_summary()
        self.assertEqual(summary["usage_totals"]["USD"], 100)
        self.assertEqual(summary["uncovered_totals"]["USD"], 100)

    def test_zero_budget_blocks_uncovered_usage(self):
        cloud.set_budget_limit(0, "USD")
        with self.assertRaises(ValueError):
            cloud.record_usage("aws", 1000, "USD")
        self.assertEqual(cloud.get_summary()["usage_count"], 0)

    def test_zero_budget_allows_fully_credited_usage(self):
        cloud.set_budget_limit(0, "USD")
        cloud.add_credit("aws", 100, "USD")
        usage = cloud.record_usage("aws", 35, "USD")
        self.assertEqual(usage["credit_applied"], 35)
        self.assertEqual(usage["uncovered_amount"], 0)
        self.assertEqual(cloud.get_summary()["uncovered_totals"]["USD"], 0)

    def test_rejected_usage_does_not_consume_credits(self):
        cloud.set_budget_limit(0, "USD")
        cloud.add_credit("aws", 10, "USD")
        with self.assertRaises(ValueError):
            cloud.record_usage("aws", 20, "USD")
        self.assertEqual(cloud.list_credits()["credits"][0]["remaining"], 10)


    def test_usage_deducts_matching_credit(self):
        cloud.add_credit("aws", 100, "USD")
        cloud.record_usage("aws", 35, "USD")
        credits = cloud.list_credits()["credits"]
        self.assertEqual(credits[0]["remaining"], 65)
        self.assertEqual(credits[0]["expired"], False)

    def test_expired_credit_is_not_used(self):
        cloud.set_budget_limit(20, "USD")
        cloud.add_credit("aws", 100, "USD", "2000-01-01")
        usage = cloud.record_usage("aws", 20, "USD")
        credits = cloud.list_credits()["credits"]
        self.assertEqual(credits[0]["remaining"], 100)
        self.assertEqual(usage["credit_applied"], 0)
        self.assertEqual(usage["uncovered_amount"], 20)


    def test_invalid_provider_credit_rejected(self):
        with self.assertRaises(ValueError):
            cloud.add_credit("unknown-provider", 100, "USD")
        self.assertEqual(cloud.list_credits()["credits"], [])

    def test_invalid_provider_usage_rejected(self):
        with self.assertRaises(ValueError):
            cloud.record_usage("unknown-provider", 10, "USD")
        self.assertEqual(cloud.get_summary()["usage_count"], 0)


    def test_corrupt_json_is_rejected_without_overwrite(self):
        cloud._DATA.write_text("{broken json", encoding="utf-8")
        original = cloud._DATA.read_text(encoding="utf-8")
        with self.assertRaises(RuntimeError):
            cloud.list_credits()
        self.assertEqual(cloud._DATA.read_text(encoding="utf-8"), original)

    def test_invalid_saved_data_structures_are_rejected(self):
        invalid_data = [
            {"credits": {}, "usage": [], "budget_limits": {}},
            {"credits": [], "usage": {}, "budget_limits": {}},
            {"credits": [], "usage": [], "budget_limits": []},
            {"credits": ["invalid"], "usage": [], "budget_limits": {}},
            {"credits": [], "usage": ["invalid"], "budget_limits": {}},
        ]
        for data in invalid_data:
            with self.subTest(data=data):
                cloud._DATA.write_text(
                    __import__("json").dumps(data), encoding="utf-8"
                )
                with self.assertRaises(RuntimeError):
                    cloud.list_credits()

    def test_atomic_write_creates_valid_json_without_temp_files(self):
        cloud.set_budget_limit(25, "USD")
        import json
        saved = json.loads(cloud._DATA.read_text(encoding="utf-8"))
        self.assertEqual(saved["budget_limits"]["USD"], 25)
        self.assertEqual(list(cloud._DATA.parent.glob(cloud._DATA.name + ".*.tmp")), [])


    def test_atomic_write_failure_preserves_old_data_and_cleans_temp_file(self):
        import json
        from unittest.mock import patch

        cloud.set_budget_limit(25, "USD")
        original = cloud._DATA.read_bytes()
        replacement = {
            "credits": [],
            "usage": [],
            "budget_limits": {"USD": 99.0},
        }

        with patch.object(cloud.os, "replace", side_effect=OSError("simulated replace failure")):
            with self.assertRaises(OSError):
                cloud._write(replacement)

        self.assertEqual(cloud._DATA.read_bytes(), original)
        self.assertEqual(
            list(cloud._DATA.parent.glob(cloud._DATA.name + ".*.tmp")),
            [],
        )
        self.assertEqual(
            json.loads(cloud._DATA.read_text(encoding="utf-8"))["budget_limits"]["USD"],
            25.0,
        )

    def test_directory_fsync_failure_reports_uncertain_durability(self):
        import json
        from unittest.mock import patch

        cloud.set_budget_limit(25, "USD")
        replacement = {
            "credits": [],
            "usage": [],
            "budget_limits": {"USD": 99.0},
        }

        real_fsync = cloud.os.fsync
        calls = []

        def fail_directory_fsync(fd):
            calls.append(fd)
            if len(calls) == 2:
                raise OSError("simulated directory fsync failure")
            return real_fsync(fd)

        with patch.object(cloud.os, "fsync", side_effect=fail_directory_fsync):
            with self.assertRaisesRegex(OSError, "directory fsync failure"):
                cloud._write(replacement)

        self.assertEqual(len(calls), 2)
        saved = json.loads(cloud._DATA.read_text(encoding="utf-8"))
        self.assertEqual(saved["budget_limits"]["USD"], 99.0)
        self.assertEqual(
            list(cloud._DATA.parent.glob(cloud._DATA.name + ".*.tmp")),
            [],
        )

    def test_invalid_saved_record_fields_are_rejected(self):
        import json

        invalid_data = [
            {"credits": [{"id": "x", "provider": "unknown", "amount": 10, "currency": "USD", "remaining": 10}], "usage": [], "budget_limits": {}},
            {"credits": [{"id": "x", "provider": "aws", "amount": 10, "currency": "USD", "remaining": 11}], "usage": [], "budget_limits": {}},
            {"credits": [{"id": "x", "provider": "aws", "amount": 10, "currency": "USD", "remaining": 10, "expires_on": "2026-02-30"}], "usage": [], "budget_limits": {}},
            {"credits": [{"id": "x", "provider": "aws", "amount": float("nan"), "currency": "USD", "remaining": 10}], "usage": [], "budget_limits": {}},
            {"credits": [], "usage": [{"id": "u", "provider": "aws", "amount": 10, "currency": "USD", "credit_applied": 2, "uncovered_amount": 7}], "budget_limits": {}},
            {"credits": [], "usage": [{"id": "u", "provider": "unknown", "amount": 10, "currency": "USD"}], "budget_limits": {}},
            {"credits": [], "usage": [], "budget_limits": {"USD": -1}},
            {"credits": [], "usage": [], "budget_limits": {"USD": True}},
            {"credits": [{"provider": "aws", "amount": 10, "currency": "USD", "remaining": 10}], "usage": [], "budget_limits": {}},
        ]

        for data in invalid_data:
            with self.subTest(data=data):
                raw = json.dumps(data)
                cloud._DATA.write_text(raw, encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    cloud.list_credits()
                self.assertEqual(cloud._DATA.read_text(encoding="utf-8"), raw)



    def test_currency_rejects_invalid_types_and_non_ascii(self):
        for value in (None, 123, True, "US$", "éUR"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cloud._currency(value)
        self.assertEqual(cloud._currency("inr"), "INR")

    def test_amount_rejects_bool_and_non_finite_values(self):
        for value in (True, False, float("nan"), float("inf"),
                      float("-inf"), None, "invalid"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cloud._amount(value)
        self.assertEqual(cloud._amount(10), 10.0)
        self.assertEqual(cloud._amount(0, allow_zero=True), 0.0)

    def test_expiry_requires_strict_calendar_date(self):
        for value in ("2026-W50-1", "2026-2-01", "2026-02-30", "", 123):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cloud._validate_expiry(value)
        self.assertIsNone(cloud._validate_expiry(None))
        self.assertEqual(
            cloud._validate_expiry("2027-01-31"), "2027-01-31"
        )

    def test_saved_records_reject_duplicate_ids_and_invalid_text(self):
        import json

        invalid_data = [
            {
                "credits": [
                    {"id": "x", "provider": "aws", "amount": 10,
                     "currency": "USD", "remaining": 10},
                    {"id": "x", "provider": "aws", "amount": 5,
                     "currency": "USD", "remaining": 5},
                ],
                "usage": [],
                "budget_limits": {},
            },
            {
                "credits": [],
                "usage": [
                    {"id": "u", "provider": "aws", "amount": 10,
                     "currency": "USD"},
                    {"id": "u", "provider": "aws", "amount": 5,
                     "currency": "USD"},
                ],
                "budget_limits": {},
            },
            {
                "credits": [
                    {"id": "x", "provider": "aws", "amount": 10,
                     "currency": "USD", "remaining": 10, "notes": 123}
                ],
                "usage": [],
                "budget_limits": {},
            },
            {
                "credits": [],
                "usage": [
                    {"id": "u", "provider": "aws", "amount": 10,
                     "currency": "USD", "description": 123}
                ],
                "budget_limits": {},
            },
            {
                "credits": [
                    {"id": "x", "provider": "aws", "amount": 10,
                     "currency": "USD", "remaining": 10, "notes": "x" * 501}
                ],
                "usage": [],
                "budget_limits": {},
            },
            {
                "credits": [],
                "usage": [
                    {"id": "u", "provider": "aws", "amount": 10,
                     "currency": "USD", "description": "x" * 301}
                ],
                "budget_limits": {},
            },
            {
                "credits": [
                    {"id": "x", "provider": "aws", "amount": 10,
                     "currency": "USD", "remaining": 10,
                     "expires_on": "2026-W50-1"}
                ],
                "usage": [],
                "budget_limits": {},
            },
        ]

        for data in invalid_data:
            with self.subTest(data=data):
                raw = json.dumps(data)
                cloud._DATA.write_text(raw, encoding="utf-8")
                with self.assertRaises(RuntimeError):
                    cloud.list_credits()
                self.assertEqual(
                    cloud._DATA.read_text(encoding="utf-8"), raw
                )


    def test_credit_notes_validation(self):
        for value in (None, 123, "x" * 501):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError):
                cloud.add_credit("aws", 10, "USD", notes=value)
        item = cloud.add_credit("aws", 10, "USD", notes="valid note")
        self.assertEqual(item["notes"], "valid note")

    def test_usage_description_validation(self):
        for value in (None, 123, "x" * 301):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError):
                cloud.record_usage("aws", 10, "USD", description=value)
        cloud.set_budget_limit(10, "USD")
        item = cloud.record_usage(
            "aws", 10, "USD", description="valid description"
        )
        self.assertEqual(item["description"], "valid description")

if __name__ == "__main__":
    unittest.main(verbosity=2)

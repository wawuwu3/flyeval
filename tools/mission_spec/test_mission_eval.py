"""Contract boundaries and evaluation failure modes, independent of live services."""
import copy
import unittest
from build_benchmark import build
from mission_eval import evaluate, export_legacy, field, new_spec, policy, validate_spec, validate_cases


class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = build()

    def case(self, cid):
        return copy.deepcopy(next(c for c in self.cases if c["case_id"] == cid))

    def test_unit_equivalence_and_split_grouping(self):
        grams, kilograms = self.case("mass_g"), self.case("mass_kg")
        self.assertEqual(grams["gold"]["fields"]["mass_value_kg"]["value"], 1.25)
        self.assertEqual(grams["gold"]["fields"]["mass_value_kg"]["value"], kilograms["gold"]["fields"]["mass_value_kg"]["value"])
        kilograms["split"] = "test"
        self.assertTrue(any("split leakage" in e for e in validate_cases([grams, kilograms])))

    def test_missing_predictions_stay_in_denominator(self):
        cases = [self.case("photo_L2"), self.case("inspection_L2")]
        result = evaluate(cases, [{"case_id": cases[0]["case_id"], "prediction": cases[0]["gold"]}])
        self.assertEqual(result["overall"]["strict_pass_rate"], 0.5)
        self.assertEqual(result["missing_predictions"], 1)
        self.assertEqual(result["overall"]["field_total"], 20)

    def test_defaults_do_not_get_credit_as_user_constraints(self):
        case = self.case("photo_L2")
        prediction = copy.deepcopy(case["gold"])
        prediction["fields"]["mass_value_kg"] = field(3, "scenario default", "default", "pending")
        prediction["missing_fields"], prediction["unsupported_constraints"], prediction["decision"] = policy(prediction)
        report = evaluate([case], [{"case_id": case["case_id"], "prediction": prediction}])
        self.assertEqual(report["overall"]["field_accuracy"], 1)
        self.assertLess(report["overall"]["provenance_accuracy"], 1)
        self.assertEqual(report["overall"]["strict_pass_count"], 0)

    def test_distance_budget_and_mission_time_cannot_disappear_in_export(self):
        for cid in ("delivery_L3", "duration_mission", "battery_cells"):
            spec = self.case(cid)["gold"]
            spec["approved_revision"] = spec["revision"]
            with self.assertRaisesRegex(ValueError, "not ready"):
                export_legacy(spec)

    def test_approval_and_no_silent_clamping(self):
        spec = self.case("delivery_L2")["gold"]
        with self.assertRaisesRegex(ValueError, "not been approved"):
            export_legacy(spec)
        spec["approved_revision"] = 1
        payload = export_legacy(spec)
        self.assertEqual((payload["weight_sign"], payload["total_weight"], payload["hover_time"]), (1, 2, 30))
        for cid in ("selector_mass_range", "selector_time_range"):
            oversized = self.case(cid)["gold"]
            oversized["approved_revision"] = 1
            with self.assertRaises(ValueError):
                export_legacy(oversized)

    def test_new_task_cannot_inherit_and_updates_expire_approval(self):
        case = self.case("update_duration")
        spec = case["gold"]
        self.assertEqual(spec["approved_revision"], None)
        self.assertFalse(validate_spec(spec, case["context"]))
        with self.assertRaisesRegex(ValueError, "not been approved"):
            export_legacy(spec, case["context"])
        spec["approved_revision"] = 1
        self.assertTrue(validate_spec(spec, case["context"]))
        fresh = new_spec("fresh", "新的巡检任务", {"mass_value_kg": field(4, "history", "history", "confirmed")})
        self.assertTrue(validate_spec(fresh))

    def test_task_substitution_evidence_and_invalid_number(self):
        case = self.case("photo_L2")
        spec = copy.deepcopy(case["gold"])
        spec["source_text"] += "伪造的另一轮输入"
        report = evaluate([case], [{"case_id": case["case_id"], "prediction": spec}])
        self.assertEqual(report["overall"]["strict_pass_count"], 0)
        spec = copy.deepcopy(case["gold"])
        spec["fields"]["mass_value_kg"]["evidence"] = ["原文没有这段"]
        self.assertTrue(validate_spec(spec))
        spec["fields"]["mass_value_kg"]["value"] = float("nan")
        self.assertTrue(validate_spec(spec))

    def test_duplicate_predictions_are_rejected(self):
        case = self.case("photo_L2")
        row = {"case_id": case["case_id"], "prediction": case["gold"]}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            evaluate([case], [row, row])

    def test_hallucinated_user_fact_is_reported(self):
        case = self.case("mass_g")
        spec = copy.deepcopy(case["gold"])
        spec["fields"]["altitude_asl_m"] = field(100, spec["source_text"])
        spec["missing_fields"], spec["unsupported_constraints"], spec["decision"] = policy(spec)
        report = evaluate([case], [{"case_id": case["case_id"], "prediction": spec}])
        self.assertEqual(report["overall"]["unsupported_fact_count"], 1)
        self.assertEqual(report["overall"]["strict_pass_count"], 0)

    def test_custom_aero_preserves_exact_parameter(self):
        spec = self.case("custom_aero")["gold"]
        spec["approved_revision"] = 1
        self.assertEqual(export_legacy(spec)["aero_coef"], 2.65)

    def test_third_revision_uses_stored_snapshot_and_keeps_approval_expired(self):
        previous = self.case("update_duration")["gold"]
        previous["approved_revision"] = 2
        text = "其他不变，悬停时间改为31分钟。"
        inherited = {k: field(v["value"], "previous revision", "history", v["confirmation"])
                     for k, v in previous["fields"].items()}
        inherited["target_endurance_min"] = field(31, "31分钟")
        inherited["endurance_basis"] = field("hover", "悬停")
        spec = new_spec(previous["task_id"], text, inherited, operation="update", revision=3)
        self.assertFalse(validate_spec(spec, previous))
        with self.assertRaisesRegex(ValueError, "not been approved"):
            export_legacy(spec, previous)
        spec["approved_revision"] = 3
        self.assertEqual(export_legacy(spec, previous)["hover_time"], 31)


if __name__ == "__main__":
    unittest.main()

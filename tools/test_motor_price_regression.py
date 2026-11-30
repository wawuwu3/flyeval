"""Checks for parameter unit errors and model-group leakage."""
import unittest
import numpy as np
from train_motor_price_regression import features, model_group, split_groups


class MotorPriceRegressionTest(unittest.TestCase):
    def test_limit_units_not_mixed(self):
        x = features([dict(sign="A", Immax="45"), dict(sign="w", Immax="1000")])
        self.assertEqual(x.iloc[0].max_current_a, 45)
        self.assertTrue(np.isnan(x.iloc[0].max_power_w))
        self.assertEqual(x.iloc[1].max_power_w, 1000)
        self.assertTrue(np.isnan(x.iloc[1].max_current_a))

    def test_no_model_variant_leakage(self):
        rows = [dict(brand="T-MOTOR", type="AT2814 KV900"), dict(brand="T-MOTOR", type="AT2814 KV1000"),
                dict(brand="T-MOTOR", type="AT2814 V2 KV900")]
        self.assertEqual(model_group(rows[0]), model_group(rows[1]))
        self.assertNotEqual(model_group(rows[0]), model_group(rows[2]))
        groups = [model_group(rows[i % 3]) + str(i // 3) for i in range(150)]
        a, b = split_groups(groups)
        self.assertFalse(set(np.array(groups)[a]) & set(np.array(groups)[b]))
        self.assertEqual(len(a) + len(b), len(groups))

    def test_positive_cleaning_and_target_allowlist(self):
        x = features([dict(weight="0", KV="nan", IO="-1", price_cny="99", price_source_name="secret")])
        self.assertTrue(x[["weight", "KV", "IO"]].isna().all().all())
        self.assertFalse(any("price" in col or "source" in col for col in x.columns))


if __name__ == "__main__":
    unittest.main()

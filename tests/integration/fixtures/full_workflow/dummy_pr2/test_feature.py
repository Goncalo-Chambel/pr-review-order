import unittest
from .feature import feature_logic

class TestFeatureLogic(unittest.TestCase):
    def test_below_threshold(self):
        self.assertEqual(feature_logic(3), 16)
    def test_above_threshold(self):
        self.assertEqual(feature_logic(6), 34)

if __name__ == "__main__":
    unittest.main()

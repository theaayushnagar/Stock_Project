import os
import unittest
from unittest.mock import patch

import analyzer


class ApiKeyConfigurationTests(unittest.TestCase):
    def test_environment_key_takes_precedence(self):
        with patch.dict(os.environ, {"API_KEY": " env-key "}, clear=True):
            with patch.object(analyzer, "dotenv_values", return_value={"API_KEY": "file-key"}):
                self.assertEqual(analyzer.get_api_key(), "env-key")

    def test_dotenv_key_is_used_when_environment_key_is_missing(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(analyzer, "dotenv_values", return_value={"API_KEY": " file-key "}):
                self.assertEqual(analyzer.get_api_key(), "file-key")

    def test_key_is_read_again_for_each_call(self):
        with patch.dict(os.environ, {"API_KEY": "first"}, clear=True):
            self.assertEqual(analyzer.get_api_key(), "first")
            os.environ["API_KEY"] = "second"
            self.assertEqual(analyzer.get_api_key(), "second")

    def test_missing_key_returns_actionable_message(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch.object(analyzer, "dotenv_values", return_value={}):
                result = analyzer.Analyze().analyze_stock("AAPL")
        self.assertIn("Missing API_KEY", result)

    def test_empty_query_is_rejected(self):
        result = analyzer.Analyze().analyze_stock("   ")
        self.assertIn("Please enter a stock symbol", result)


if __name__ == "__main__":
    unittest.main()

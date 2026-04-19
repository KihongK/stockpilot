import unittest

from agents.base import LLMProvider


class LLMProviderNormalizationTests(unittest.TestCase):
    def test_openai_values_remain_supported(self) -> None:
        self.assertEqual(LLMProvider.normalize("openai"), LLMProvider.OPENAI)
        self.assertEqual(LLMProvider.normalize("codex"), LLMProvider.OPENAI)

    def test_local_values_remain_supported(self) -> None:
        self.assertEqual(LLMProvider.normalize("local"), LLMProvider.LOCAL)
        self.assertEqual(LLMProvider.normalize("openai_compatible"), LLMProvider.LOCAL)

    def test_legacy_vendor_values_are_not_reintroduced(self) -> None:
        self.assertIsNone(LLMProvider.normalize("claude"))
        self.assertIsNone(LLMProvider.normalize("anthropic"))
        self.assertIsNone(LLMProvider.normalize("vllm"))


if __name__ == "__main__":
    unittest.main()

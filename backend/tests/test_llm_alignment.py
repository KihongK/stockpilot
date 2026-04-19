import unittest
import importlib.util
from pathlib import Path
import sys


def load_llm_provider():
    base_path = Path(__file__).resolve().parents[1] / "agents" / "base.py"
    spec = importlib.util.spec_from_file_location("agents_base_for_test", base_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load base module from {base_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.LLMProvider


LLMProvider = load_llm_provider()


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

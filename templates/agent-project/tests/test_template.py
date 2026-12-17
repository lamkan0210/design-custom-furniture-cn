import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("validate_project", HERE / "scripts" / "validate_project.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TemplateValidation(unittest.TestCase):
    def test_template_validates(self):
        self.assertEqual(module.validate(HERE), [])

    def test_missing_skill_metadata_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in module.REQUIRED:
                path = root / rel
                if rel in ("skills", "scripts", "tests", "deliverables"):
                    path.mkdir(parents=True, exist_ok=True)
                elif rel.endswith(".md"):
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text("# placeholder", encoding="utf-8")
            skill = root / "skills" / "bad" / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: Bad Name\n---\n", encoding="utf-8")
            errors = module.validate(root)
            self.assertTrue(any("invalid or missing name" in e for e in errors))
            self.assertTrue(any("missing description" in e for e in errors))


if __name__ == "__main__":
    unittest.main()

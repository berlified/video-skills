"""Unit tests for scripts/skillkit.py (standard library only)."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import skillkit  # noqa: E402

VALID_FRONTMATTER = (
    "---\n"
    "name: {name}\n"
    "description: A short description of the skill.\n"
    "---\n"
)


def run_cli(*argv: str) -> tuple[int, str, str]:
    """Run skillkit.main(*argv) and capture stdout/stderr."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = skillkit.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def make_skill(
    root: Path,
    slug: str = "demo-skill",
    frontmatter: str | None = None,
    body: str = "Read `references/guide.md` before starting.\n",
    references: dict[str, str] | None = None,
) -> Path:
    """Create a skill folder under *root* for tests."""
    path = root / slug
    (path / "references").mkdir(parents=True)
    if frontmatter is None:
        frontmatter = VALID_FRONTMATTER.format(name=slug)
    if frontmatter:
        (path / "SKILL.md").write_text(frontmatter + "\n" + body, encoding="utf-8")
    else:
        (path / "SKILL.md").write_text(body, encoding="utf-8")
    if references is None:
        references = {"guide.md": "# Guide\n"}
    for name, content in references.items():
        (path / "references" / name).write_text(content, encoding="utf-8")
    return path


class FrontmatterTests(unittest.TestCase):
    def test_plain_and_quoted_values(self) -> None:
        meta, body = skillkit.parse_frontmatter(
            "---\n"
            "name: demo\n"
            'description: "Quoted: with colon"\n'
            "single: 'it''s fine'\n"
            "# a comment\n"
            "---\n"
            "Body text\n"
        )
        self.assertEqual(
            meta,
            {
                "name": "demo",
                "description": "Quoted: with colon",
                "single": "it's fine",
            },
        )
        self.assertEqual(body, "Body text\n")

    def test_block_scalars(self) -> None:
        meta, _ = skillkit.parse_frontmatter(
            "---\n"
            "literal: |\n"
            "  line one\n"
            "  line two\n"
            "folded: >-\n"
            "  first part\n"
            "  second part\n"
            "\n"
            "  new paragraph\n"
            "name: demo\n"
            "---\n"
        )
        self.assertEqual(meta["literal"], "line one\nline two\n")
        self.assertEqual(meta["folded"], "first part second part\nnew paragraph")
        self.assertEqual(meta["name"], "demo")

    def test_missing_frontmatter_raises(self) -> None:
        with self.assertRaises(skillkit.SkillError):
            skillkit.parse_frontmatter("# Just markdown\n")

    def test_unclosed_frontmatter_raises(self) -> None:
        with self.assertRaises(skillkit.SkillError):
            skillkit.parse_frontmatter("---\nname: demo\n")

    def test_unsupported_line_raises(self) -> None:
        with self.assertRaises(skillkit.SkillError):
            skillkit.parse_frontmatter("---\n- just a list item\n---\n")


class RepositorySkillsTests(unittest.TestCase):
    def test_three_skills_are_discovered(self) -> None:
        slugs = [skill.slug for skill in skillkit.discover_skills()]
        self.assertEqual(slugs, ["video-style-1", "video-style-2", "video-style-3"])

    def test_all_repository_skills_validate(self) -> None:
        for path in skillkit.find_skill_dirs():
            self.assertEqual(skillkit.validate_skill(path), [], msg=path.name)

    def test_skill_metadata(self) -> None:
        for skill in skillkit.discover_skills():
            self.assertEqual(skill.name, skill.slug)
            self.assertGreater(len(skill.description), 20)
            self.assertGreater(len(skill.body), 200)


class ValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_valid_skill_has_no_problems(self) -> None:
        path = make_skill(self.tmp)
        self.assertEqual(skillkit.validate_skill(path), [])

    def test_missing_description(self) -> None:
        path = make_skill(self.tmp, frontmatter="---\nname: demo-skill\n---\n")
        problems = skillkit.validate_skill(path)
        self.assertTrue(any("description" in p for p in problems))

    def test_name_must_match_folder(self) -> None:
        path = make_skill(
            self.tmp,
            frontmatter=VALID_FRONTMATTER.format(name="other-name"),
        )
        problems = skillkit.validate_skill(path)
        self.assertTrue(any("does not match folder" in p for p in problems))

    def test_invalid_name_characters(self) -> None:
        path = make_skill(
            self.tmp, slug="demo-skill",
            frontmatter=VALID_FRONTMATTER.format(name="Demo_Skill"),
        )
        problems = skillkit.validate_skill(path)
        self.assertTrue(any("lowercase letters" in p for p in problems))

    def test_missing_reference_file(self) -> None:
        path = make_skill(self.tmp, references={})
        problems = skillkit.validate_skill(path)
        self.assertTrue(any("missing file" in p for p in problems))

    def test_unreferenced_reference_file(self) -> None:
        path = make_skill(
            self.tmp, references={"guide.md": "# Guide\n", "extra.md": "# Extra\n"}
        )
        problems = skillkit.validate_skill(path)
        self.assertTrue(any("never mentioned" in p for p in problems))

    def test_missing_skill_md(self) -> None:
        path = self.tmp / "empty-skill"
        path.mkdir()
        problems = skillkit.validate_skill(path)
        self.assertTrue(problems)


class InstallTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.source = make_skill(self.tmp / "src", slug="demo-skill")
        self.skill = skillkit.load_skill(self.source)
        self.target = self.tmp / "installed"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_install_copies_skill_tree(self) -> None:
        outcome = skillkit.install_skill(self.skill, self.target)
        self.assertEqual(outcome, "installed")
        dest = self.target / "demo-skill"
        self.assertTrue((dest / "SKILL.md").is_file())
        self.assertTrue((dest / "references" / "guide.md").is_file())
        self.assertEqual(list(self.target.glob(".skillkit-*")), [])

    def test_existing_install_is_skipped_without_force(self) -> None:
        skillkit.install_skill(self.skill, self.target)
        (self.target / "demo-skill" / "local-note.txt").write_text("keep me")
        outcome = skillkit.install_skill(self.skill, self.target)
        self.assertEqual(outcome, "skipped")
        self.assertTrue((self.target / "demo-skill" / "local-note.txt").exists())

    def test_force_replaces_existing_install(self) -> None:
        skillkit.install_skill(self.skill, self.target)
        stale = self.target / "demo-skill" / "references" / "stale.md"
        stale.write_text("old")
        outcome = skillkit.install_skill(self.skill, self.target, force=True)
        self.assertEqual(outcome, "replaced")
        self.assertFalse(stale.exists())
        self.assertTrue((self.target / "demo-skill" / "SKILL.md").is_file())

    def test_dry_run_writes_nothing(self) -> None:
        outcome = skillkit.install_skill(self.skill, self.target, dry_run=True)
        self.assertEqual(outcome, "installed")
        self.assertFalse(self.target.exists())

    def test_dry_run_reports_replacement(self) -> None:
        skillkit.install_skill(self.skill, self.target)
        outcome = skillkit.install_skill(self.skill, self.target, force=True, dry_run=True)
        self.assertEqual(outcome, "replaced")


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_no_arguments_prints_help(self) -> None:
        code, out, _ = run_cli()
        self.assertEqual(code, 0)
        self.assertIn("usage: skillkit", out)

    def test_list_shows_all_skills(self) -> None:
        code, out, _ = run_cli("list")
        self.assertEqual(code, 0)
        for slug in ("video-style-1", "video-style-2", "video-style-3"):
            self.assertIn(slug, out)

    def test_info_shows_description_and_files(self) -> None:
        code, out, _ = run_cli("info", "video-style-1")
        self.assertEqual(code, 0)
        self.assertIn("references/reference-breakdown.md", out)
        self.assertIn("SKILL.md", out)

    def test_validate_passes(self) -> None:
        code, out, _ = run_cli("validate")
        self.assertEqual(code, 0)
        self.assertIn("All 3 skills are valid.", out)

    def test_unknown_skill_is_an_error(self) -> None:
        code, _, err = run_cli("info", "does-not-exist")
        self.assertEqual(code, 1)
        self.assertIn("unknown skill", err)

    def test_install_dry_run_creates_nothing(self) -> None:
        target = self.tmp / "skills"
        code, out, _ = run_cli("install", "--target", str(target), "--dry-run")
        self.assertEqual(code, 0)
        self.assertIn("would install", out)
        self.assertFalse(target.exists())

    def test_install_then_skip_then_force(self) -> None:
        target = self.tmp / "skills"
        code, out, _ = run_cli("install", "--target", str(target))
        self.assertEqual(code, 0)
        self.assertIn("3 installed", out)
        self.assertTrue((target / "video-style-1" / "SKILL.md").is_file())
        self.assertTrue((target / "video-style-3" / "references" / "shot-design.md").is_file())

        code, out, _ = run_cli("install", "video-style-2", "--target", str(target))
        self.assertEqual(code, 0)
        self.assertIn("skip", out)

        code, out, _ = run_cli(
            "install", "video-style-2", "--target", str(target), "--force"
        )
        self.assertEqual(code, 0)
        self.assertIn("1 replaced", out)


if __name__ == "__main__":
    unittest.main()

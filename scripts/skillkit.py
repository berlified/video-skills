#!/usr/bin/env python3
"""skillkit — list, validate, and install the Video Style Skills.

Zero-dependency helper CLI (Python 3.9+, standard library only).

Examples:
    python3 scripts/skillkit.py list
    python3 scripts/skillkit.py info video-style-1
    python3 scripts/skillkit.py validate
    python3 scripts/skillkit.py install
    python3 scripts/skillkit.py install video-style-2 --target ./skills --force
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import textwrap
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INSTALL_DIR = Path.home() / ".claude" / "skills"

# Claude Skill frontmatter constraints.
MAX_NAME_LENGTH = 64
MAX_DESCRIPTION_LENGTH = 1024
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REFERENCE_RE = re.compile(r"references/[A-Za-z0-9._/-]+\.md")
BLOCK_SCALARS = {"|", ">", "|-", ">-", "|+", ">+"}
IGNORE_PATTERNS = shutil.ignore_patterns(
    ".DS_Store", "Thumbs.db", "__pycache__", "*.pyc", ".git"
)


class SkillError(Exception):
    """Raised when a skill folder or SKILL.md cannot be read."""


@dataclass(frozen=True)
class Skill:
    """A single skill folder with parsed SKILL.md frontmatter."""

    slug: str
    path: Path
    meta: dict[str, str] = field(default_factory=dict)
    body: str = ""

    @property
    def name(self) -> str:
        return self.meta.get("name", "")

    @property
    def description(self) -> str:
        return self.meta.get("description", "")

    def files(self) -> list[Path]:
        """All regular files that belong to the skill, sorted by path."""
        ignored = {".DS_Store", "Thumbs.db"}
        return sorted(
            p
            for p in self.path.rglob("*")
            if p.is_file() and p.name not in ignored and "__pycache__" not in p.parts
        )


# ---------------------------------------------------------------------------
# Frontmatter parsing
# ---------------------------------------------------------------------------


def _unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value[1:-1]
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def _parse_frontmatter_block(block: str) -> dict[str, str]:
    """Parse the small YAML subset used by SKILL.md frontmatter.

    Supports ``key: value`` pairs, single/double-quoted values, comments,
    and literal/folded block scalars (``|``, ``>`` and their chomping forms).
    Nested mappings and lists are rejected with a clear error.
    """
    meta: dict[str, str] = {}
    lines = block.split("\n")
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line[0].isspace() or ":" not in line:
            raise SkillError(
                f"SKILL.md: unsupported frontmatter line {stripped!r} "
                "(expected 'key: value')"
            )
        key, _, raw_value = line.partition(":")
        key = key.strip()
        value = raw_value.strip()
        if not key:
            raise SkillError("SKILL.md: empty key in frontmatter")

        if value in BLOCK_SCALARS:
            style = value[0]
            chomp = value[1:] if len(value) > 1 else ""
            collected: list[str] = []
            while index < len(lines) and (
                not lines[index].strip() or lines[index][0].isspace()
            ):
                collected.append(lines[index].strip())
                index += 1
            while collected and not collected[-1]:
                collected.pop()
            if style == "|":
                text = "\n".join(collected)
            else:
                paragraphs: list[str] = []
                current: list[str] = []
                for item in collected:
                    if item:
                        current.append(item)
                    elif current:
                        paragraphs.append(" ".join(current))
                        current = []
                if current:
                    paragraphs.append(" ".join(current))
                text = "\n".join(paragraphs)
            if text and chomp != "-":
                text += "\n"
            meta[key] = text
        else:
            meta[key] = _unquote(value)
    return meta


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split a SKILL.md document into ``(metadata, body)``.

    Raises SkillError if the document does not start with a ``---`` fenced
    frontmatter block or if that block cannot be parsed.
    """
    normalized = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.split("\n")
    if not lines or lines[0].strip() != "---":
        raise SkillError("SKILL.md: missing YAML frontmatter delimited by '---'")
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            metadata = _parse_frontmatter_block("\n".join(lines[1:end]))
            body = "\n".join(lines[end + 1 :])
            return metadata, body
    raise SkillError("SKILL.md: missing closing '---' for frontmatter")


# ---------------------------------------------------------------------------
# Discovery and validation
# ---------------------------------------------------------------------------


def find_skill_dirs(root: Path = REPO_ROOT) -> list[Path]:
    """Return direct child folders of *root* that contain a SKILL.md."""
    return [
        child
        for child in sorted(root.iterdir(), key=lambda p: p.name)
        if not child.name.startswith(".")
        and child.is_dir()
        and (child / "SKILL.md").is_file()
    ]


def load_skill(path: Path) -> Skill:
    """Load a skill folder; raises SkillError if SKILL.md is unreadable."""
    skill_file = path / "SKILL.md"
    if not skill_file.is_file():
        raise SkillError("SKILL.md: file not found")
    try:
        text = skill_file.read_text(encoding="utf-8")
    except OSError as exc:
        raise SkillError(f"SKILL.md: cannot read file ({exc})") from exc
    metadata, body = parse_frontmatter(text)
    return Skill(slug=path.name, path=path, meta=metadata, body=body)


def discover_skills(root: Path = REPO_ROOT) -> list[Skill]:
    """Load every skill folder found under *root*, sorted by folder name."""
    skills: list[Skill] = []
    for path in find_skill_dirs(root):
        try:
            skills.append(load_skill(path))
        except SkillError as exc:
            raise SkillError(f"{path.name}: {exc}") from exc
    return skills


def select_skills(slugs: Sequence[str], root: Path = REPO_ROOT) -> list[Skill]:
    """Return the requested skills (all of them when *slugs* is empty)."""
    skills = discover_skills(root)
    if not slugs:
        return skills
    by_slug = {skill.slug: skill for skill in skills}
    unknown = [slug for slug in slugs if slug not in by_slug]
    if unknown:
        available = ", ".join(sorted(by_slug)) or "none"
        raise SkillError(
            f"unknown skill(s): {', '.join(unknown)} (available: {available})"
        )
    selected: list[Skill] = []
    for slug in slugs:
        if by_slug[slug] not in selected:
            selected.append(by_slug[slug])
    return selected


def _validate_references(skill: Skill) -> list[str]:
    problems: list[str] = []
    referenced: list[str] = []
    for match in REFERENCE_RE.finditer(skill.body):
        ref = match.group(0)
        if ref not in referenced:
            referenced.append(ref)

    root = skill.path.resolve()
    for ref in referenced:
        target = (skill.path / ref).resolve()
        try:
            target.relative_to(root)
        except ValueError:
            problems.append(f"reference points outside the skill folder: {ref}")
            continue
        if not target.is_file():
            problems.append(f"references a missing file: {ref}")

    refs_dir = skill.path / "references"
    if refs_dir.is_dir():
        for doc in sorted(refs_dir.rglob("*.md")):
            rel = doc.relative_to(skill.path).as_posix()
            if rel not in referenced:
                problems.append(
                    f"reference file is never mentioned in SKILL.md: {rel}"
                )
    return problems


def validate_skill(path: Path) -> list[str]:
    """Return a list of problems with the skill in *path* (empty means valid)."""
    problems: list[str] = []
    try:
        skill = load_skill(path)
    except SkillError as exc:
        return [str(exc)]

    name = skill.name.strip()
    if not name:
        problems.append("frontmatter is missing 'name'")
    else:
        if name != path.name:
            problems.append(
                f"frontmatter name {name!r} does not match folder name {path.name!r}"
            )
        if len(name) > MAX_NAME_LENGTH:
            problems.append(
                f"name is {len(name)} characters (limit {MAX_NAME_LENGTH})"
            )
        if not NAME_RE.match(name):
            problems.append(
                "name must contain only lowercase letters, digits, and single hyphens"
            )

    description = skill.description.strip()
    if not description:
        problems.append("frontmatter is missing 'description'")
    elif len(description) > MAX_DESCRIPTION_LENGTH:
        problems.append(
            f"description is {len(description)} characters "
            f"(limit {MAX_DESCRIPTION_LENGTH})"
        )

    if not skill.body.strip():
        problems.append("SKILL.md has no instructions after the frontmatter")

    problems.extend(_validate_references(skill))
    return problems


# ---------------------------------------------------------------------------
# Installation
# ---------------------------------------------------------------------------


def _exists(path: Path) -> bool:
    return path.exists() or path.is_symlink()


def install_skill(
    skill: Skill, target: Path, force: bool = False, dry_run: bool = False
) -> str:
    """Copy one skill into *target*.

    Returns ``"installed"``, ``"replaced"``, or ``"skipped"``. The copy is
    staged in a temporary folder inside *target* so a failed copy never leaves
    a half-written skill behind.
    """
    dest = target / skill.slug
    existed = _exists(dest)
    if existed and not force:
        return "skipped"
    if dry_run:
        return "replaced" if existed else "installed"

    target.mkdir(parents=True, exist_ok=True)
    staging_dir = Path(tempfile.mkdtemp(prefix=".skillkit-", dir=str(target)))
    try:
        staged = staging_dir / skill.slug
        shutil.copytree(skill.path, staged, ignore=IGNORE_PATTERNS)
        if existed:
            if dest.is_dir() and not dest.is_symlink():
                shutil.rmtree(dest)
            else:
                dest.unlink()
        shutil.move(str(staged), str(dest))
    finally:
        shutil.rmtree(staging_dir, ignore_errors=True)
    return "replaced" if existed else "installed"


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def _truncate(text: str, width: int) -> str:
    clean = " ".join(text.split())
    if len(clean) <= width:
        return clean
    return clean[: width - 1].rstrip() + "…"


def cmd_list(args: argparse.Namespace) -> int:
    skills = discover_skills()
    if not skills:
        print("No skills found.")
        return 0
    rows = [("SKILL", "FILES", "DESCRIPTION")]
    for skill in skills:
        rows.append(
            (skill.slug, str(len(skill.files())), _truncate(skill.description, 72))
        )
    widths = [max(len(row[i]) for row in rows) for i in range(3)]
    for row in rows:
        print(f"{row[0]:<{widths[0]}}  {row[1]:>{widths[1]}}  {row[2]}".rstrip())
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    skill = select_skills([args.skill])[0]
    print(f"{skill.slug}  ({skill.path})")
    print(f"Name: {skill.name}")
    print("Description:")
    print(textwrap.fill(" ".join(skill.description.split()), width=88,
                        initial_indent="  ", subsequent_indent="  "))
    print("Files:")
    for path in skill.files():
        rel = path.relative_to(skill.path).as_posix()
        try:
            line_count = len(path.read_text(encoding="utf-8").splitlines())
            detail = f"{line_count} lines"
        except (OSError, UnicodeDecodeError):
            detail = f"{path.stat().st_size} bytes"
        print(f"  {rel:<36} {detail}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    if args.skills:
        selected = select_skills(args.skills)
        paths = [skill.path for skill in selected]
    else:
        paths = find_skill_dirs()
    if not paths:
        print("No skills found.", file=sys.stderr)
        return 1

    failures = 0
    for path in paths:
        problems = validate_skill(path)
        if problems:
            failures += 1
            print(f"✗ {path.name}")
            for problem in problems:
                print(f"  - {problem}")
        else:
            print(f"✓ {path.name}")

    total = len(paths)
    if failures:
        noun = "skill has" if failures == 1 else "skills have"
        print(f"\n{failures} of {total} {noun} problems.")
        return 1
    print(f"\nAll {total} skills are valid.")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    skills = select_skills(args.skills)

    invalid = {s.slug: validate_skill(s.path) for s in skills}
    invalid = {slug: problems for slug, problems in invalid.items() if problems}
    if invalid:
        for slug, problems in invalid.items():
            print(f"✗ {slug}", file=sys.stderr)
            for problem in problems:
                print(f"  - {problem}", file=sys.stderr)
        print("error: refusing to install invalid skills", file=sys.stderr)
        return 1

    counts = {"installed": 0, "replaced": 0, "skipped": 0}
    for skill in skills:
        dest = target / skill.slug
        outcome = install_skill(skill, target, force=args.force, dry_run=args.dry_run)
        counts[outcome] += 1
        if outcome == "skipped":
            print(f"skip       {skill.slug} (already exists; use --force to replace)")
        elif args.dry_run:
            verb = "would replace" if outcome == "replaced" else "would install"
            print(f"{verb} {skill.slug} -> {dest}")
        else:
            print(f"{outcome:<10} {skill.slug} -> {dest}")

    if args.dry_run:
        print(
            f"\nDry run: {counts['installed']} to install, "
            f"{counts['replaced']} to replace, {counts['skipped']} skipped. "
            "Nothing was written."
        )
    else:
        print(
            f"\n{counts['installed']} installed, {counts['replaced']} replaced, "
            f"{counts['skipped']} skipped in {target}"
        )
        if counts["installed"] or counts["replaced"]:
            print("Restart Claude (or reload skills) to pick up the changes.")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="skillkit",
        description="List, validate, and install the Video Style Skills.",
        epilog=(
            "examples:\n"
            "  skillkit.py list\n"
            "  skillkit.py info video-style-1\n"
            "  skillkit.py validate\n"
            "  skillkit.py install\n"
            "  skillkit.py install video-style-2 --target ./skills --force"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")

    list_parser = subparsers.add_parser("list", help="show available skills")
    list_parser.set_defaults(handler=cmd_list)

    info_parser = subparsers.add_parser(
        "info", help="show details and files of one skill"
    )
    info_parser.add_argument("skill", help="skill folder name, e.g. video-style-1")
    info_parser.set_defaults(handler=cmd_info)

    validate_parser = subparsers.add_parser(
        "validate", help="check frontmatter and references of skills"
    )
    validate_parser.add_argument(
        "skills", nargs="*", help="skills to check (default: all)"
    )
    validate_parser.set_defaults(handler=cmd_validate)

    install_parser = subparsers.add_parser(
        "install", help="copy skills into a skills directory"
    )
    install_parser.add_argument(
        "skills", nargs="*", help="skills to install (default: all)"
    )
    install_parser.add_argument(
        "--target",
        default=str(DEFAULT_INSTALL_DIR),
        help=f"destination skills directory (default: {DEFAULT_INSTALL_DIR})",
    )
    install_parser.add_argument(
        "--force", action="store_true", help="replace skills that are already installed"
    )
    install_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="show what would happen without writing anything",
    )
    install_parser.set_defaults(handler=cmd_install)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        parser.print_help()
        return 0
    args = parser.parse_args(args_list)
    try:
        return args.handler(args)
    except SkillError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

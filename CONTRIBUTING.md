# Contributing to Video Style Skills

Thank you for wanting to improve these skills! This document outlines how to contribute effectively.

---

## 🐛 Reporting Issues

Before opening an issue, please check if it already exists.

### Bug Reports
Use the **Bug Report** template. Include:
- Which skill (`video-style-1`, `video-style-2`, `video-style-3`)
- What you expected vs. what happened
- Steps to reproduce
- Your toolchain (what apps/models you have available)

### Feature Requests
Use the **Feature Request** template. Describe:
- The new capability or improvement
- Why it's needed
- Which skill(s) it affects

### Skill Improvements
Use the **Skill Improvement** template for:
- Clarifications to existing instructions
- New beat types or shot patterns
- Better quality gates or workflows
- Additional reference observations

---

## 🔧 Development Setup

No build step required—the skills are Markdown instruction files. A zero-dependency Python 3.9+ helper CLI (`scripts/skillkit.py`) is included for validation, installation, and testing.

```bash
# Clone
git clone https://github.com/berlified/video-skills.git
cd video-skills

# Check that every skill's frontmatter and reference links are valid
python3 scripts/skillkit.py validate

# Run the helper CLI's unit tests
python3 -m unittest discover -s tests -v

# Install locally and invoke a skill in Claude
python3 scripts/skillkit.py install --force
```

---

## ✍️ Writing Guidelines

### For SKILL.md files
- Keep instructions **actionable and specific** — "Do X" not "Consider X"
- Use **imperative mood** — "Create a beat sheet" not "A beat sheet should be created"
- Reference the `references/` files explicitly
- Don't assume specific tools — say "inspect available tools and use what's installed"

### For reference-breakdown.md
- Document **observed facts only** from the reference video
- Don't infer narration or missing dialogue
- Use checklists for reproducibility

### For shot-design.md
- Provide **reusable grammar**, not shot-for-shot copies
- Include timing rules and anti-patterns
- Define asset continuity requirements

---

## 📝 Pull Request Process

1. **Fork** the repo and create a branch: `git checkout -b improve/style-1-typography`
2. **Make focused changes** — one concern per PR
3. **Update CHANGELOG.md** with a brief entry under `## Unreleased`
4. **Test locally** by invoking the skill in Claude
5. **Open PR** with a clear title and description

### PR Title Format
- `feat: add macro-cellular beat type to style-3`
- `fix: clarify caption safe-area in style-1`
- `docs: expand audio direction for style-2`
- `refactor: restructure shot-design tables`

---

## ✅ Quality Checklist

Before submitting, verify:
- [ ] No copyrighted assets or transcribed dialogue from references
- [ ] Instructions are toolchain-agnostic
- [ ] All three files in a skill stay consistent
- [ ] Markdown renders cleanly (no broken tables/links)
- [ ] CHANGLOG.md updated

---

## 💬 Questions?

Open a **Discussion** or **Issue** — happy to clarify anything before you start work.

---

## 📜 Code of Conduct

Be respectful, constructive, and inclusive. This project follows the [Contributor Covenant](https://www.contributor-covenant.org/version/2/1/code_of_conduct/).
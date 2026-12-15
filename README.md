# Video Style Skills for Claude

[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](scripts/skillkit.py)

A collection of three production-ready **Claude Skills** for creating vertical (9:16) explainer videos in distinct visual styles. Each skill captures the visual grammar, editing rhythm, and production-ready output format that make each style distinctive.

---

## 🎬 The Three Styles

| Skill | Style | Best For | Reference Duration |
|-------|-------|----------|-------------------|
| [`video-style-1`](video-style-1/) | **Illustrated Survival Story** | Preparedness, emergency planning, outdoor skills, narrative explainers | ~61 sec |
| [`video-style-2`](video-style-2/) | **Minimalist White Fitness** | Exercise demos, training programs, bodyweight workouts, form guides | ~99 sec |
| [`video-style-3`](video-style-3/) | **Cinematic Dark 3D Science** | Physiology, biology, health mechanisms, medical education | ~58 sec |

---

## 📁 Repository Structure

```
video-skills/
├── LICENSE
├── CONTRIBUTING.md
├── CHANGELOG.md
├── .gitignore
├── .github/
│   ├── ISSUE_TEMPLATE/
│   │   ├── bug_report.md
│   │   ├── feature_request.md
│   │   └── skill_improvement.md
│   └── PULL_REQUEST_TEMPLATE.md
├── assets/
│   └── videos.gif
├── scripts/
│   └── skillkit.py            # Helper CLI: list, validate, install
├── tests/
│   └── test_skillkit.py
├── video-style-1/
│   ├── SKILL.md
│   └── references/
│       ├── reference-breakdown.md
│       └── shot-design.md
├── video-style-2/
│   ├── SKILL.md
│   └── references/
│       ├── reference-breakdown.md
│       └── shot-design.md
└── video-style-3/
    ├── SKILL.md
    └── references/
        ├── reference-breakdown.md
        └── shot-design.md
```

---

## 🚀 Quick Install

### With the helper CLI

The repo ships with `skillkit`, a zero-dependency Python 3.9+ CLI that validates and installs the skills for you:

```bash
# Preview what would be installed (writes nothing)
python3 scripts/skillkit.py install --dry-run

# Install all three skills into ~/.claude/skills/
python3 scripts/skillkit.py install

# Install a single skill, or choose a custom destination
python3 scripts/skillkit.py install video-style-1 --target /path/to/skills

# Replace skills that are already installed
python3 scripts/skillkit.py install --force
```

Existing skill folders are left untouched unless you pass `--force`. Other commands:

| Command | What it does |
|---------|--------------|
| `python3 scripts/skillkit.py list` | Show all skills with a short description |
| `python3 scripts/skillkit.py info video-style-1` | Show one skill's metadata and files |
| `python3 scripts/skillkit.py validate` | Check frontmatter and `references/` links for every skill |
| `python3 scripts/skillkit.py install --help` | Show all install options |

### Manually (For Claude Code / Claude Desktop)

Copy the three skill folders into your Claude skills directory:

```bash
# macOS / Linux
cp -r video-style-1 video-style-2 video-style-3 ~/.claude/skills/

# Windows (PowerShell)
Copy-Item video-style-1, video-style-2, video-style-3 -Destination $env:USERPROFILE\.claude\skills\ -Recurse
```

> **Note:** Keep each folder intact—the `references/` subfolder must stay alongside `SKILL.md` for the skill to work correctly.

### For Other Claude Environments

Place the folders wherever your environment expects skills (e.g., `.claude/skills/` in a project, or a global skills directory). Each `SKILL.md` contains the `name` and `description` fields that Claude uses for discovery.

---

## 💡 Usage

Invoke a skill by name in your conversation with Claude:

```
> Use the video-style-1 skill to create a 60-second vertical video about building a bug-out bag. Here's my script: [paste script]
```

Provide:
- **Script or brief** — what the video should say
- **Target duration** — approximate length (skills target ~60–100s)
- **Assets** (optional) — raw footage, images, audio, or references
- **Factual sources** — citations for any claims, stats, or safety info

The skill will guide Claude to:
1. Parse your script into visual beats
2. Design a storyboard matching the style's grammar
3. Specify assets, camera moves, typography, and audio
4. Produce a production-ready plan (and assets, if your toolchain supports it)

---

## 🛠 What These Skills Actually Do

> **Important:** A skill is an **instruction package**, not a rendering engine.

These skills direct Claude to *plan* and *specify* videos in each style. To actually produce the final video, Claude needs access to appropriate tools:

| Style | Required Toolchain |
|-------|-------------------|
| **Style 1** (Illustrated) | 2D/vector illustration (Figma, Illustrator, Procreate, or AI image gen), animation (After Effects, Rive, Lottie), FFmpeg for assembly |
| **Style 2** (White Fitness) | Vector/cartoon animation (same as above), simple rigging for exercise loops |
| **Style 3** (Cinematic 3D) | 3D DCC (Blender, Cinema 4D, Houdini, Maya), anatomical model libraries, GPU rendering |

The skills instruct Claude to **inspect available tools** and use what's installed. They don't assume any specific paid model or application is present.

---

## 📖 Skill Anatomy

Each skill contains three files:

| File | Purpose |
|------|---------|
| `SKILL.md` | Core instructions: visual identity, editing grammar, typography, motion, audio, production workflow, quality gates |
| `references/reference-breakdown.md` | Frame-level analysis of the reference video: palette, scene types, camera, narrative structure |
| `references/shot-design.md` | Reusable storyboard grammar: beat types, timing rules, asset continuity, anti-patterns |

**Read order:** `reference-breakdown.md` → `shot-design.md` → `SKILL.md` (or let Claude handle it automatically).

---

## 🤝 Contributing

We welcome improvements! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:
- Reporting issues with a skill's instructions
- Proposing new styles or refinements
- Submitting pull requests

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

> **Note:** These skills describe *visual languages* observed from reference videos. They do not include any copyrighted assets, footage, or audio from the references. All production assets must be created independently or licensed appropriately.

---

## 🙏 Acknowledgments

- Built for the [Claude Skills](https://github.com/anthropics/claude-skills) ecosystem
- Inspired by three distinct vertical-video reference styles
- Designed to be toolchain-agnostic and production-practical

---

**Made with ❤️ for creators who want consistent, style-aware video production.**

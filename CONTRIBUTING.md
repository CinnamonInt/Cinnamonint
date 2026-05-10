# Contributing to Cinnamonint

Thanks for your interest in contributing to Cinnamonint! This document explains what we're looking for, how to submit changes, and the rules your code needs to follow.

---

## What We Need

### Tokens — Especially Verbs

Cinnamonint is a sentence-reduction engine. The more **verbs** it can recognise and act on, the closer it gets to understanding natural language as action. We're specifically looking for verb tokens — words that *do things*.

Think along the lines of:
- **Transformation verbs** — `reverse`, `sort`, `shuffle`, `split`, `join`, `swap`, `trim`
- **Comparison verbs** — `compare`, `match`, `rank`, `contains`
- **Logic verbs** — `if`, `unless`, `while`, `repeat`, `choose`
- **I/O verbs** — `read`, `write`, `save`, `load`, `show`, `list`
- **Meta verbs** — `define`, `alias`, `explain`, `undo`, `chain`
- **System verbs** — `shutdown`, `restart`, `sleep`, `lock`, `status`

If you think a verb would make Cinnamonint smarter and more capable, propose it.

### Easter Eggs

We love easter eggs. Hidden aliases, secret commands, pop culture references — all welcome. For example, mapping `vatican cameos` as an alias for `shutdown` (if you know, you know). If your easter egg is clever and doesn't break anything, it's in.

### A Logo

Cinnamonint needs a logo. Requirements:

1. **Must reference cinnamon** — sticks, bark, swirls, the colour, the spice. Something that actually connects to the name
2. **Must not look like urANUS** 🪐 — and yes, we're looking at you, every major AI company. We've all seen the logos. The concentric circles. The radial pinches. The "abstract" swirls that somehow all converge on the same unfortunate shape. If your logo could be mistaken for urANUS, please reconsider your artistic choices
3. Vector format preferred (SVG). PNG fallback at 512×512 minimum

If you're a designer (or just someone with taste and an opinion), we'd love to see what you come up with. Open an issue with the `logo` label and attach your design.

---

## Before You Start

1. **Read `AGENTS.md`** at the project root — it contains hard constraints, coding standards, and project structure. Your PR will be reviewed against these rules
2. **Open an issue first** for non-trivial features. Describe what you want to add and why. This saves everyone time if the feature doesn't fit the project's direction
3. **Check existing tokens** in `tokens/` to understand the handler pattern before writing your own

---

## How to Contribute

### Fork → Branch → PR

```bash
# Fork the repo on GitHub, then:
git clone https://github.com/<your-username>/cinnamonint.git
cd cinnamonint
git checkout -b feat/your-token-name
```

Make your changes, commit, push to your fork, and open a Pull Request against `master`.

### Adding a Token

The `learn` system handles most of the wiring, but if you're contributing directly:

1. **Handler** goes in `tokens/<category>/your_token.py`
2. **Test** goes in `tests/<category>/test_your_token.py`
3. Tests must use `pytest` and cover at minimum: basic usage, edge cases, and interaction with at least one other token
4. Run the full test suite before submitting: `python -m pytest tests/ -x -q`

Refer to `skills/learn.skills.md` for the handler template and conventions.

---

## Rules Your Code Must Follow

These are non-negotiable. PRs that violate them will be closed.

| Rule | Detail |
|------|--------|
| **stdlib + Rich only** | `rich` is the only external dependency. No `requests`, no `numpy`, nothing else |
| **Python ≥ 3.10** | `match`/`case` and modern typing are expected |
| **snake_case everywhere** | Variables, functions, classes, files, directories. No PascalCase, no camelCase |
| **No global mutable state** | Pass dependencies explicitly |
| **Handlers run in subprocess** | Never `exec()` or `eval()` handler code in the main process |
| **Schemas live with their module** | If you add a schema, it goes in the same `src/` subfolder as the code that uses it |
| **Tests mirror token categories** | `tokens/math/add.py` → `tests/math/test_add.py` |
| **No direct DB edits** | Use `src/registry/store.py` functions |
| **`src/seed.py` — read the note below** | Seeded tokens are the baseline. Modifying seed.py has specific rules |

---

## A Note on `src/seed.py`

If you're adding a token just for yourself, **don't touch `seed.py`**. The learn flow handles local token registration — your token gets registered in your local `registry.db` and works on your system without modifying seed.

But if you're contributing a token via PR that other users should have out of the box (e.g. a `create` token that creates a file — a legitimate, general-purpose verb), then **`seed.py` must be updated** to include it. Without a seed entry, other users who clone the repo won't have your token registered — it simply won't exist for them.

**In short:**
- Local-only token → don't touch `seed.py`, use the learn flow
- Token meant for everyone → add it to `seed.py` in your PR

---

## Commit Messages

- Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `test:`, `docs:`
- Keep the subject line under 72 characters
- Describe what the change does for Cinnamonint, not how it relates to your other projects
- AI co-author trailers are fine

---

## Review Process

1. You open a PR
2. I review the diff locally, run tests, and check against the rules above
3. I'll either merge, request changes, or close with an explanation
4. If changes are requested, push fixes to the same branch — the PR updates automatically

### AI Assistance Policy

This project was built with AI assistance (Claude). AI-assisted PRs are accepted and encouraged — but:

1. **You must manually review the code you submit.** AI-generated code that is clearly unreviewed (nonsensical variable names, dead code, hallucinated imports) will be rejected
2. If your PR introduces a new token, follow the handler structure defined in `skills/learn.skills.md`

### Review Turnaround

The maintainer is employed full-time. Pull requests are reviewed manually and with AI assistance, typically on **weekends only**. Please be patient — your contribution is appreciated.

---

## Questions?

Open an issue or start a discussion. Don't be shy — bad questions don't exist, only bad assumptions that never got checked.

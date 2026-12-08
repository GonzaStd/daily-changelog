# Daily Changelog

A small Git toolkit to track daily development and generate readable changelogs.

It includes two tools:

- **`daily_tags.py`** — creates daily Git tags automatically.
- **`cliff.toml`** — configures [git-cliff](https://git-cliff.org/) to generate your changelog.

## Requirements

- Git
- Python 3
- [git-cliff](https://git-cliff.org/) (version 2.14.2 or newer)

## Installation

Run the installer from inside the Git repository where you want to use the tools.

**Debian / GNU/Linux**

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/GonzaStd/daily-changelog/refs/heads/main/linux-setup.sh)"
```

**Windows PowerShell**

```powershell
irm https://raw.githubusercontent.com/GonzaStd/daily-changelog/refs/heads/main/windows-setup.ps1 | iex
```

The installer creates `.daily-changelog/`, downloads the scripts and configuration, and adds that directory to `.gitignore`.

## Daily tags

The tool uses Git history to create one tag for each day with commits.

- The first tag is `v0.0.0`.
- Daily tags increment the last number: `v0.0.1`, `v0.0.2`, and so on.
- Milestone tags use `v0.1.0`, `v0.2.0`, `v1.0.0`, etc.
- Only commits on the current branch's first-parent history are considered.
- Days without commits are skipped.
- The current day is left untagged.
- Tags are never pushed automatically.

Daily tags are generated when you create a new milestone tag. This lets the tool fill in the previous days without changing existing tags.

### Example

Preview the tags that would be created:

```bash
# GNU/Linux or Windows
python3 .daily-changelog/daily_tags.py
```

Example output:

```text
Daily tags to create:

v0.0.1 -> a1b2c3d
v0.0.2 -> e4f5a6b
v0.0.3 -> 7c8d9e0

Dry run: no tags were created.
Run with --apply to create them.
```

Create the tags:

```bash
python3 .daily-changelog/daily_tags.py --apply
```

By default, the script shows a preview of the changes. It only creates tags when you explicitly use `--apply`.

## Milestone tags

Create annotated tags for important project milestones. You can include release notes directly in the tag.

```bash
git tag -a v0.1.0 -m "First playable version"
```

For longer notes:

```bash
git tag -a v0.2.0 -F release-notes.md
```

Milestone tags mark the end of a development period. The next run of `daily_tags.py` can then generate the missing daily tags for that period.

## Generate the changelog

Run git-cliff with the included configuration:

```bash
git-cliff --config .daily-changelog/cliff.toml
```

This generates `CHANGELOG.md`.

Example output:

```markdown
# Changelog

## [0.1.0] - 2026-12-04

### Release notes

First playable version.

### Added

- Add player movement
- Add basic menu

### Fixed

- Fix collision detection
```

The release notes come from the annotated milestone tag. Commit entries are grouped by their message.

## A simple workflow

1. Work and commit as usual.
2. Create an annotated milestone tag when you reach an important point.
3. Preview daily tags and apply them.
4. Generate and review `CHANGELOG.md`.
5. Commit the changelog and push when you're ready.

```bash
git tag -a v0.1.0 -m "First playable version"
python3 .daily-changelog/daily_tags.py
python3 .daily-changelog/daily_tags.py --apply
git-cliff --config .daily-changelog/cliff.toml
```

## License

This project is licensed under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)**. See [LICENSE](LICENSE) for details.


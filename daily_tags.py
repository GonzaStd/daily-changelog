
#!/usr/bin/env python3

import argparse
import re
import subprocess
import sys

from collections import defaultdict
from datetime import date, datetime


VERSION_PATTERN = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


class GitError(Exception):
    pass


def git(*args, check=True):
    result = subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True
    )

    if check and result.returncode != 0:
        raise GitError(result.stderr.strip())

    return result.stdout.strip()


def get_repository():
    git("rev-parse", "--is-inside-work-tree")

    if git("rev-parse", "--is-shallow-repository") == "true":
        raise GitError("Shallow repositories are not supported.")

    branch = git("branch", "--show-current")

    if not branch:
        raise GitError("You must be on a branch, not in detached HEAD state.")

    return branch



def get_commits():
    output = git(
        "rev-list",
        "--first-parent",
        "--reverse",
        "HEAD"
    )

    if not output:
        raise GitError("The repository has no commits.")

    commits = {}

    for commit in output.splitlines():
        parents = git(
            "rev-list",
            "--parents",
            "-n", "1",
            commit
        ).split()[1:2]

        author_date = git(
            "show",
            "-s",
            "--format=%aI",
            commit
        )

        commit_date = datetime.fromisoformat(author_date).astimezone().date()

        commits[commit] = {
            "parents": parents,
            "date": commit_date
        }

    return commits



def get_tags():
    output = git(
        "for-each-ref",
        "--format=%(refname:strip=2)|%(objecttype)",
        "refs/tags"
    )

    tags = {}

    for line in output.splitlines():
        name, object_type = line.split("|", 1)

        if not VERSION_PATTERN.fullmatch(name):
            continue

        target = git("rev-parse", f"{name}^{{commit}}")

        tags[name] = {
            "type": object_type,
            "target": target,
            "version": tuple(map(int, VERSION_PATTERN.fullmatch(name).groups()))
        }

    return tags


def build_ancestors(commits):
    ancestors = {}

    for commit, info in commits.items():
        current = {commit}

        for parent in info["parents"]:
            if parent not in ancestors:
                raise GitError("Incomplete commit history detected.")

            current.update(ancestors[parent])

        ancestors[commit] = current

    return ancestors


def is_ancestor(first, second, ancestors):
    return first in ancestors[second]


def find_root(commits):
    roots = [
        commit
        for commit, info in commits.items()
        if not info["parents"]
    ]

    if len(roots) != 1:
        raise GitError("Multiple root commits detected.")

    return roots[0]




def find_manual_tags(tags, commits):
    manual = {}

    for name, info in tags.items():
        version = info["version"]

        # PATCH zero identifies manual version milestones.
        if version == (0, 0, 0):
            continue

        if version[2] != 0:
            continue

        if info["target"] not in commits:
            raise GitError(
                f"Manual tag {name} is outside the current branch history."
            )

        if info["target"] in manual:
            raise GitError(
                "Multiple manual version tags point to the same commit."
            )

        manual[info["target"]] = {
            "name": name,
            "version": version
        }

    return manual




def find_base(commit, manual, ancestors, root):
    candidates = [
        tag_commit
        for tag_commit in manual
        if is_ancestor(tag_commit, commit, ancestors)
    ]

    if not candidates:
        return root

    latest = [
        candidate
        for candidate in candidates
        if not any(
            candidate != other
            and is_ancestor(candidate, other, ancestors)
            for other in candidates
        )
    ]

    if len(latest) != 1:
        raise GitError("Ambiguous version history detected.")

    return latest[0]




def find_daily_targets(groups, ancestors):
    first_parent_history = git(
        "rev-list",
        "--first-parent",
        "--reverse",
        "HEAD"
    ).splitlines()

    targets = {}

    for key, commits in groups.items():
        targets[key] = commits[-1]

    return targets


def calculate_tags(commits, tags, manual, ancestors, root):
    groups = defaultdict(list)

    for commit, info in commits.items():
        base = find_base(commit, manual, ancestors, root)

        if commit == base:
            continue

        if commit in manual:
            continue

        groups[(base, info["date"])].append(commit)

    targets = find_daily_targets(groups, ancestors)

    today = date.today()
    expected = {}

    for base in set(key[0] for key in targets):
        if base == root:
            version = (0, 0, 0)
        else:
            version = manual[base]["version"]

        workdays = sorted(
            day
            for candidate_base, day in targets
            if candidate_base == base
        )

        patch = version[2]

        for workday in workdays:
            target = targets[(base, workday)]

            if workday >= today:
                continue

            closing_tags = [
                tag_commit
                for tag_commit in manual
                if tag_commit != base
                and is_ancestor(target, tag_commit, ancestors)
            ]

            if not closing_tags:
                continue

            if any(
                commits[tag_commit]["date"] == workday
                for tag_commit in closing_tags
            ):
                continue

            patch += 1

            name = f"v{version[0]}.{version[1]}.{patch}"

            if name in expected:
                raise GitError(f"Duplicate generated version: {name}")

            expected[name] = target

    return expected


def main():
    parser = argparse.ArgumentParser(
        description="Generate daily Git tags between manual version milestones."
    )

    parser.add_argument(
        "--apply",
        action="store_true",
        help="Actually create the missing tags."
    )

    args = parser.parse_args()

    try:
        branch = get_repository()
        commits = get_commits()
        tags = get_tags()

        ancestors = build_ancestors(commits)
        root = find_root(commits)

        manual = find_manual_tags(tags, commits)

        for first, first_info in manual.items():
            for second, second_info in manual.items():
                if first == second:
                    continue

                if is_ancestor(first, second, ancestors):
                    if second_info["version"] <= first_info["version"]:
                        raise GitError("Manual versions are not increasing.")

        initial_tag = tags.get("v0.0.0")

        if initial_tag:
            if initial_tag["type"] != "commit" or initial_tag["target"] != root:
                raise GitError("The existing v0.0.0 tag is invalid.")

        expected = calculate_tags(
            commits,
            tags,
            manual,
            ancestors,
            root
        )

        if not initial_tag:
            expected["v0.0.0"] = root

        for name, target in expected.items():
            if name in tags:
                existing = tags[name]

                if existing["type"] != "commit" or existing["target"] != target:
                    raise GitError(f"Existing tag {name} conflicts with the expected tag.")

                continue

        for name, info in tags.items():
            if info["version"][2] == 0:
                continue

            if info["target"] in commits and name not in expected:
                raise GitError(f"Unexpected automatic tag detected: {name}")

        missing = {
            name: target
            for name, target in expected.items()
            if name not in tags
        }

        print(f"Current branch: {branch}")
        print(f"Commits analyzed: {len(commits)}")
        print(f"New tags: {len(missing)}")

        if not missing:
            print("Everything is up to date.")
            return

        for name, target in sorted(
            missing.items(),
            key=lambda item: tuple(
                map(int, VERSION_PATTERN.fullmatch(item[0]).groups())
            )
        ):
            print(f"{name} -> {target[:12]}")

        if not args.apply:
            print("\nDry run. No tags were created.")
            print("Run again with --apply to create them.")
            return

        commands = ["start"]

        for name, target in missing.items():
            commands.append(f"create refs/tags/{name} {target}")

        commands.extend(["prepare", "commit"])

        subprocess.run(
            ["git", "update-ref", "--stdin"],
            input="\n".join(commands) + "\n",
            text=True,
            check=True
        )

        print("\nTags created successfully.")

    except (GitError, subprocess.CalledProcessError) as error:
        print(f"\nERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

# SPDX-License-Identifier: AGPL-3.0-or-later
"""The release workflow can only publish from a tag, holds no write access before that, and runs pinned actions."""

import re
from pathlib import Path

import yaml

workflow = yaml.safe_load((Path(__file__).resolve().parent.parent / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8"))
jobs = workflow["jobs"]
steps = [step for job in jobs.values() for step in job["steps"]]


def testOnlyATagPublishes():
    publishers = [name for name, job in jobs.items() if any("gh release" in step.get("run", "") for step in job["steps"])]
    assert publishers == ["publish"]
    assert jobs["publish"]["if"] == "github.event_name == 'push' && github.ref_type == 'tag'"
    assert jobs["publish"]["needs"] == "build"
    tagCheck = next(step for step in jobs["build"]["steps"] if "__version__" in step.get("run", ""))
    assert tagCheck["if"] == "github.ref_type == 'tag'" and "throw" in tagCheck["run"]


def testOnlyThePublishJobCanWrite():
    assert workflow["permissions"] == {"contents": "read"}
    assert [name for name, job in jobs.items() if "permissions" in job] == ["publish"]
    checkouts = [step for step in steps if step.get("uses", "").startswith("actions/checkout@")]
    assert checkouts and all(step["with"]["persist-credentials"] is False for step in checkouts)


def testEveryActionIsPinnedToACommit():
    used = [step["uses"] for step in steps if "uses" in step]
    assert used and all(re.fullmatch(r"actions/[a-z-]+@[0-9a-f]{40}", name) for name in used)


def testNoGitHubValueIsPastedIntoAScript():
    assert not [step["run"] for step in steps if "${{" in step.get("run", "")]

import json

import pytest

import find_outdated_modules as f

BOT = "bot@users.noreply.github.com"
NF_CORE = "https://github.com/nf-core/modules.git"
GMS = "https://github.com/genomic-medicine-sweden/nf-core-modules.git"

MODULES_JSON = json.dumps(
    {
        "repos": {
            NF_CORE: {
                "modules": {
                    "nf-core": {
                        "csvtk/concat": {"branch": "master", "git_sha": "old1"},
                        "csvtk/join": {"branch": "master", "git_sha": "old2"},
                        "untar": {"branch": "master", "git_sha": "same", "patch": "modules/nf-core/untar/untar.diff"},
                    }
                },
                "subworkflows": {"nf-core": {"utils_nfschema_plugin": {"branch": "master", "git_sha": "old3"}}},
            },
            GMS: {"modules": {"gms": {"foo/bar": {"branch": "main", "git_sha": "old4"}}}},
        }
    }
)


@pytest.mark.parametrize(
    "remote, slug",
    [
        ("https://github.com/nf-core/modules.git", "nf-core/modules"),
        ("https://github.com/nf-core/modules", "nf-core/modules"),
        ("git@github.com:genomic-medicine-sweden/nf-core-modules.git", "genomic-medicine-sweden/nf-core-modules"),
        ("https://gitlab.com/x/y.git", None),
    ],
)
def test_github_slug(remote, slug):
    assert f.github_slug(remote) == slug


def test_find_groups_all_repos():
    latest = {
        ("nf-core/modules", "modules/nf-core/csvtk/concat"): "new1",
        ("nf-core/modules", "modules/nf-core/csvtk/join"): "new2",
        ("nf-core/modules", "modules/nf-core/untar"): "same",
        ("nf-core/modules", "subworkflows/nf-core/utils_nfschema_plugin"): "new3",
        ("genomic-medicine-sweden/nf-core-modules", "modules/gms/foo/bar"): "new4",
    }
    calls = []

    def fake_latest(slug, path, branch):
        calls.append(branch)
        return latest[(slug, path)]

    groups = {g["group"]: g["components"] for g in f.find_groups(MODULES_JSON, latest=fake_latest)}
    assert set(groups) == {"csvtk", "swf-utils_nfschema_plugin", "gms-foo"}
    assert [c["name"] for c in groups["csvtk"]] == ["csvtk/concat", "csvtk/join"]
    gms = groups["gms-foo"][0]
    assert (gms["git_remote"], gms["branch"], gms["org"], gms["upstream"]) == (GMS, "main", "gms", "genomic-medicine-sweden/nf-core-modules")
    assert groups["swf-utils_nfschema_plugin"][0]["type"] == "subworkflow"
    assert "main" in calls


def group(new_sha="new"):
    return {"group": "csvtk", "components": [{"type": "module", "name": "csvtk/concat", "org": "nf-core", "git_remote": NF_CORE, "new_sha": new_sha}]}


def pr(mergeable="MERGEABLE"):
    return {"number": 1, "headRefName": "modules-update/csvtk", "mergeable": mergeable}


@pytest.mark.parametrize(
    "bot_only, pr_sha, mergeable, expected",
    [
        (True, "old", "MERGEABLE", (True, "newer upstream version")),
        (True, "new", "MERGEABLE", (False, "up to date")),
        (True, "new", "CONFLICTING", (True, "conflicts with the base branch")),
        (True, "new", "UNKNOWN", (False, "up to date")),
        (False, "old", "CONFLICTING", (False, "has commits or reviews from others")),
    ],
)
def test_open_pr_action(bot_only, pr_sha, mergeable, expected):
    shas = lambda repo, branch: {(NF_CORE, "modules", "nf-core", "csvtk/concat"): pr_sha}  # noqa: E731
    result = f.open_pr_action("o/r", group(), pr(mergeable), BOT, shas=shas, bot_only=lambda *_: bot_only)
    assert result == expected


def test_is_bot_only(monkeypatch):
    def commits(author, committer):
        return [[{"commit": {"author": {"email": author}, "committer": {"email": committer}}}]]

    monkeypatch.setattr(f, "gh_json", lambda *a: commits(BOT, BOT))
    assert f.is_bot_only("o/r", {"number": 1, "latestReviews": []}, BOT)
    # An amended commit keeps the bot as author but has a human committer
    monkeypatch.setattr(f, "gh_json", lambda *a: commits(BOT, "human@example.org"))
    assert not f.is_bot_only("o/r", {"number": 1, "latestReviews": []}, BOT)
    # A review counts as human involvement even without commits
    assert not f.is_bot_only("o/r", {"number": 1, "latestReviews": [{"state": "COMMENTED"}]}, BOT)


def test_open_prs_filters(monkeypatch):
    prs = [
        {"headRefName": "modules-update/csvtk", "baseRefName": "dev", "isCrossRepository": False},
        {"headRefName": "modules-update/fork", "baseRefName": "dev", "isCrossRepository": True},
        {"headRefName": "modules-update/main", "baseRefName": "main", "isCrossRepository": False},
        {"headRefName": "feature/x", "baseRefName": "dev", "isCrossRepository": False},
    ]
    monkeypatch.setattr(f, "gh_json", lambda *a: prs)
    assert set(f.open_prs("o/r", "dev", "modules-update/")) == {"csvtk"}

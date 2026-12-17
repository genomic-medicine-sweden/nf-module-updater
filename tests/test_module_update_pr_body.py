import json

import module_update_pr_body as b


def test_conda_versions_quoted_and_plain():
    text = 'dependencies:\n  - "bioconda::mitorsaw=0.2.14"\n  - bioconda::genmod=3.13.0\n  - \'conda-forge::tar=1.35\'\n  - pip\n'
    assert b.conda_versions(text) == {"mitorsaw": "0.2.14", "genmod": "3.13.0", "tar": "1.35"}


def test_interface_blocks_module():
    text = "process X {\n    input:\n    tuple val(meta), path(a)\n\n    output:\n    path 'b', emit: b\n\n    when:\n    true\n}\n"
    assert b.interface_blocks(text, "module") == ["tuple val(meta), path(a)", "output:", "path 'b', emit: b"]


def test_interface_blocks_subworkflow():
    text = "workflow W {\n    take:\n    ch_a\n\n    main:\n    X()\n\n    emit:\n    out = X.out\n}\n"
    assert b.interface_blocks(text, "subworkflow") == ["take:", "ch_a", "emit:", "out = X.out"]


def test_snapshot_classification(monkeypatch):
    old = {"t1": {"content": [{"GENMOD_SCORE": {"genmod": "3.12.0"}}, ["a.vcf:md5,1"]]},
           "t2": {"content": [["a.vcf:md5,1"]]},
           "t3": {"content": [1]}}
    new = {"t1": {"content": [{"GENMOD_SCORE": {"genmod": "3.13.0"}}, ["a.vcf:md5,1"]]},
           "t2": {"content": [["a.vcf:md5,2"]]},
           "t4": {"content": [1]}}
    monkeypatch.setattr(b, "old_text", lambda p: json.dumps(old))
    monkeypatch.setattr(b, "new_text", lambda p: json.dumps(new))
    assert b.snapshot_changes("x.snap") == {"t1": "versions only", "t2": "content", "t3": "removed", "t4": "added"}


def test_patch_status_uses_org():
    c = {"name": "samtools/merge", "org": "nf-core", "patch": "x.diff"}
    assert b.patch_status(c, "Failed to apply patch for module 'nf-core/samtools/merge'. You will") .startswith("❌")
    assert b.patch_status(c, "Module 'modules/nf-core/samtools/merge' patched successfully").startswith("✅")
    assert b.patch_status({**c, "patch": ""}, "") == ""


def components(upstream="nf-core/modules", org="nf-core"):
    return [{"type": "module", "name": "genmod/score", "org": org, "upstream": upstream,
             "old_sha": "a" * 40, "new_sha": "b" * 40, "patch": ""}]


def test_build_title_changelog_and_options(monkeypatch):
    env = {"modules/nf-core/genmod/score/environment.yml": ("  - bioconda::genmod=3.12.0\n", "  - bioconda::genmod=3.13.0\n")}
    monkeypatch.setattr(b, "old_text", lambda p: env.get(p, ("", ""))[0])
    monkeypatch.setattr(b, "new_text", lambda p: env.get(p, ("", ""))[1])
    title, changelog, body, draft = b.build("genmod", components(), [], {}, "", run_url="https://run", changelog=False, snapshots=False)
    assert title == "Update genmod modules to 3.13.0"
    assert changelog == "Updated nf-core `genmod` modules to 3.13.0"
    assert "genmod 3.12.0 → 3.13.0" in body
    assert "https://github.com/nf-core/modules/compare/" in body
    assert "[nf-module-updater](https://run)" in body
    assert "Snapshots were not regenerated" in body
    assert "CHANGELOG" not in body
    assert not draft


def test_build_other_module_repo(monkeypatch):
    monkeypatch.setattr(b, "old_text", lambda p: "")
    monkeypatch.setattr(b, "new_text", lambda p: "")
    title, changelog, body, _ = b.build("gms-genmod", components("genomic-medicine-sweden/nf-core-modules", "gms"), [], {}, "")
    assert title == "Update gms-genmod modules"
    assert changelog.startswith("Updated genomic-medicine-sweden/nf-core-modules `gms-genmod`")
    assert "https://github.com/genomic-medicine-sweden/nf-core-modules/compare/" in body
    assert "`modules/genmod/score`" in body


def test_failed_tests_make_draft(monkeypatch):
    monkeypatch.setattr(b, "old_text", lambda p: "")
    monkeypatch.setattr(b, "new_text", lambda p: "")
    monkeypatch.setattr(b, "snapshot_changes", lambda p: {})
    _, _, body, draft = b.build("genmod", components(), ["tests/a.nf.test"], {"tests/a.nf.test": "fail"}, "")
    assert draft
    assert "Fix failing tests: `tests/a.nf.test`" in body

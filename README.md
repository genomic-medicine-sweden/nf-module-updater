# nf-module-updater

A reusable GitHub Actions workflow that keeps the modules of an nf-core-style Nextflow pipeline up to date. It opens **one pull request per tool** for every outdated module or subworkflow in `modules.json`.

Each PR contains:

- **The update itself:** `nf-core modules update` for all outdated components of the tool, from any module repository listed in `modules.json`. Local patches are re-applied.
- **Container configs:** regenerated `conf/containers_*` (with nf-core tools ≥ 4.2).
- **Pre-commit fixes:** `prek` / pre-commit is run, if the pipeline has a config.
- **Regenerated snapshots:** the related nf-test tests are run with `--update-snapshot`, one job per test file. The bot uses `nf-test --related-tests --follow-dependencies` to pick the subworkflow tests and pipeline tests that include the updated modules.
- **A PR body** with:
  - the tool version bumps, and links comparing the old and new upstream commits
  - changes to module inputs and outputs
  - whether each patch was re-applied
  - snapshot changes per test (versions only, or content)
  - tests that still failed, in which case the PR is opened as a draft
- **A CHANGELOG.md line** with the PR number, in the existing heading and link style. It's skipped when the newest version section is already released.

It also manages its own PRs over time:

- **Refreshed:** a PR whose commits were all made by the bot, with no reviews, is rebuilt when upstream moves on or when it conflicts with the base branch.
- **Never touched:** a PR anyone else has committed to or reviewed. Newer updates for that tool wait until it's merged or closed.
- **Closed:** bot-only PRs for tools that are no longer outdated, for example because someone updated them by hand.

## Usage

1. Create a GitHub App, or a fine-grained token, with **Contents: write** and **Pull requests: write** on the pipeline repository. Store it as repository secrets. PRs and pushes made with the default `GITHUB_TOKEN` don't trigger CI, which is why the bot needs its own credential.
2. Copy [`examples/caller.yml`](examples/caller.yml) to `.github/workflows/update-modules.yml` in the pipeline, and adjust the repository name, branch and secrets. Pin `uses:` to a full commit SHA of a release, and set `updater-ref` to the same SHA. The secrets are passed to this code, and a tag can be moved.
3. To try it, run it by hand once with `only-tool` set to one outdated tool.

## Inputs

| Input                   | Default                         |                                                                                                                           |
| ----------------------- | ------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `base`                  | `dev`                           | Branch to update and open PRs against                                                                                     |
| `max-prs`               | `50`                            | PRs opened or refreshed per run; the rest are deferred to the next run                                                    |
| `only-tool`             |                                 | Only this group: `csvtk`, `swf-<subworkflow>`, or `<org>-<tool>` for modules from repositories other than nf-core/modules |
| `max-parallel`          | `2`                             | Tools updated at the same time                                                                                            |
| `branch-prefix`         | `modules-update/`               |                                                                                                                           |
| `label`                 | `module-update`                 |                                                                                                                           |
| `bot-name`, `bot-email` | `nf-module-updater`             | Commit identity. Keep it stable: the bot only refreshes or closes PRs whose commits all use this email                    |
| `changelog`             | `true`                          | Add a CHANGELOG line                                                                                                      |
| `changelog-section`     | `Changed`                       |                                                                                                                           |
| `update-snapshots`      | `true`                          | Skipped automatically without `nf-test.config`                                                                            |
| `nf-test-profile`       | `docker`                        |                                                                                                                           |
| `nextflow-version`      | from `manifest.nextflowVersion` |                                                                                                                           |
| `nf-core-version`       | from `.nf-core.yml`             |                                                                                                                           |
| `nf-test-version`       | `0.9.5`                         |                                                                                                                           |
| `updater-ref`           | `v1`                            | Must match the ref in `uses:` (the same commit SHA when pinned)                                                           |

Secrets: `app-id` and `app-private-key`, or `token`.

## Development

```bash
pytest                       # unit tests for scripts/
actionlint                   # workflow lint
python scripts/find_outdated_modules.py --dry-run --modules-json path/to/modules.json
```

`update-modules.yml` calls `update-tool.yml` at a pinned commit SHA, because a workflow can't reference its own commit. After a change to `update-tool.yml`, bump that SHA in a follow-up commit. Merge the change to `update-tool.yml` with a merge commit, or in its own PR, rather than squashing it together with the bump, so that the pinned commit stays on `main`. CI fails while the pinned `update-tool.yml` differs from the current one.

Releases: tag `vX.Y.Z` on the merge commit and move the `v1` tag.

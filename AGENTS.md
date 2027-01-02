# Agent guidance for ShadowBroker-C2

This file is the only agent guidance file. Do not duplicate it elsewhere.

## Branches and pull requests

- `main` is the fork's default and integration branch. `upstream-main` is a fast-forward-only mirror of BigBodyCobain/Shadowbroker `main` and is never committed to.
- Every change goes to this fork first. Open a pull request into the fork's `main`; do not commit straight to `main`.
- The owner runs the fork in production. A change is live once its fork PR merges and is deployed.
- Fork PR bodies use `Fixes #n` only when the PR fully resolves the issue, so merging closes it. A partial fix or a step toward an epic uses `Refs #n` and the issue gets a comment saying what remains.
- Commit messages use `Refs BigBodyCobain/Shadowbroker#n`, never `Fixes`.

## Fork to upstream flow

Every change follows the same steps. Nothing is opened on upstream by hand and nothing skips a step.

1. File a fork issue from the Fix or improvement form. Its Problem, Steps to reproduce, Expected behavior, Actual behavior and Upstream issue fields become the upstream PR description, so write them for upstream readers.
2. Open a fork PR into `main` using the PR template. The Summary and Test plan sections become the upstream PR's Fix and Test plan sections. The body carries `Fixes #n` for the fork issue.
3. Every `fix/*` branch is upstream-bound. Cut `fix/<slug>-upstream` from `upstream-main`; that clean branch is what upstream receives. If it merges into `main` without conflict, open the fork PR from it. If it conflicts because the fork already changed the same code, cut `fix/<slug>` from `main`, merge the clean branch into it, resolve there, and open the fork PR from `fix/<slug>`. The clean branch is never merged with `main`. The `upstream-clean` check fails a clean branch that contains fork-only commits or touches a path listed in `tooling/upstream/fork_paths.txt` (fork-only branding lives in `frontend/public/brand-fork/` and is listed there, so it can never reach upstream), a `fix/<slug>` that does not contain the clean branch head, and a `fix/*` branch with no clean sibling. The `Upstream PR` workflow runs the same check after the merge, reading the merged PR from the API: fork-only means present in the first parent of the merge commit (main just before the merge), and the clean branch is `<head>-upstream` when that exists, otherwise the head itself when it already ends in `-upstream` or `-upstream-<n>`.
4. Fork-only work does not use the `fix/` prefix: use `feature/`, `tooling/`, `docs/` or `chore/`. A fix that depends on fork-only code is fork-only until the dependency lands upstream, then it is recut from `upstream-main` as a `fix/` branch.
5. No fork PR edits the fork changes register, the work status table, `docs/fork-status.json` or `tooling/fork-changes/changes.json`. The Register workflow regenerates them on `main` and merges its own pull request.
6. All required checks pass, then the PR merges with a merge commit. Squash and rebase are disabled because the register relies on the branch head being an ancestor of `main`.
7. Never delete a clean `fix/*-upstream` branch while its upstream PR is open. The upstream PR is opened from it.
8. Merging a fork PR never starts an upstream submission. After the owner confirms the change works on the live deployment, the owner sets the card on Project 7 to Upstream Ready and does nothing else but approve; the `Upstream Start` workflow (below) starts the run. Starting `Upstream PR` by hand with `fork_pr` set to the merged fork PR number still works. After the already-submitted check, the guard job reads the Project 7 item of the fork PR or its linked issue through the API and fails the run unless its Status is Upstream Ready, which only the owner sets after confirming the change works live. The run waits at the `upstream` environment for the owner's approval, so every waiting run is one that is ready. The guard job records which fork PR a run is for as a completed neutral check run named `upstream-submission` on the fork PR's merge commit, with the run id in `external_id`; the Actions API does not expose dispatch inputs, and the run title carries nothing. Before opening anything it runs the same clean check against the clean branch as it stands at that moment, so commits pushed after the fork PR merged cannot go upstream unchecked. On approval it opens `SRF-Audio:<clean branch>` against `BigBodyCobain/Shadowbroker:main` with `maintainer_can_modify` false, and comments the upstream PR link on the fork issue. The Register workflow finds the upstream PR by its head branch and records it on its own schedule, in its single generated PR; no per-submission bookkeeping PR exists, because two of them edit the same generated lines and conflict.
9. If the Upstream PR run failed, start it again the same way. It is safe to repeat: an existing upstream PR for the branch is reused and the link comment is not duplicated. A `guard` job reads the upstream PR list from the API first; when the fork PR is already submitted, the run ends there without asking for approval. Do not use Re-run, which replays the old workflow file.

10. Upstream PR bodies disclose AI assistance. The workflow adds the disclosure line, so do not write one by hand in the fork PR.
11. When upstream merges, fast-forward `upstream-main` and merge `upstream-main` into `main`. `tooling/upstream/content_sync.py` compares by content, not history: it merges `upstream-main` into `main` with `tooling/upstream/content_synced.txt` as the base and fails while upstream changes are missing from `main`'s files. After a sync, set that file to the upstream commit just merged. Never record a clean branch built on a newer upstream commit than `upstream-main` into `main` with a merge that keeps `main`'s tree: it makes git treat those upstream commits as merged and a later sync drops them. The Register workflow picks the change up on its next run.

### Upstream Start

- `.github/workflows/upstream-start.yml` runs every 15 minutes (Projects v2 sends no events to workflows, so a schedule is the trigger; it runs in the repository where the Upstream PR workflow and its secrets live, instead of the status service, which would need a token that can start workflows) and on demand. `tooling/upstream/start_ready.py` reads every Project 7 card whose Status is Upstream Ready and starts `Upstream PR` for it with `fork_pr` set to the right number. The owner never types a PR number.
- The merged fork PR comes from GitHub's own closing relation (`closedByPullRequestsReferences`) for an issue card, or is the PR itself for a PR card. Nothing is parsed from text. An issue card and its PR card start one run.
- A card that maps to no merged PR, to several, to a PR whose branch is not `fix/*`, or whose clean branch is missing is an error: the job fails with an annotation naming the card and the reason, and nothing is started for it.
- Repeating is safe. A card is skipped when its upstream PR already exists, when a run for its merge commit is still active, and when a run already tried it and ended (a rejected or failed run is never started again by the schedule). A run that started in the last 10 minutes and has not yet recorded its `upstream-submission` check run holds back all starts for that tick.
- To retry a finished attempt, or to start one card now, run Actions, Upstream Start, Run workflow with `issue` set to the fork issue number. The card must still be Upstream Ready. The run still waits at the `upstream` environment for the owner's approval, and the guard job in `Upstream PR` still checks the Status itself.
- The job needs `STATUS_READ_TOKEN` to read Project 7 and the closing relations, and the workflow token's `actions: write` to start the run.

Opening a PR on a commit that already ran CI (for example reopening a PR under a new branch name) can leave the required checks at Expected, because `ci.yml` serializes on the commit SHA and the new run gets cancelled. Re-run the cancelled CI run from the Actions tab; do not push empty commits.

The workflow authenticates with a classic personal access token with only the `public_repo` scope, stored as the `UPSTREAM_PR_TOKEN` secret of the `upstream` environment. `GITHUB_TOKEN` cannot write outside the fork, a fine-grained token cannot write to repositories the owner does not own, and a GitHub App cannot be installed on upstream. Never use that token for anything else and never expose it to a workflow outside the `upstream` environment.

## Path-aware CI

- `tooling/ci/changed_paths.py` reads the files a pull request changes and maps them to job groups in `tooling/ci/paths.json`. Each workflow starts with a `changes` job and gates jobs with `if:`.
- Never use workflow-level `paths:` filters. A workflow that does not start leaves its required checks at Expected forever; a job skipped by `if:` reports as skipped and satisfies the ruleset.
- A changed workflow file listed under `workflow_jobs` in `paths.json` is compared job by job with its base version, ignoring the keys in `workflow_ignored_job_keys` (`runs-on`), and only the groups of jobs whose definition changed run. A changed trigger, a job missing from the map, a new file or a parse failure runs every group. The comparison needs PyYAML, installed hash-pinned from PyPI (the source `uv.lock` already uses) by `tooling/ci/requirements.txt` in each `changes` job, and the version matches the one in `uv.lock`. Add every new job of those workflows to the map.
- Pushes to `main` use the same rules on the files of the push. Docs-only and ignored-path pushes skip `ci.yml` and `docker-publish.yml` entirely with a `paths-ignore` list (kept in step with `docs` and `ignored` in `paths.json`), so Docker Publish and Fork Release never run for them. Tags and any change whose files cannot be determined run every job.
- On a push to `main`, an image is rebuilt only when its inputs changed since the commit recorded in the label of the last published `:latest` image (`tooling/ci/published-revision`), not since the previous push. A commit whose run was superseded therefore cannot be forgotten by the next one.
- On a push to `main`, the `tested` job of Docker Publish (`tooling/ci/tested_tree.py`) skips the `ci-gate` suites only when they provably already passed on this exact tree: the push is the merge commit of a pull request, a `ci.yml` run for the pull request head concluded success, and merging that head into the main commit the run started from (the run's recorded base, else the newest first-parent commits before the run began) gives a tree equal to the pushed commit's tree. Anything else, including any error, runs the suites. Images build either way.
- Docker Publish runs one at a time on `main` (`cancel-in-progress: false` keeps only the newest waiting run, which is safe because the next run compares against what was actually published). Every built image also gets an immutable `sha-<12>` tag. Fork Release pins from that tag, never from `:latest`; a component not rebuilt for the commit reuses the last published image, and a commit with no built image produces no release.
- Registry-facing steps have timeouts. A changed file that no rule claims runs the product jobs (frontend, backend, Windows), so an unknown path never skips a check.
- Always run on pull requests: `upstream-clean`, `Secret Scan`, `Detect changed paths`. Docs-only changes run only `docs` (codespell and Prettier on the changed Markdown files; `.github/README.md` is generated and `README.md` is upstream's file and not Prettier-formatted, so both are excluded from Prettier).
- Backend smoke tests read `.env.example`, `docker-compose*.yml` and `docs/mesh/`, so those paths are in the backend group. When a test starts reading another path outside its own directory, add that path to the group in `paths.json`.
- Image builds on pull requests run only when frontend or backend inputs change.
- Concurrency: GitHub keeps one running and one waiting run per group and cancels an older waiting run even with `cancel-in-progress: false`, which leaves a required check cancelled. So pull request runs of `ci.yml`, `tooling.yml` and `docker-publish.yml` group by pull request number and cancel the superseded run (a new commit makes the old one irrelevant). Two pull requests on one commit therefore never share a group. Pushes to `main` group by commit and never cancel; `docker-publish.yml` keeps its single `main` group because the next run rebuilds whatever was missed. A re-run (`run_attempt` above 1) gets its own group so re-running an old run can never cancel the current one.
- `ci-gate` (the called `ci.yml`) runs only for pushes and tags. On a pull request `ci.yml` already runs directly, and a second copy on the same commit doubled the work and shared its group.
- Test jobs gate with `!cancelled() && outputs.x != 'false'`, never `== 'true'`. If `changes` fails, its outputs are empty, the suites run, and a broken path detector cannot turn required checks into skipped, which the ruleset counts as passing.
- Pinned doc tooling lives in `tooling/ci/docs` (hash-locked); bump versions there.

## Repository variables

- Nothing that names a maintainer, an upstream repository or a runner is written into a workflow. Set these repository variables for the workflows to run: `UPSTREAM_REPO` (owner/name of the upstream repository), `BOARD_PROJECT` (number of the status Project), `STATUS_NAMESPACE` (Kubernetes namespace the status service reads).
- `RUNNER_QUICK`, `RUNNER_FULL` and `RUNNER_BUILD` choose the runner label for short jobs, regular jobs and image builds. Unset, every job runs on `ubuntu-24.04`.

## Self-hosted runners

- The maintainer's setting is `RUNNER_FULL=rainsong-shadowbroker`, `RUNNER_QUICK=rainsong-shadowbroker-quick` and `RUNNER_BUILD=rainsong-shadowbroker-build`. Jobs then run on the `rainsong-shadowbroker` scale set: ephemeral Linux x64 pods, no Docker daemon, no sudo, no access to private networks, at most six at once. Short jobs (change detection, secret scan, comment and upstream-clean checks, helm lint, docs check) run on `rainsong-shadowbroker-quick`, a separate pool with a warm runner, so they never queue behind the frontend and backend suites. Jobs that need Docker, Windows or arm64 are the exceptions and are listed in the pull request that moved CI.
- The runner image has no hosted toolset. Runtimes come from `actions/setup-python` and `actions/setup-node`; every other tool is a pinned, SHA256-checked download in `tooling/versions.env` installed by `tooling/bin/setup`, wired into jobs through `.github/actions/toolchain`. Never use `sudo` or `apt-get`.
- Only GitHub-owned actions are allowed by the repository's Actions policy. Do not add third-party actions; install the tool through `tooling/bin/setup` instead.
- Never use `pull_request_target` or `workflow_run` with a checkout of untrusted code.
- Runner configuration is fork-only and never reaches upstream. `tooling/upstream/fork_paths.txt` lists `.github/workflows/` and `.github/actions/`, so the `upstream-clean` check fails any upstream-bound clean branch whose diff against `upstream-main` touches a workflow or local action, whatever it contains. A fix that truly needs an upstream workflow change is a separate decision made by the owner, not a `fix/` branch.

## Image builds

- No workflow uses a `docker/*` action. Images build through `tooling/ci/image-build` with an explicit engine: Buildah on the `rainsong-shadowbroker-build` runner for amd64 on pushes to `main` and tags, and the Docker CLI on hosted runners for arm64 and for pull request builds, which never push. The arm64 build loads into the local Docker daemon and `skopeo copy` (preinstalled on the hosted image, same registry client library as Buildah) pushes it with retries; `buildx --push` failed repeatedly with `unknown blob` at the end of the upload.
- Each platform image is pushed as `sha-<12>-<arch>` and its digest is recorded. `tooling/ci/image-merge` creates the multi-platform index (`latest` and `sha-<12>` on `main`, the version and `major.minor` on version tags) and `tooling/ci/registry.py` reads and retags manifests over the registry HTTP API, so merge and release jobs need no container engine and run on `rainsong-shadowbroker`.
- Base images are pinned in the Dockerfiles by digest with their public reference (`public.ecr.aws/docker/library/...`, plus `mcr.microsoft.com/playwright` for the toolchain), so anyone can build them without access to the fork's mirror and Renovate keeps updating them there. Fork CI never builds from those files directly: `tooling/ci/mirrored-dockerfile` copies each pinned image into `ghcr.io/srf-audio/mirror/<source reference>` with `tooling/ci/mirror.py ensure`, then builds from a rewritten copy of the Dockerfile that only changes the registry prefix. This avoids anonymous pull limits on public ECR (HTTP 429 failed several builds).
- The mirror copies the whole multi-platform index, every platform manifest and every blob, each stored under the digest it has at the source, so a digest in a Dockerfile is the same content in both places for every architecture. `ensure` verifies by reading both registries' manifests and blob lists, never by comparing text, and fails the build on any difference. It runs before every build, so a Renovate digest bump is copied before the build that needs it and an image already mirrored costs only manifest reads. Only sources listed in `ALLOWED_SOURCES` in `mirror.py` can be mirrored, and `test_pins.py` keeps the Dockerfiles inside that list. Never add a mirror-specific reference to a Dockerfile, and never edit `renovate.json` to track the mirror.
- Mirror packages are created on the first push by the workflow token. A package the token cannot write (HTTP 403 from `ensure`) needs the repository added under the package's "Manage Actions access" with the Write role.
- The build runner is for trusted triggers only. Never point a `pull_request` job at `rainsong-shadowbroker-build`; pull request image builds use a hosted runner.
- `status-image-smoke` starts a container, so it stays on a hosted runner; the build runner has no container runtime to run one.

## Deploy

- A merge to `main` deploys itself. After Docker Publish or Status Image finishes on `main`, the Deploy Pins workflow runs `tooling/ci/deploy_pins.py`, which commits `sha-<12>@sha256:<digest>` for each rebuilt component straight to `main` of `SRF-Audio/utility-scripts` (`argocd/apps/apps/shadowbroker.yml` for frontend and backend, `k8s/shadowbroker_status/deployment.yml` for the status service). Argo CD syncs that repository, so the commit is the deploy and `git revert` of it is the rollback. Never open a pin pull request by hand.
- A component is pinned only when all of these hold: a Docker Publish run for that exact commit concluded success on `main` (its CI gate passed), the `sha-<12>` image for that commit exists in ghcr and its digest is read from the registry, GitHub's compare API says the commit is ahead of the one currently pinned, and that digest never appeared before in the history of the file. The last rule is what makes a revert stick: a reverted image is never pinned again, and nothing re-pins "latest" because nothing watches the registry. The next merge builds a new image and deploys it, so a revert holds until the next merge unless `DEPLOY_HOLD` is set.
- The repository variable `DEPLOY_HOLD` set to `true` stops every automatic deploy until it is removed. Run the workflow by hand with `source_sha` to deploy a specific commit on `main`.
- Writing to utility-scripts uses the `DEPLOY_SSH_KEY` secret of the `deploy` environment, the private half of a write deploy key on `SRF-Audio/utility-scripts` only. The environment accepts deployments from `main` only. The clone goes over `ssh.github.com:443` and trusts only the ed25519 host key GitHub publishes at `api.github.com/meta`, read over TLS at run time, so no key material is committed.
- One-time setup by the owner: create the environment `deploy` (Settings, Environments) and limit its deployment branches to `main`. Add the public half of an ed25519 key as a deploy key with write access on `SRF-Audio/utility-scripts`. Paste the private half from the password manager as the environment secret `DEPLOY_SSH_KEY` (Environment secrets, not a repository secret), or run `gh secret set DEPLOY_SSH_KEY --env deploy --repo SRF-Audio/ShadowBroker-C2` and paste it at the prompt. Never put the key in chat or in a file in the repository.
- Roll back by reverting the pin commit in `SRF-Audio/utility-scripts` (its message names the fork commit and run). To pause deploys, create the repository variable `DEPLOY_HOLD` with the value `true` (Settings, Secrets and variables, Actions, Variables) and delete it to resume.
- The workflow is fork-only like every workflow: it lives under `.github/workflows/`, which `tooling/upstream/fork_paths.txt` keeps off upstream-bound branches.
- Timings measured on 2026-12-28 from Docker Publish runs on `main`: a frontend-only change took 33 minutes from merge to image. The largest parts were waiting for a runner (up to 9 minutes before the first job, and a whole earlier run ahead in the single `main` queue another time), the frontend suite re-run on `main` (7 minutes), and the arm64 build waiting for the amd64 build because of `max-parallel: 1` (about 8 minutes).

## Generated privacy core wasm

- `frontend/src/mesh/privacyCoreWasm/` is build output from `privacy-core/` and is never committed. Build it with `npm run build:privacy-core-wasm` from `frontend/`. `build`, `dev:frontend` and `test:ci` fail with that instruction when it is missing.
- The build needs the Rust toolchain from `RUST_VERSION` in `tooling/versions.env` and the `wasm-bindgen-cli` version locked in `privacy-core/Cargo.lock`. The build script refuses any other `wasm-bindgen-cli`, because the generated JavaScript and the wasm must come from the same version. The lockfile is the only place that version is written.
- The frontend Docker image builds the wasm in its own stage, so its build context is the repository root (`-f frontend/Dockerfile .`) and `frontend/Dockerfile.dockerignore` whitelists what it may read. CI builds it before the frontend checks. `tooling/ci/test_pins.py` keeps the Rust version in both Dockerfiles equal to `RUST_VERSION`.
- The desktop shell export build runs `npm run build` and therefore needs the wasm built first.

## Comments

- No comments in any file type: Python, TypeScript, YAML, Dockerfiles, shell, Helm values. LLM-written comments are noise and rot by default.
- Functional pragmas are the only exception: shebangs, `noqa`, `type: ignore`, `eslint-disable` naming a rule, `@ts-expect-error`.
- Python docstrings are allowed on public API and non-obvious contracts. They state intent, never what the code does.
- A rationale that truly cannot live in code, a test name or a commit message belongs in this file as a standing principle.
- `tooling/hooks/no_added_comments.py` enforces this on added lines.

## Fixes

- Fix the root cause. Do not patch around an anti-pattern so that it passes.
- Prefer removing code over adding it, without losing behavior.
- Every fix carries a regression test that is shown failing without the fix and passing with it.
- Run the changed tests, eslint and prettier before pushing.

## Data lives in the backend

- No data originates in the frontend. Reference tables, name or type mappings, regex lists, thresholds, colors that encode meaning, URLs and other magic values belong in the backend and reach the frontend through the API. The frontend renders what it is given.
- Classification and normalization (which aircraft type is which, what a code means) happen once, in the backend. Never reimplement them in the browser, and never keep a second copy in both places.
- A frontend constant is acceptable only when it is purely presentational and carries no domain meaning, such as spacing or animation timing.
- When a fix would add a table or pattern list to the frontend, do not. Change the backend and the API, then consume the field. If a stopgap is unavoidable, label the PR as a stopgap and file an issue under #66 to remove it.
- Existing violations are tracked under #66. The example that set this rule is #150: a frontend `/E-?3/` pattern list mapped aircraft type codes to names and photos, and the match was too loose.

## Fork changes register

- `.github/README.md` lists every change that differs from upstream, each paired with the upstream version and commit it descends from, and a "Merged into upstream" section. The collapsible sections from `Features that differ from ShadowBroker` up to `## For everything else, go upstream` are generated, and so is the Roadmap above them. Never edit them by hand.
- The register is generated, never hand-written. The Register workflow runs on every push to `main`, twice an hour and on demand. It adds a manifest entry for every merged fork PR from GitHub facts: the PR title, the fork issues it closes through GitHub's own closing references, and the upstream PR opened from its branch. The kind is read from the closed issue's labels: `enhancement` is a feature, `bug` or `fix` is a fix, `tooling` is tooling. A PR whose issue has none of these shows as unclassified, so label the issue. PRs that only change `docs/` or `.md` files are ignored by path.
- The workflow opens one pull request from `docs/register-generated`, and the repository's auto-merge merges it when the required checks pass. Nobody edits that branch. `tooling/bin/fork-changes --check` fails if the README is stale or a merged PR is missing from the manifest.
- The collapsible `Work status` section is the status table rendered from GitHub state by the same code as the status page, limited to facts GitHub knows. `docs/fork-status.json` holds the same rows, and the status page shows a row as current when the committed row equals the live one.
- A change moves to "Merged into upstream" on its own once its head commit is an ancestor of `upstream-main`. Fast-forward `upstream-main` first. When upstream squash-merged it, the commit is never an ancestor, so set `merged_upstream` to `{"commit": "<sha on upstream-main>"}` and `upstream_pr` to the upstream PR number.
- The summary line, "This variant adds N changes, X of which are integrated upstream.", is computed. Never write it by hand.
- "Based on upstream" is the merge base of the change with `upstream-main`, with the `frontend/package.json` version at that commit. The README rebuilds against the current `upstream-main` tip each time, so run the script after every upstream sync.

## Project board sync

- The GitHub Project "ShadowBroker-C2 pipeline" (Project 7) is the status board. The status service runs `tooling/status/project_sync.py` every 5 minutes. It adds every fork issue, every fork PR that closes no issue and is open or merged except PRs opened by a bot, generated register PRs (head branches `docs/register-generated` and `bot/register-upstream-pr-*`) and PRs whose files are all on `tooling/upstream/fork_paths.txt` paths, every upstream PR the owner opened (merged ones too) and every open upstream issue the owner opened. It never removes items.
- It owns the `Status` single select, read from the Project's own option names, and a `Last synced` text field it creates. Options: Todo, Fork In Progress, Fork Check Live, Upstream Ready, Upstream Review, Upstream Needs Update, Done- Upstream Merged, Done- Fork Only, On Hold, Won't Do (names exactly as in the Project, including the hyphen and space). A missing option stops the run, names it in the Project description and writes nothing; options are never created, renamed or reordered.
- Derivation: closed as not planned is Won't Do; an upstream PR decides everything else (merged is Done- Upstream Merged, the maintainer's move is Upstream Review, ours is Upstream Needs Update, a draft whose fix is not confirmed live is Fork Check Live); otherwise an open fork PR is Fork In Progress, merged and running in the cluster is Fork Check Live, merged and not yet running is Fork In Progress, an open issue is Todo, an open upstream issue the owner filed is Upstream Review, and a closed issue with nothing to send is Done- Fork Only. An epic with sub-issues is Fork In Progress once any sub-issue has started. A merged PR with no issue is Done- Fork Only when every file is on a fork-only path; otherwise its files are compared by git blob with upstream main: all identical is Done- Upstream Merged, any different follows the merged-fork rule above, and an unreadable or truncated tree gives no status. When the cluster cannot be read, merged work is left unchanged.
- Hand-set On Hold, Done- Fork Only and Won't Do are never overwritten. Upstream Ready is set only by the owner and is kept until an upstream PR exists. A leftover Done- Upstream Merged, or a Todo the built-in Item added workflow gave an item whose state cannot be derived, is cleared and listed; the sync gives the same result with the built-in workflows on or off. Items without a status are listed in the dry-run output and counted in the Project description.
- The Project description shows `Synced <time>: n/m items, k without status. Left out ...` or `SYNC FAILED <time>: <reason>`, and a failed sync is also a banner on the status page.
- `STATUS_CONFIG` key `sync` is `write` or `dry`; absent means off. `python3 tooling/status/project_sync.py --dry-run` prints the plan as JSON, and the status service serves its latest plan at `/api/sync.json`.
- Writing needs a classic token with the `project` scope on the status service's GitHub token; sessions cannot write Projects.

## Parity engine

- `tooling/parity/engine.py` decides, from git alone, whether upstream holds each merged fork change. A change is the fork PR's own non-merge commits that are not in upstream history, restricted to app paths (not on `tooling/upstream/fork_paths.txt`) and replayed on their first parent into one net change. It is applied onto a target (upstream's tip, or the tip merged with an open upstream PR head) with `git merge-tree`; a merged tree equal to the target means the target contains the change. No lines, branch names or messages are compared.
- States, first match wins: fork only, merged upstream, open upstream (names the PR), merged with content changed (a merged upstream PR contains our commits or the same patch-id but the tip no longer holds the change), partially upstream, partly in an open upstream PR (the whole change does not apply, but some of its commits are in that PR and not already in upstream main), waiting (a native blocker, or it applies only once an open PR is merged in), ready to submit, needs a re-cut, unknown. Any failed input is unknown and never counts as covered.
- Results are cached by the change's merge commit and the target commits, so a changed upstream head or tip is retested and nothing goes stale. `python3 tooling/parity/run.py --repo . --input spec.json` prints one state per change from a JSON list of fork merge commits, the upstream tip and the open and merged upstream PR heads.
- Tests build throwaway git repositories for each divergence case: squash, rebase, rename, deletion, combined and partial PRs, rewrites, reverts, force pushes, stale bases, multi-commit PRs, missing objects.

## Roadmap register

- The Roadmap section of `.github/README.md` is generated by the Register workflow from GitHub's open issues and open pull requests (`tooling/status/roadmap_data.py` and `roadmap.py`). Never edit it by hand. Issues are grouped by label: `epic`, `bug`, `research`, `data-source`, `helm` or `tooling`, and everything else under features. To move an issue to another group, change its labels.

## Memory diagnostics

- When the backend grows toward its container limit, measure before changing code. `GET /api/debug/memory` (operator key) returns the container's memory split into anonymous and file pages, every process in the container with its resident size, the live data layers by estimated size, and the largest module-level and singleton containers by estimated size. `include_gc=true` adds object counts by type. `trim=true` calls `malloc_trim` and shows resident size before and after, which separates fragmentation from live objects.
- `POST /api/debug/memory/tracemalloc` with `{"action": "start"}` begins allocation tracing and `GET /api/debug/memory/tracemalloc` lists the source lines that grew since the start. Tracing roughly doubles Python memory use, so start it only on a pod with headroom and stop it afterwards.
- The scheduler logs one `memory_profile` line every 5 minutes with the container split, the top processes and the top containers. Plot those lines in Loki to read growth rate per structure.
- Sizes are sampled estimates (200 items per container, scaled by length), good for ranking, not for accounting.

## Static datasets

- Reference data that changes rarely (airports, navaids, operator codes, ports) is bundled in the backend image under `backend/data/datasets`, one JSON file per dataset, and described by `manifest.json`: source, pinned upstream commit, license, attribution, sha256 and record count. The backend loads them with `services/static_datasets.py`, which refuses a file whose hash or record count differs from the manifest. There is no runtime download and no fallback to an unpinned copy.
- To refresh or add a dataset, add a builder to `backend/scripts/refresh_static_dataset.py`, run it with `--ref <upstream commit>`, review the diff and commit the data file with the manifest. Running it without `--ref` must reproduce the committed file. Record the license in `DATA-ATTRIBUTION.md`.
- Data that must be live (positions, status) is not a static dataset and stays with the fetchers.

## Track kinematics

- `frontend/src/lib/trackKinematics.ts` is the one place for track geometry: projection by time, distance, bearing, closure rate and relative geometry. Velocity vectors, the measurement line, BRAA fields, bullseye readouts and hover call it; none of them reimplement the math.
- Internals are SI: metres, metres per second, seconds. Latitude, longitude and bearings are degrees, bearings true. Nautical miles, knots and any other display unit are converted only at the edge with the helpers in that file.
- A track with no finite positive speed or no finite heading has zero velocity.
- Velocity vectors come from `frontend/src/lib/velocityVector.ts`, which calls `projectPosition`. The vector time (1, 2 or 5 minutes, default 5) is a per-browser presentation choice in `frontend/src/lib/vectorTime.ts`. Vectors draw for the primary and secondary tracks only and never for a stationary track.

## Map rendering cost

- The map canvas is created without multisampling on the flat map (`frontend/src/components/map/canvasAttributes.ts`). Multisampling on a canvas that redraws thousands of icons roughly halves the frame rate; the globe keeps it for its 3D shapes. Canvas attributes cannot change after creation, so `Map` is keyed by projection and is rebuilt on a switch between flat and globe, keeping the camera, and the globe layer instances are recreated with it.
- Measure rendering changes before and after with the same mock data (thousands of flights, ships and satellites) and compare frame rate and main-thread time.

## Helm chart defaults

- Anything in `helm/chart` that is not proven on a running cluster ships off by default behind a value, so an upgrade cannot break a working install. Liveness probes and the frontend read-only root filesystem follow this rule.
- The backend memory limit is 6Gi because the backend has been seen above the 4Gi compose default with every feed enabled. Lower it only with measurements.
- Examples under `helm/examples` are linted by `tooling/lint/helm-lint` against the Argo CD schemas in `tooling/schemas`.
- The sync also owns two text fields, `Upstream run` and `Upstream run link`. For each active run of the `Upstream PR` workflow (waiting, in progress, queued or pending) it finds the `upstream-submission` check run whose `external_id` is that run id, on the merge commit of each merged `fix/*` PR whose branch has no upstream PR yet, and writes the run state (Waiting for approval, Running, Queued) and the run URL on the issue and fork PR items of that row. A run that finished, was rejected or was cancelled is no longer active, so its values are cleared; the run's own state is the source, never a status written by the workflow. Active runs with no check run yet are listed as `unmapped_runs` in the plan. If the run source cannot be read, the fields are left as they are.
- The sync records the status it writes in the text field `Synced status`. A card in Done- Fork Only or Won't Do whose `Synced status` equals its Status was put there by the sync and may move again (for example a reopened PR leaves Won't Do); an empty or different `Synced status` means Stephen set it and it never moves. On Hold is never moved and never set by the sync. A standalone fork PR that GitHub reports closed and not merged goes to Won't Do.
- `tooling/ci/chart-publish` packages the chart and pushes it to `ghcr.io/<owner>/charts/shadowbroker` as an OCI chart. The version is the chart version plus `-fork.<n>`, where `n` is the number of commits that changed `helm/chart`, so it comes from git history and needs a full clone. A push is skipped when the registry already holds that version. Pull requests only package it. The chart's default images stay upstream's.

# Changelog

All notable changes to Orkestra are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html)
(pre-1.0: minor versions may contain breaking changes, announced here).

## [Unreleased]

### Added
- **The launch film.** A 63-second film of what Orkestra does, drawn from a
  real `orkestra demo` run: the plan, a worktree per task, your gate, a
  review by a different agent and the bounded repair. It plays at the top of
  the README and on its
  [watch page](https://andyyaro.github.io/orkestra/film.html), with captions
  and a transcript. Its source is in [media/launch-film/](media/launch-film/);
  the MP4 is a release asset, not in git, and
  [film.yml](.github/workflows/film.yml) publishes the page to GitHub Pages.
  Ruff skips `media/`, where the film's build scripts are kept as they
  rendered it.

### Changed
- `verify.binding_check` now defaults to **true**. It was off because it cost
  two extra gate runs per run, which meant the one measure of evidence
  quality read `not_checked` for everybody, and the property the project is
  built on was never actually demonstrated in the field. A verdict depends on
  the gate and the environment rather than on the tree being judged (measured:
  identical across three trees of one repository, moving only when the
  environment moved), so it is now proved once per configuration, stored, and
  reused. Schema migration 4 adds `binding_proofs`.
- `orkestra doctor` reports a stored proof and never pays for a new one, so a
  diagnostic stays a diagnostic. `orkestra doctor --prove-gate` forces the
  full check, including whether the gate passes at all on a clean checkout.
- `orkestra report` gained an **Oversight** section: how many tasks the gate
  rejected, how many a reviewer sent back, and what share of verification
  results carry a binding proof. If neither ever catches anything, the second
  agent and the gate are agreeing with the first one at cost, and that should
  be visible rather than assumed.

### Fixed
- The import probe read the interpreter's whole stdout as a path, so any
  module that prints when imported (logging setup, banners, deprecation
  notices) was mistaken for a resolved path and a correct gate was reported
  UNBOUND. That blocked runs, which is the failure mode that gets a checker
  switched off. The probe now marks its own answer and ignores the noise.
- On Windows every agent crashed before doing anything, the demo's fake
  agents included. The subprocess allowlist dropped `SYSTEMROOT`, without
  which Winsock cannot initialise, so a Python child died importing
  `asyncio` with WinError 10106; vendor CLIs also lost `USERPROFILE` and
  `APPDATA`, where they keep their sign-in, and `orkestra doctor` reported
  that as "auth needed". On Windows only, the allowlist now also passes the
  variables a process needs to start and find the user's profile (paths and
  names, no credentials), matched case-insensitively as Windows does.
- `orkestra demo` pasted the interpreter's path into its config raw. A Windows
  path was read as TOML escapes, so the config did not load; and on any
  system, a virtualenv under a folder with a space in its name produced a
  gate for a program that does not exist. The path is now quoted for both
  parsers. 0.5.5 is not affected: its demo had no gate.

### Fixed
- The binding proof now reaches the verification record. The canary and the
  `binding` column shipped in separate changes and were never joined, so a
  run whose event said `gate binding BOUND` still wrote every row as
  `not_checked`. That gap emptied the point of both: an exit code is
  evidence about a tree only if the command read that tree, and the record
  is where that fact has to live. CANNOT-CHECK still records as
  `not_checked`, because unproved and proved-absent are different claims
  and neither is proof.
- `orkestra demo` ran with no `[verify]` commands at all while telling the
  user to watch for "a deterministic gate check after every task". One of
  its three tasks was verified by nothing; the other two only by
  plan-proposed `test -f <file>` checks, which cannot fail. It now ships a
  real gate that parses every Python file in the worktree, so the narration
  is true and every task is genuinely verified.
- The demo's fake agents wrote a literal backslash-n instead of a newline,
  so its showcase output was not valid Python. Nothing noticed, because the
  gate only checked that the file existed. `FAKE:write` now decodes `\n`,
  `\t` and `\\`, and the demo's files parse.
- `verifications.attempt_id` was always NULL: the column and the record
  plumbing existed, but the scheduler never passed an attempt id it had in
  scope. Retries are now distinguishable, which is what the column is for.
- The README claimed 472 tests, the collected count when it was written.
  A test now asserts the claim against what pytest actually collects, so it
  cannot drift again.

### Removed
- `GitRepo.is_dirty()`, dead code whose semantics were a trap: it counts
  untracked files as dirty, while every real guard uses `tracked_changes()`
  because untracked files are deliberately allowed to pass. Reaching for the
  obvious name would have reintroduced a fixed bug.
- `AdapterError` (never raised, caught, or exported), `GitRepo.commits_between`
  and `prepare.plan_summary`, all unreferenced.

## [0.5.5] - 2026-09-08

### Fixed
- `orkestra --version` reported `0.5.3` from a 0.5.4 install. The version
  lived in two places, `pyproject.toml` and `src/orkestra/__init__.py`, and
  the 0.5.4 release bumped only the first. The distribution metadata was
  correct, so nothing failed: `pip` and PyPI both said 0.5.4 while the CLI
  said 0.5.3.
  It is now derived from the installed package's metadata, so there is one
  source and it cannot drift. Three tests pin it, all of which fail against
  0.5.4.

## [0.5.4] - 2026-09-08

Two defects in the parts of Orkestra that decide whether work is real, both
found by running the system rather than reading it, and both reproduced
before being fixed.

The first: a `[verify]` gate could return green on a tree it never read. A
src-layout project installed editable puts an absolute path to the main
checkout on `sys.path` through a `.pth` file, so `pytest -q` run inside a
task worktree tests the main checkout. Replacing a worktree source file
with `raise RuntimeError` left the gate green and exiting 0. Bare
`pytest -q` was the command this project's own docs and every shipped
example prescribed.

The second: a macOS CI flake, seen three times and reported only as
`assert 2 == 0`, was a race between `git worktree add` and
`git worktree prune`.

### Fixed
- **Concurrent worktree administration.** `git worktree add` builds
  `.git/worktrees/<name>/` in steps and `git worktree prune` deletes any
  entry without a gitdir yet, so a prune landing inside another add's
  window killed it. Tasks run concurrently and pruned from three places,
  only one of which was serialized. Reproduced outside Orkestra at about
  2.5%.
- **A task can no longer be reported done over a commit that never
  landed.** A retry force-deleted the previous attempt's branch in order
  to recreate it, and that branch was the only thing holding the attempt's
  commit; an orphaned commit is indistinguishable from work never done,
  which is why every state-shaped assertion stayed green while a task's
  output vanished. Attempt branches are now moved aside rather than
  deleted, and the kernel asks Git whether any of them holds a commit that
  is not an ancestor of the integration tip before marking a task done.
- Command failures lead with the reason rather than the argv, and console
  truncation is marked. A worktree command's argv consumed the entire
  220-character event budget, so git's own error was always the first
  thing discarded.

### Added
- **Bound gates.** Orkestra now proves that your `[verify]` commands
  actually read the tree they are pointed at before treating their exit
  code as evidence about it. `orkestra.verify.binding` corrupts one
  tracked source file in a throwaway worktree and requires the gate's
  exit code to change; for Python it also asks the gate's own interpreter
  where the package is imported from and requires that path to sit inside
  the worktree. The verdict is BOUND, UNBOUND, or CANNOT-CHECK, and
  CANNOT-CHECK is never reported as a pass.
  The failure this closes was reproduced first: a src-layout project
  installed editable puts an absolute path to the main checkout on
  `sys.path` through a `.pth` file, so `pytest -q` run inside a task
  worktree tests the main checkout. Replacing a worktree source file with
  `raise RuntimeError` left the gate green.
- `orkestra doctor` gained the missing `[verify]` rows: every configured
  command is resolved on PATH, executed once in a fresh checkout of HEAD,
  and put through the binding canary - so an unresolvable, failing,
  vacuous or unbound gate is caught before any quota is spent.
- `verify.binding_check` (default `false`) runs the canary once per run,
  before the first agent is dispatched. An unbound gate is a config
  defect, classified and explained exactly as a `[verify]` command that
  cannot start already is.

### Changed
- Agents now launch with the same worktree-scoped `PYTHONPATH` their gate
  uses. An agent that ran the project's tests inside its own worktree
  previously got the unbound behaviour the gate is protected from: it
  could see green where the gate saw red, and could not reproduce its own
  rejection, which is the one thing a repair brief asks it to do.
- Verification commands now run with a worktree-scoped `PYTHONPATH` (the
  worktree's `src/` when there is one, its root otherwise, then any
  inherited value), so the common Python case is bound by construction.
  Never both: the root holds a project's top-level modules, and a project
  owning a `types.py` would shadow the standard library. `PYTHONPATH` was already
  in the subprocess environment allowlist; no policy change was needed.
- `orkestra init` no longer suggests bare `pytest -q` for a project
  without a `uv.lock`: it suggests `python3 -m pytest -q`, which puts the
  current directory first, after checking that interpreter really has
  pytest. The shipped examples and
  `docs/CONFIGURATION.md` now use `uv run pytest -q`, which re-resolves
  the environment per directory. `docs/CONFIGURATION.md` explains what an
  unbound gate is and how to avoid one.
- Verification results are now persisted as data, not only rendered into
  event prose. A new `verifications` table (schema migration 3) records
  one row per gate command that actually ran: the scope, the commit sha
  and the tree sha it ran against, the command and its argv, the
  resolved executable and version, a fingerprint of the environment, the
  exit code, the measured duration, a digest of the captured output, and
  a `binding` column. `duration_s` previously died in an f-string, so
  nothing about a verification could be queried, audited or compared
  afterwards.
- `Store.add_verifications()`, `Store.verifications_for_run()` and
  `Store.verification_summary()` read and write those rows.
- `binding` records whether anything ever proved the gate read the tree
  the row names, and `tree_clean` plus `dirty_digest` record whether the
  worktree had uncommitted changes when the gate ran, so a consumer can
  tell a tree sha that describes what ran from one that does not.
  Verification runs on every task while only a mutating task commits
  first, so a research or review task is always gated over a dirty tree.
- `env_fingerprint` is captured from the environment the gate actually
  ran in, carried on the outcome, rather than rebuilt afterwards. A
  rebuilt one agrees with reality only while nothing passes `env_extra`,
  and the worktree-scoped `PYTHONPATH` above passes one on every run.
- `attempt_id` distinguishes a retry's rows from the attempt before it.
- The version probe never executes a binary that resolves inside the tree
  under test, runs beside the executable rather than in the worktree, and
  reports nothing when the probe itself fails instead of storing an error
  message as a version. `argv_json` is redacted per element and trimmed
  by element, so a secret-shaped argument or a long command line can no
  longer leave a row whose argv does not parse.

## [0.5.3] - 2026-07-25

Hardening pass from the PR #6 (Provalume memory) adversarial review:
the commitments Orkestra's side owed.

### Added
- `orkestra accept` now leaves a durable event naming the merge commit.
  Accept is the only moment work becomes true of the *user's* branch -
  nothing reaches it until that merge, and it can be declined - so the
  event payload (`merge_sha`, `target_branch`, `integration_branch`,
  `run_accepted`) gives reports and memory systems a trustworthy anchor
  for "the user took this work".
- Mutating tasks' completion events carry the integration merge commit
  (`merge_sha` in the event data, short sha in the text), so per-task
  landings are attributable without reconstructing them from git.

### Changed
- Library API: `GitRepo.merge_no_ff()` and
  `WorkspaceManager.integrate()` return the merge commit sha (`str`, or
  `None` on conflict) instead of a bare boolean. Truthiness-based
  callers keep working.

### Security
- A failing verification gate's output replays verbatim into the next
  attempt's prompt as repair context. That text is
  attacker-influenceable, so it is now fenced between explicit
  `<<<BEGIN/END COMMAND OUTPUT>>>` markers and labeled as captured
  command output, not instructions; the brief's Follow-up context
  section states that nothing inside it overrides the task rules.

### Fixed
- `orkestra demo` no longer exits 1 without a diagnosis when the
  scripted run doesn't complete: it prints each task's state, open
  decisions, and the last error/warning events. Motivated by a
  CI-only flake (py3.12/macOS) whose single failing sample carried no
  usable evidence; the demo tests now surface that output too.

## [0.5.2] - 2026-07-25

Efficiency and honesty pass over the remaining fleet-#4 findings.

### Added
- `run_commands` per-agent config option: lets an agent run shell
  commands inside its own isolated worktree so it can self-check before
  handing work back (off by default - Orkestra runs your `[verify]`
  commands itself either way). For the Claude Code adapter this passes
  `--allowedTools Bash`.

### Fixed
- **Agents no longer waste turns asking for permission nobody can
  grant.** Headless agents cannot answer command-approval prompts, so
  the task brief now states plainly that they cannot run commands, must
  not ask, and that the orchestrator runs the acceptance commands for
  them and will hand back the exact failure output. (Fleet evidence: a
  large share of a $8.52 run was agents retrying denied Bash calls.)
- Planning is cheaper on small specs: a plan of two tasks or fewer gets
  one cross-challenge round instead of two, and says so.
- `orkestra status` no longer presents a dead or interrupted
  orchestrator as busy: it shows the time since the last event and warns
  when an active run has been idle, with the `orkestra resume` remedy.
  Start time is now local with a timezone marker.
- `orkestra status` attempt counts now match `orkestra report` (both use
  real attempt history rather than the budget counter a human "retry"
  resets).
- Test detection no longer claims to have "detected test culture" and
  pre-fills `pytest -q` in a stdlib-unittest project: it reads what the
  tests import, checks the tool exists, suggests
  `python3 -m unittest discover -q` where that fits, and suggests
  nothing when it cannot tell.
- Completion and review no longer imply universal review when some
  tasks had nothing to review; skipped reviews are counted and
  qualified, and plan-proposed checks that were dropped as unrunnable
  are surfaced instead of only appearing in the log.
- The end-of-run message says where the result actually is (held outside
  your branches until you accept).
- JSON reports carry a `usage_total` object matching the markdown totals
  row, and displayed costs are rounded consistently so rows add up.

## [0.5.1] - 2026-07-25

Hotfix for a critical regression introduced in 0.5.0, found by the
fourth fleet test (real agents). **0.5.0 users should upgrade
immediately**: in any repository whose `.gitignore` covers build
artifacts - including the `.gitignore` `orkestra init` itself writes -
every task failed to commit.

### Fixed
- **Critical**: `git add -A -- . :(exclude)__pycache__ …` (added in
  0.5.0 to keep build artifacts out of commits) makes git *fail* when
  those paths are ignored, so no task could stage its work. Staging now
  uses plain `git add -A` (which skips ignored files silently) and
  unstages artifacts afterwards - same protection, no failure mode.
- **Critical**: the offered `retry` could not resolve that block, and
  workspace re-creation deleted a branch its own worktree still held.
  Worktrees are now removed before their branch, with a fresh branch
  name as a last resort, so retry always makes progress.
- Work produced by a non-mutating task (research/plan/review) is no
  longer discarded silently: the files that will not be kept are named
  in a warning.
- The acceptance-entry validator no longer accepts prose that merely
  starts with a real binary ("python3 -m unittest …, run from the repo
  root, exits with code 0"); commas, sentence length and word count are
  rejected, so a plan sentence can never fail a task whose real gate
  passed.
- `orkestra logs --full` shows complete event text (0.5.0's captured
  verification output was truncated at 200 characters in every CLI
  rendering); log text is escaped so markup-like content survives.
- The blocked-task explanation no longer loses the word "[verify]".
- Report JSON documents that an attempt's `state` is the agent call's
  own outcome, not the task's verification result, and adds
  `agent_call_state` plus `field_notes` explaining usage coverage.

## [0.5.0] - 2026-07-25

Correction release driven by the third fleet test - the first run with
real multi-agent orchestration (report:
`docs/development/FLEET_TEST_REPORT_v0.4.5_REAL_AGENTS.md`). Real agents
exposed a verification pipeline that did not match the product's claims.

### Changed (breaking semantics)
- **Your `[verify]` commands are now always the authoritative gate.**
  Previously a plan-generated `acceptance` list *replaced* them. Now
  plan-proposed entries run only *in addition*, and only when they
  validate as runnable commands (plain argv, no shell/prose syntax,
  executable resolvable); invalid entries are dropped with a warning
  instead of being executed. Runs that relied on director-invented gates
  will now also run the project's own commands.
- `orkestra run` exits 3 when a run ends cancelled (was 0 in some paths).

### Fixed
- A `[verify]` command that cannot start is caught in pre-flight, before
  any agent is dispatched - no more infinite retry loops replaying full
  agent work against a deterministically broken gate. The blocked-task
  explanation now says retrying without fixing the config will fail
  identically, and names the real source of the command.
- Verification failures capture the failing command's stdout/stderr into
  the event log *and* into the repairing agent's fix context (previously
  neither the user nor the agent could see why work was rejected).
- `orkestra resume` recovers a run interrupted before planning finished
  by re-planning from the spec (previously errored "run has no tasks",
  contradicting README/FAQ/TROUBLESHOOTING).
- Usage accounting now covers director analysis, planning, plan
  challenges and capability probes, plus cache-read and cache-creation
  input tokens (new `usage_log.cached_input_tokens` column). Report gains
  a totals row, a cached-input column, 4-decimal costs, and a caveat that
  cost covers only agents that report it.
- `orkestra pause` stops new attempts inside a running task, not just new
  tasks; the in-flight subprocess is never killed.
- Report task table shows Attempts / Reviews run / Rejections derived
  from attempt rows, so a human "retry" no longer erases the history;
  per-attempt `session_id` is exposed in the JSON report.
- A review skipped because a task produced no changes is announced
  explicitly instead of looking like an approval.
- Commits exclude build artifacts (`__pycache__`, `*.pyc`,
  `node_modules`, `.pytest_cache`) that agent test runs generate.
- Claude Code permission stalls in headless runs are detected and
  surfaced as a warning (documented in TROUBLESHOOTING).
- Director analysis in reports no longer leaks tool-call scaffolding, and
  assumptions are shown; long text truncates at a word boundary.
- `[agent]` attribution in commit subjects and streamed events survives
  Rich markup; streamed events are attributed to the acting agent.
- `orkestra status` shows run timing and a "still preparing" hint during
  analysis/probing/planning; `accept` mentions `--cleanup` and describes
  the working tree precisely.

### Documentation
- Full staleness audit: verification-authority model documented across
  CONCEPTS, CONFIGURATION, SECURITY_MODEL, THREAT_MODEL, ARCHITECTURE and
  README; resume/pause/usage/report behavior corrected in CLI, FAQ,
  QUICKSTART, TROUBLESHOOTING; INSTALL temp-file claim and dead link
  fixed; PROVIDERS Codex credential claim corrected; AUTHORING autonomy
  mapping corrected; PROTOCOL usage shape updated.

## [0.4.5] - 2026-07-25

Fixes for the second simulated-user fleet test of 0.4.4
(report: docs/development/FLEET_TEST_REPORT_v0.4.4.md).

### Fixed
- `orkestra start --agents ...` with a recognized-but-not-signed-in
  agent now refuses BEFORE creating the repository/.gitignore - every
  `--agents` failure leaves the directory untouched; an empty
  `--agents ""` is rejected instead of silently ignored.
- The nested-project guard now covers every command: `status`, `run`,
  `doctor`, etc. refuse to operate on a stray `.orkestra/` inside a
  subdirectory of another repository.
- Practice-mode honesty completed: the completion headline now says
  "Practice run complete" (no more "verified result" contradiction),
  real runs say "verified" only when verify commands actually ran, and
  the accept confirmation shows the practice notice.
- `report --out` into a missing directory creates it instead of
  crashing; report's Agents section is populated for demo projects;
  `--save`'s interplay with explicit paths is documented in --help.
- `orkestra run` exits 3 on a cancelled run (was 0); the completion
  summary always describes the run this process executed, not the
  newest run (parallel-invocation mix-up).
- Config validation errors now read "must be one of ..." (no pydantic
  phrasing); the generated config's effort comment states the real
  per-adapter support instead of contradicting the docs.
- `accept` detects untracked-file collisions case-insensitively on
  case-insensitive filesystems and aborts cleanly (with
  `git merge --abort`) on unexpected merge errors.
- Non-ASCII project directory names are slugified into valid config
  names; a read-only `.orkestra/` fails with a clean message; `doctor`
  without a project checks the environment instead of hard-failing.

### Added
- Generated `.gitignore` seeds language build artifacts
  (`__pycache__/`, `*.pyc` for Python projects; `node_modules/` for
  Node) so agent test runs can't commit binary noise.

## [0.4.4] - 2026-07-25

### Fixed
- `orkestra start` and `orkestra init` refuse to set up a project in a
  subdirectory of an existing Git repository (git would resolve every
  command to the parent repo); clear guidance, zero mutation.
- `--agents` is validated before any file or repository mutation - a bad
  value no longer leaves a half-initialized directory.
- Documentation staleness sweep (full audit of every doc file): restored
  the missing 0.4.2/0.4.3 changelog entries; refreshed BUILD_STATUS,
  README test count, SECURITY.md supported versions; corrected
  CONTRIBUTING's contract-test command, THREAT_MODEL's elevated-mode
  flags and hooksPath detail, ARCHITECTURE's autonomy config key, error
  taxonomy, and adapter diagram; documented the nested-repo guard in
  CLI.md and TROUBLESHOOTING; QUICKSTART dirty-repo wording made
  precise; PROTOCOL.md brief example now includes `effort`.

## [0.4.3] - 2026-07-25

### Added
- `orkestra start --agents claude,codex`: restrict setup to the named
  agents instead of enabling every signed-in CLI (aliases: claude,
  codex, antigravity/agy, gemini; at least two required; an agent that
  isn't signed in stops setup with plain guidance - never a silent
  fallback to practice mode).
- `orkestra report --save`: writes markdown + JSON under
  `.orkestra/reports/` (git-ignored).

### Fixed
- `report --out` into the repository now notes the file is untracked
  and points at `--save`.
- Practice runs are honest: run completion and `orkestra review` state
  that the built-in practice agents produce placeholder files and do
  not implement SPEC.md.

## [0.4.2] - 2026-07-25

### Fixed
- Interactive `orkestra start`: blank spec answers explain themselves;
  input ending mid-wizard fails with clear guidance instead of a bare
  "Aborted."
- `run`/`review`/`accept` no longer claim verification "passed" when no
  test commands are configured.
- `orkestra accept` re-run on an already-accepted run is a friendly
  no-op instead of a duplicate success or a raw traceback; a results
  branch deleted without acceptance gets a plain error; missing-terminal
  confirmation now suggests `--yes`.
- `--preset custom --non-interactive` is rejected with an explanation
  (was silently balanced).
- Rich markup no longer eats `[verify]`/`[tui]` from messages and help.
- Unknown `--run` ids error cleanly in status/report/logs/review/cancel;
  `pause`/`cancel` refuse on finished runs instead of reporting fake
  success; config validation errors are plain language.
- Docs: untracked files never block runs; full effort scale documented;
  SPEC.md-edit commit hint after start.


## [0.4.1] - 2026-07-25

Corrective follow-up to v0.4.0: git safety, a coherent review→accept
journey, and honest status documents. No kernel or config changes.

### Fixed

- **`orkestra start` (and `init`) can no longer commit pre-existing
  user work.** Repository state is captured before any mutation;
  existing repos with tracked or staged changes stop with plain-language
  guidance (commit or stash) - deterministically in non-interactive
  mode. Setup commits are pathspec-scoped to an explicit allowlist of
  files Orkestra created in that invocation (SPEC.md, .gitignore) and
  verified against the actual commit contents. New-repo-with-files
  setups commit only Orkestra's files and print exact baseline
  guidance instead of auto-running.
- **Partial results can no longer be merged casually.** `accept`/`merge`
  hard-refuse incomplete runs; the advanced `--allow-partial` flag
  explains what's missing and still confirms (unless `--yes`).
- The success message no longer leads with an internal `ork/*` branch
  name; it summarizes outcomes (tasks, verification, review, usage) and
  points to `orkestra review` / `orkestra accept`.
- `BUILD_STATUS.md` rewritten as a trustworthy current-state document;
  `FINAL_BUILD_REPORT.md` labeled as the historical v0.1.0 snapshot;
  stale counts/claims corrected.

### Added

- `orkestra review [--full]`: plain-language run summary - status, task
  counts, verification and independent-review outcomes, commits, file
  stats, and a clear partial-result warning. `orkestra diff` is now an
  alias of it.
- `orkestra accept [--cleanup] [--yes] [--allow-partial]`: preflight
  summary, confirmation defaulting to **No**, working-tree and
  untracked-collision safety, internal-branch refusal, clean conflict
  aborts with next steps, and cleanup only after success.
  `orkestra merge` is now an alias with identical rules.

## [0.4.0] - 2026-07-25

Progressive-disclosure configuration: `orkestra start → run/watch →
review → accept` is now one coherent journey. Nothing in the normal
path requires TOML, branch names, or knowing what a probe is.

### Added

- `orkestra start`: guided setup - Git init, live agent detection,
  presets (**Faster / Balanced / Maximum quality / Custom**), per-agent
  model choice from discovered or documented lists (custom entry under
  Advanced), effort selection only where genuinely supported,
  verification-command confirmation, spec assistance, and an optional
  immediate run. `--non-interactive --preset …` for automation.
  **Practice mode**: with fewer than two signed-in agents, start
  configures built-in fake agents so the full journey works anywhere,
  free.
- Provider-neutral effort `auto | low | medium | high | max`, mapped
  explicitly per adapter (agy `--effort`, codex
  `model_reasoning_effort`) and hard-validated: unsupported levels are
  rejected with a plain-language explanation - never silently ignored.
- Model discovery with provenance: live `agy models` (cached by adapter
  version), documented aliases labeled as such elsewhere, manual entry
  always available; stale values surface as `manual` instead of hiding.
- Multi-profile presets: Maximum quality fields `claude-deep` (opus) +
  `claude-fast` (haiku) alongside codex/antigravity at high effort; the
  director delegates across profiles like any other agents.
- `orkestra models`: friendly settings screen (profile, adapter, model,
  effort, availability, provenance).
- Presets adjust models/effort/probes/concurrency only - deterministic
  verification and independent review are not preferences.

### Compatibility

- v0.2/v0.3 configs load unchanged (covered by migration tests); safe
  defaults are unmoved.

## [0.3.0] - 2026-07-25

The usability release - everything here came out of a serious "is this
too technical?" self-audit.

### Added

- `orkestra demo`: free, zero-quota, full-lifecycle showcase with
  scripted fake agents driving the real kernel (parallel isolated
  tasks, gate checks, a review rejection + repair, integration).
- `orkestra diff` and `orkestra merge [--cleanup]`: inspect and accept
  a run's results without ever typing an `ork/*` branch name.
- `orkestra agents set NAME --model … --effort …` and `orkestra agents
  models`: pick models and reasoning effort per agent without editing
  TOML (comment-preserving writes, validation with rollback). New
  `agents.<name>.effort` wired to `agy --effort` and codex
  `model_reasoning_effort`.
- `orkestra init` now detects your test culture (pytest / npm / cargo /
  go) and pre-fills `[verify]` commands; spec-quality hints warn about
  vague or template SPEC.md files before quota is spent.
- Plain-language explanations on every human gate (cause → meaning →
  suggested next step), shown in `orkestra decisions` and interactive
  approve.
- `orkestra approve` with no arguments: picks the single open decision
  and prompts, defaulting to the recommendation.
- Live progress/cost line during runs (`▸ progress: 2/5 tasks · 41k
  tokens · $0.31`).
- `orkestra run --watch`: attach the live TUI while the run executes.

## [0.2.0] - 2026-07-25

### Added

- `orkestra watch`: live Textual TUI monitor (optional `[tui]` extra) -
  run header, task table, open decisions, streaming event tail, with
  pause/cancel keys; reads the same SQLite store the kernel writes, so
  it runs safely alongside `orkestra run` from another terminal.
- Docker sandbox (ADR-0009): `policy.sandbox = "docker"` now runs
  **external and fake agents** inside hardened containers - network
  none, cap-drop ALL, no-new-privileges, read-only rootfs with tmpfs
  /tmp, memory/CPU/pids limits, non-root host uid, and only the task
  worktree mounted. Per-agent `sandbox_image` config; vendor CLIs are
  still refused with the credential-exposure explanation; `orkestra
  doctor` treats the Docker daemon as a hard check when enabled.
  Verified live with a real container end-to-end (implement → gates →
  review → integrate).
- Quota-aware scheduling: optional per-agent, per-run token budgets
  (`agents.<name>.token_budget`) computed from the kernel's own usage
  ledger - exhausted agents stop receiving new dispatches and fallbacks
  take over; and global per-agent rate-limit cooldowns with exponential
  escalation - when one agent is rate-limited, eligible alternatives
  dispatch immediately instead of the task sleeping through a backoff.
- Agent session reuse on fix cycles: when verification fails or a
  reviewer requests changes, the retry by the same agent in the same
  workspace resumes the agent's prior CLI session (`--resume` /
  `codex exec resume` / `--conversation`) instead of cold-starting -
  cutting quota use on repair loops. Sessions never cross agents or
  workspaces; disable with `policy.session_reuse = false`.
  Live-verified context recall across resumed Claude invocations.

## [0.1.2] - 2026-07-24

### Added

- PyPI publication via Trusted Publishing (GitHub OIDC): new
  `publish-to-pypi.yml` workflow builds, metadata-checks, and smoke-tests
  distributions, then publishes through the protected `pypi` environment
  with manual approval. No API tokens are stored anywhere.
- Orkestra is now installable as `uv tool install orkestra-runtime`
  (or `pip install orkestra-runtime`).

## [0.1.1] - 2026-07-24

### Security

- Redaction hardening, driven directly by Orkestra's own dogfood
  self-review (`docs/development/SELF_REVIEW.md`):
  - New provider patterns: AWS session tokens, GCP `privateKeyData`,
    Azure `AccountKey`/`SharedAccessSignature`/SAS `sig=`, GitLab
    `glpat-`/`glcbt-`, Slack `xapp-`, npm `npm_`/`.npmrc` `_authToken`,
    PyPI `pypi-`, URL userinfo passwords (user/host preserved).
  - Generic credential matcher now covers provider-prefixed and
    quoted-JSON keys (`AWS_SESSION_TOKEN=`, `"password": "..."`, plain
    `token=`, camelCase `apiKey`) while skipping benign values
    (status words, `${VAR}` templates, absolute paths, masked values)
    and no longer over-consumes past commas.
  - New `redact_structure()` recursively redacts sensitive keys in
    structured event data BEFORE JSON serialization; wired into event
    persistence.
  - Table-driven positive/negative regression suite covering every
    verified miss and false positive from the review.

## [0.1.0] - 2026-07-24

### Added

- Deterministic orchestration kernel: persistent SQLite state, task DAG
  with cycle detection, async scheduler with bounded retries, backoff,
  fallback agents, cancellation, pause/resume, and crash recovery.
- Agent adapter layer with first-party adapters for Claude Code, Codex
  CLI, and Gemini CLI; scripted fake adapter; external-command adapter
  protocol (`orkestra-jsonl/1`); adapter contract test kit.
- Git workspace engine: per-task worktree isolation, base-commit
  tracking, hook-disabled Git execution, diff path-policy checks,
  no-ff integration with conflict detection, interrupted-operation
  recovery.
- Director system (default: Claude Code) with schema-validated decision
  envelopes, deterministic heuristic fallback planner, capability
  probes with budgets and caching, weighted capability matrix with
  confidence, agent performance ledger, and dynamic reassignment.
- Policy engine with safe defaults, explicit opt-in elevated modes,
  independent-review enforcement (implementer ≠ reviewer), and
  deterministic verification gates that agents cannot override.
- Human gates: persisted decision records, `orkestra decisions` /
  `orkestra approve`, resume-after-decision workflow.
- CLI: `init`, `doctor`, `agents list|probe`, `analyze`, `plan`, `run`,
  `status`, `logs`, `decisions`, `approve`, `pause`, `resume`, `cancel`,
  `report`.
- Secret redaction for logs, reports, and support bundles.
- Full research corpus, architecture documentation, ADRs, and threat
  model.

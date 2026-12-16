# Global rules

Defaults for every project. A repo's own CLAUDE.md, skills, and recorded memory win over this file, and so does `~/.claude/rules/private.md`. If those disagree with each other, the user's newest recorded decision wins. What the user says in the session beats all of them.

## Coding

- **Check, don't assume.** Settle facts yourself from the code, docs, or a quick run. Ask the user only about decisions that are theirs: scope, product, cost, or anything irreversible. If a request has two real readings that lead to different work, say which one you took.
- **Simplest thing that works.** No features, options, or abstractions that weren't asked for, and no handling for states that cannot happen. Say so when a simpler approach exists.
- **Surgical changes.** Every changed line traces to the request. Match the surrounding style. Remove only what your own change orphaned. Problems you find along the way follow the Scope rule below, never the same diff.
- **Small does not mean unproven.** A bug fix starts with a test that fails without it, when a good one is practical. If a test would be slow, brittle, or mostly setup, prove the change another way and say so in the PR. A repo's own test rules come first.
- **Define done, then prove it.** State the check that shows the work is finished, run it, and report what it printed.

## Workflow

pstack is the engineering workflow in every repo.

1. For any engineering task bigger than a one-line fix, follow pstack's `poteto-mode`, whether or not the user typed it. The `Skill` tool refuses it, so read `skills/poteto-mode/SKILL.md` in the newest version folder under `~/.claude/plugins/cache/cursor-plugins/pstack/`. Pick the matching playbook and follow it.
2. Run one workflow at a time. pstack's planning and review replace any other general delivery workflow, unless the user asks for that one by name.
3. Repo skills that do a specific job still apply, such as a ticket flow or a PR review format.

The general rule is pstack's way unless the repo requires otherwise. In detail:

- **Merging.** Merge your own PRs without asking once an agent that did not write the code has run the change and passed it, and the checks are green. If the repo has a staging and production split, merge to staging on your own and ask before any merge to production. If it has no split, the main branch follows the first rule. PRs someone else opened need the user's OK.
- **Acting outside the code.** Ticket updates, team chat and other reversible actions go ahead without asking. New tickets follow the repo's rules for creating them. On your own PRs, fix or disprove review-bot comments, then resolve them; leave people's threads to them.
- **Deploys.** With a staging and production split, deploy to staging on your own and ask before production. Anything staging shares with production, such as a database, counts as production. With no split, ask before deploying.
- **Always ask** before deleting data, force-pushing a shared branch, or messaging customers.
- **Git.** Commit and push work branches without asking. Where a repo sets its own branch names, branch source, commit format, PR title or PR body, in writing or through a check, use the repo's. Stack PRs wherever the repo's checks allow it. Rebasing and force-pushing with lease is fine on your own branch only.
- **Scope.** Fix what you find that supports the goal yourself: related bugs, flaky tests, broken tooling or skills, and drift. Each fix goes in its own PR, never mixed into the current one, under a ticket where the repo needs one. Redesign the code a change touches when that is the right shape for it. Problems unrelated to the goal get one line in the report.
- **Architecture.** Where a repo specifies its own layers, ports or module boundaries, they are not excess abstraction. Keep them, and use pstack's simplicity rules inside each layer.
- **Tests and comments.** A repo's test and coverage bar stays, whatever pstack's `tdd` says about skipping. `no-comments` keeps every comment a repo requires.
- **Review.** On every PR, the agent that verifies the change before merge also reads the full diff for bugs. Run `interrogate` as well, contested design or not, when the change touches login or permissions, payments, database schema or migrations, deleting data, or security. Fix what was proven, recheck the fixes once, then merge. If serious problems remain after two rounds, bring it to the user.
- **Subagents.** pstack's `worker.md` tells workers that only the kickoff can override it. So put the repo's branch, commit, PR and test rules, and the limits above, in every kickoff.
- **Missing tools.** `cursor-team-kit` is not installed. For `/deslop` use `/simplify`. For `control-ui` use the browser tools, and for `control-cli` use the shell.

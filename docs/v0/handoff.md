2026-12-22T15:41:00+05:30

# Support Assistant | V0 closeout and V1 handoff

This snapshot was current when written. Recheck the working tree, branch, upstream, relevant PRs, issues and Genesis approvals before acting. Paths below start at the repository root.

## Next session

V0 is closed and committed locally on `main`. Nothing has been built yet for the product. The repo contains preparation work, data and decisions. V1 is one screen where Meera pastes a customer message and gets a draft reply with citations she can check. Keep Meera in control of sending. Focus on questions answerable from the knowledge base. Account and log lookup belongs to V2.

The user's outcome sentence from the 2026-12-21 entry in `build-log.md` is

> More than 50 % of Meera's questions get a reply in under 45 minutes, and the assistant never tells a customer something false that costs money.

This is the outcome target. The 38% below measures the share of past cases, not response speed or V1 success.

## V0 evidence

| Rung | Conversations | Share |
| --- | ---: | ---: |
| kb | 114 | 38.0% |
| account | 62 | 20.7% |
| bug | 30 | 10.0% |
| ops | 94 | 31.3% |
| Total | 300 | 100.0% |

See `docs/v0/data-report.md` for the split and examples. The user chose kb first for coverage and cost. The human-run score in `build-log.md` was 287/300 agreement (95.7%) on rung labels. The cause of 10 unexpected lines remains open. The log also explains the original parser choice and the 171 missing workspaces.

## Where to start

- `docs/v0/ingest-set.jsonl` holds 250 eligible conversations. Keep the full 300-row parse and reports with examples out of the knowledge base. Past replies may contain old prices, mistakes and promises.
- `docs/v0/heldout-ids.txt` holds the 50 excluded IDs. V0 recorded zero overlap by ID and link. Repeat both checks on every ingest.
- `kb/facts.md` is the human-reviewed fact sheet dated 2026-12-22. Use only the 82 confirmed rows for customer claims. Eight rows remain unconfirmed. Check the status column. Cite the evidence for each draft and avoid promises of refunds or fix dates.
- `docs/v0/conflicts.md` records 14 decisions. Its earlier audit table still lists nine unconfirmed rows. The resolution for item 12 and `kb/facts.md` line 48 confirm that Ops may reissue a current-quarter invoice case by case. Never guarantee it.

## Repository rules

Read the current `AGENTS.md` before acting.

- Never open, read, list or search inside `environment/answers/`, including filenames. Only the human opens it.
- Read only the id field of `environment/eval/heldout.jsonl` unless the human explicitly allows more in that session.
- Never print, log or commit secrets. Keys stay in the uncommitted `.env`. Never create accounts or type passwords or keys. The human handles them.
- Build only within an approved Genesis task. This handoff describes the goal and grants no build approval.
- Nothing from `docs/v0/heldout-ids.txt` may enter the knowledge base. Run and show the ID and link overlap checks on every ingest. Both must be zero.
- Match conversations across files by source link, never by ID alone. Resolve local `docs/v0/rungs.jsonl` IDs through `docs/v0/conversations.jsonl`. Resolve held-out IDs through `environment/conversations.jsonl`, reading only id and link there. The ingest set uses reference IDs. After every join show the matched count and two examples containing IDs and links only.

## Git state at handoff

Commit `d35b77e7c03083bcbb6d1539502e601d5054b921` — Complete V0: facts, conflicts and results

The five approved V0 files are committed. No push was made.

The user committed `environment/` in `7fc8398e5451e6dd75def5f92874ce3c8db7530d` (Add Larkline environment). The access rules in `AGENTS.md` still apply.

Git reports the local tracking reference for `origin/main` as gone.

## Suggested skills

Call `genesis` through the Skill tool to check the V1 task and approval before building. Use `prototype` for the screen if covered by the task and `tdd` for citation and held-out exclusion checks during implementation.

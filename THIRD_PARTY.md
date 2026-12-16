# Third-party work

Reviewed commits are in [`upstreams.json`](upstreams.json).

| Here | Source | License | Local changes |
|---|---|---|---|
| `skills/grill-me` | [mattpocock/skills](https://github.com/mattpocock/skills), `grill-me` and `grilling` | MIT, [copy](skills/grill-me/LICENSE) | The text of `grilling` is inlined, so it runs only when typed |
| `skills/handoff` | [mattpocock/skills](https://github.com/mattpocock/skills), `handoff` | MIT, [copy](skills/handoff/LICENSE) | Saves to `~/.claude/handoffs/`, not a temporary folder. Dates each document and warns that its claims may be out of date |
| `rules/CLAUDE.md`, "Coding" | [multica-ai/andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills) | MIT, as stated in its README | Rewritten and shortened. Allows related fixes in separate PRs, and proof other than a test when a test is impractical |

pstack is not copied here. The installer adds it as a plugin from [cursor/plugins](https://github.com/cursor/plugins), under its own MIT license.

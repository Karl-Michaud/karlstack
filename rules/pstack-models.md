# pstack model configuration. One line per role. Delete a line to fall back to the skill default. Applies only while a pstack skill is running.
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model (omit Agent `model`).
# defaults: 3
# budget: large (xhigh)
feature, refactoring: opus xhigh
bug-fix: opus xhigh
perf-issue: opus xhigh
hillclimb: opus xhigh
judgment and prose: opus xhigh
arena runners: fable high, opus high, sonnet high
arena cross-judge pool: opus high, inherit-parent
swarm workers: opus high
interrogate reviewers: fable high, opus high, sonnet high

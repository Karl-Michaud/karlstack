---
name: keep-awake
description: Keep this Mac awake during a long or overnight session with caffeinate. Use only when the user explicitly asks for it, e.g. "keep the computer awake", "stay awake overnight", or /keep-awake [hours]. Never start it on your own because a task looks long.
---

# Keep the Mac awake

Stops the Mac sleeping so long test runs and agents don't stall. It changes no settings and ends by itself.

## Start

1. Work out the duration. Use the hours the user gave, or 8 if they gave none. Seconds = hours × 3600.
2. If a keep-awake from this session is still running, stop it with TaskStop first.
3. Run this with Bash, with `run_in_background: true` and no `&`:

   ```bash
   caffeinate -is -t <seconds>
   ```

   `-i` blocks idle sleep and `-s` blocks system sleep while on power.

4. Check it started: `pgrep -lf "caffeinate -is"`.
5. Tell the user, in one or two lines, when it ends and the limits below that apply to them.

## Limits to tell the user

- **Plug it in.** `-s` only works on mains power. On battery, only idle sleep is blocked.
- **Keep the lid open.** Closing a MacBook's lid still sleeps it, unless it's running closed with power and an external display.
- **Keep this session open.** Assume the keep-awake ends if Claude Code quits.
- **The screen may still turn off.** That's fine: `-d` isn't used, and work keeps running.

## Stop

Stop it early with TaskStop on its background task. When it ends by itself, nothing needs cleaning up, and the Mac goes back to its normal sleep settings. Only mention the ending if it affects work still running.

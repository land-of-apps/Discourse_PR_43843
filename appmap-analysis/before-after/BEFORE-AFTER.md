# Before and after the fix, as AppMap recorded it

The recorded behavior before the fix (the finding), the code change, and the recorded behavior
after it, on the `appmap-fix` branch. The `.html` versions are the same diagrams as standalone
pages. Recordings are in `../evidence/` (before) and `../fix-evidence/` (after).

## 1. An administrator's plain-text view drops the staff note

**Before the fix:** the plain-text code runs its own group lookup and drops the whisper ([page](1-whispers-before.html))

![Before the fix](1-whispers-before.png)

**The fix:** ask the forum's usual rule

![The fix](1-whispers-fix.png)

**After the fix:** the renderer calls Guardian#can_see_whispers?, and Alex gets both posts ([page](1-whispers-after.html))

![After the fix](1-whispers-after.png)

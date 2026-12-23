# KIX render agent (R44)

Owner-controlled Windows PC, Python 3.10+, FFmpeg and FFprobe on PATH. No media uploads by hand: the agent reads the authenticated Studio queue and R2 originals, renders a silent 15-second MP4 and uploads it back for review. It verifies the original logo against its Git blob SHA. No paid AI or automatic publishing.

One-time setup in PowerShell after cloning the Studio repository:

```powershell
cd KIX-Studio
winget install --id Gyan.FFmpeg -e
py -m pip install Pillow
py render-agent/render.py
```

Restart PowerShell after FFmpeg installation if PATH has not refreshed. Enter the existing Studio owner key at the hidden prompt; never commit it or paste it into chat. Keep the process running; it polls every two minutes and claims at most ten jobs per UTC day. Use `--once` to drain currently available jobs and exit. No service installation is performed by this repository. Stop with Ctrl+C. The PC must be online. A crash may leave a job in rendering state; administrator reconciliation is required before retrying. Do not reset a lease while the renderer is active.

Open Walkthrough Studio > Auto Production to queue candidates and review outputs. The ten concept presets share a simple editorial motion renderer, not ten bespoke cinematic templates. Rendered cuts are silent and need visual, rights and claims review. Existing source images may contain embedded text or logos; reject conflicting content. No actual app walkthrough is synthesized. CapCut remains a separate supported editing workflow; Zernio publishing and metrics are manual until authorized runtime APIs are configured. No Remotion dependency yet. The owner key grants broad Studio access; use only on your own trusted PC.

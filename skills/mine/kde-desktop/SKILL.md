---
name: kde-desktop
description: Desktop control. View and control KDE Plasma Wayland applications using screenshots, mouse clicks, and keyboard input. Load only when the user explicitly asks for desktop actions, unless user is using the kwin MCP, don't load it then.
metadata:
  author: iTrooz
  opencode/autoinvoke: false
---

# KDE Desktop Control

Use OpenCode's shell tool for the GUI commands below and the `read` tool to inspect screenshots.

Always run wdotool with `RUST_LOG=warn`: start every shell call containing it with `export RUST_LOG=warn` (including diagnostics). Keep stderr visible so warnings and errors are still read.

## Launch new windows on another monitor

Reuse existing application windows when appropriate. For **new GUI launches**, use the bundled wrapper instead of launching directly:

```bash
python3 ~/.agents/skills/kde-desktop/scripts/launch-on-other-screen.py -- application arguments
```

The wrapper resolves the invoking terminal through process ancestry, not active focus. With OpenCode's shared service, it relies on the per-request forwarded Konsole session identity, resolves its foreground process, and verifies its terminal ancestry. A stale but valid forwarded identity cannot be detected automatically; if that identity is not trustworthy, supply the known invoking client PID instead. It loads a temporary KWin listener **before** launching, moves the first matching new normal window, waits for its output to update, then unloads the listener. It does not change window rules, persistent settings, or pre-existing windows. Placement may briefly show on the original monitor.

- With one output, it launches normally. With more than two, it chooses the first other output name alphabetically; use `--output NAME` to choose another.
- Default matching requires the window's process to descend from the launched process. For apps that reuse an existing process, request a **new window** and explicitly pass its exact KWin app ID, e.g. `--app-id chromium -- chromium --new-window about:blank`. This is best-effort ownership: an unrelated newly opened same-app window can win the race. Use an independent app process instead when strict ownership is needed; avoid simultaneous same-app launches. Reusing a pre-existing window creates no event and is not supported.
- Add `--activate` when subsequent actions need keyboard focus. It activates the matched new window and verifies focus before returning, including on single-output desktops. Without this flag the wrapper makes no focus guarantee. If the user changes focus afterward, stop and re-establish the intended target before typing.
- Ambiguous or missing caller identity fails before launch. For other shared-service terminals, use `--source-pid PID` for the invoking OpenCode client; if that terminal process owns multiple windows, supply the exact `--source-window UUID`. Never guess from the focused window or select an arbitrary OpenCode process.
- `--inspect` prints output names, window UUIDs/app IDs, caller ancestry and placement without launching or moving anything. Use it to resolve ambiguity, not as a routine preflight.
- The wrapper returns after placement, not application exit; don't background it. Its JSON output includes the launched PID, app log path, and placed window UUID/output. App stdout/stderr go to the reported runtime log; inspect that log on failure. Timeout (default 15 seconds, adjustable with `--timeout`) or interruption removes the listener but leaves any launched app running: inspect state before retrying.
- Requires KDE Plasma 6, Python 3 with `dbus-python` and PyGObject/GLib. Report missing dependencies rather than installing them. A KWin watchdog also unloads the listener if the wrapper is killed without cleanup.

## Default: batch low-risk actions

Minimize model/tool round trips: skill load → **one shell action call** → read final screenshot → concise result. Batch deterministic low-risk steps with `&&`; avoid routine preflight calls and intermediate screenshots. Pause for genuine uncertainty or consequential actions.

For ordinary browser navigation, batch launch, startup delay, address-bar focus, typing, Enter, load delay, and final screenshot into **one shell call**. Read that screenshot; don't split deterministic steps or take routine intermediate screenshots.

Use wdotool for input and window queries. Type literal text; no keyboard-layout substitutions. Example: open Chromium blank first, then navigate manually:

```bash
export RUST_LOG=warn
python3 ~/.agents/skills/kde-desktop/scripts/launch-on-other-screen.py \
  --activate --app-id chromium -- chromium --new-window about:blank && \
  sleep 0.5 && \
  wdotool key ctrl+l && \
  wdotool type 'https://github.com' && \
  wdotool key Return && \
  sleep 1.5 && \
  id=$(wdotool getactivewindow) && \
  wdotool getwindowgeometry "$id" && \
  wdotool getmouselocation && \
  spectacle -b -n -a -S -p -o /tmp/opencode/screen.png
```

Keep the foreground wrapper and entire `&&` chain in that call. `--activate` establishes and verifies the intended new window's focus; content readiness still needs checking, and focus changes require re-targeting before typing. Delays are starting points, not proof of readiness; verify the final screenshot. The earlier Chromium/GitHub input sequence was desktop-tested; the wrapper was separately verified with fresh and reused Chromium processes on two monitors.

## Screenshot

For a task confined to the focused application, capture only its active window:

```bash
export RUST_LOG=warn
id=$(wdotool getactivewindow) && \
  wdotool getwindowgeometry "$id" && \
  wdotool getmouselocation && \
  spectacle -b -n -a -S -p -o /tmp/opencode-screen.png
```

Read the PNG with `read`; `-p` includes the cursor.

Use `-f` instead of `-a` for unfamiliar or cross-window targets; otherwise use frame geometry and the conversion below. `-S` excludes shadows; keep decorations (no `-e`) to match frame geometry.

Batch any useful crop/resize into the capture call. Keep enough detail for verification; retain the original when small text or coordinates matter.

## Mouse

### Query position and translate window screenshots

`wdotool 0.5.3` is installed at `/usr/bin/wdotool`. It auto-selects a backend; KDE pointer/frame queries require its KDE backend. If unavailable, inspect `wdotool diag` and try `--backend kde`; don't assume a fallback backend supports them. KDE support is experimental upstream.

```bash
export RUST_LOG=warn
wdotool getmouselocation
id=$(wdotool getactivewindow) && wdotool getwindowgeometry "$id"
```

Batch these separate invocations before capture. Pointer output is `x:N y:N` (no `--shell` option); don't `eval` it.

Geometry and pointer coordinates are global logical pixels; screenshot dimensions are physical pixels. For an unresized, shadow-free decorated capture, with frame `(x,y,w,h)`, image `(W,H)`, and image point `(u,v)`:

```text
global_x = x + u * w / W
global_y = y + v * h / H
```

Use actual saved-image dimensions, not the chat preview (Pillow: `Image.open(path).size`). Account for crop/resize offsets and re-query after window movement/resizing; scales may differ by monitor. Verified here: frame `(421,1440), 1536×960` yielded `1920×1200` pixels (1.25×).

Use absolute global coordinates or relative deltas:

```bash
export RUST_LOG=warn
wdotool mousemove 500 300
wdotool mousemove --relative -20 -100
```

Movement accuracy on this desktop is unverified: query/capture after moving, correct error, then click. Scale, monitor layout, and acceleration may matter; `kscreen-doctor -o` shows logical geometry/scale. Don't reset a known pointer to a corner. Click with `wdotool click 1` (left) or `wdotool click 3` (right).

## Keyboard

Use `wdotool type 'literal text'`, `wdotool key ctrl+l`, and `wdotool key Return`. Typing uses the active layout; KDE/libei may skip characters unavailable in that layout with a warning. Inspect warnings/output rather than changing keyboard settings.

Batch typing and Enter for low-risk navigation, then verify once; don't repeatedly submit malformed URLs. Before consequential submissions, inspect target/text and get confirmation when required.

## Workflow

1. Reuse desktop state. Route new GUI launches through the wrapper above. Batch predictable, low-risk actions with `&&`; wait for readiness, explicitly focus the intended control, and take one final screenshot.
2. For uncertain targets, move and capture together; inspect before clicking. Never batch clicks at unverified coordinates.
3. Inspect target and text before consequential submissions; ask confirmation for destructive actions.
4. Verify the final screenshot before reporting success. If it failed, correct the observed cause instead of blindly repeating. Don't claim a timing fix unless you changed a delay/readiness check.

## Missing input support

If wdotool is missing, report it without installing software. KDE input uses the RemoteDesktop portal and may require user consent on first use; stop for that approval rather than bypassing it. Use `wdotool diag` for failures. Successful exit alone doesn't prove the intended GUI action occurred.

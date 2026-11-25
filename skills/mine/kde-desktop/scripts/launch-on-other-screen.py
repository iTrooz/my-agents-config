#!/usr/bin/env python3
"""Launch one GUI window away from the invoking terminal using a temporary KWin script."""

import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import uuid

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib, GLibUnix


# Read process ancestry safely when callers exit mid-walk.
def ancestors(pid):
    result = []
    while pid > 1 and pid not in result:
        result.append(pid)
        try:
            stat = Path(f"/proc/{pid}/stat").read_text()
            pid = int(stat[stat.rfind(")") + 2:].split()[1])
        except (OSError, ValueError, IndexError):
            break
    return result


# Resolve shared-service calls through Konsole's forwarded session identity.
def caller_ancestors(bus, source_pid=None):
    if source_pid:
        return ancestors(source_pid)

    chain = ancestors(os.getpid())
    for pid in chain:
        try:
            args = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        if b"--service" not in args or b"serve" not in args:
            continue

        service = os.environ.get("KONSOLE_DBUS_SERVICE")
        session = os.environ.get("KONSOLE_DBUS_SESSION")
        if not service or not session:
            raise RuntimeError(
                "Shared server has no caller ancestry; supply --source-pid for the invoking client."
            )
        terminal = bus.get_object(service, session)
        foreground = int(terminal.foregroundProcessId(dbus_interface="org.kde.konsole.Session"))
        chain = ancestors(foreground)
        owner = int(bus.get_object("org.freedesktop.DBus", "/org/freedesktop/DBus")
                    .GetConnectionUnixProcessID(service, dbus_interface="org.freedesktop.DBus"))
        if owner not in chain:
            raise RuntimeError("Invoking Konsole session ancestry could not be verified; supply --source-pid.")
        return chain
    return chain


# Choose the nearest unique ancestor window; never infer from focus.
def placement(snapshot, chain, source_window=None, output=None):
    outputs = snapshot["outputs"]
    if not outputs:
        raise RuntimeError("KWin reports no available outputs.")
    if len(outputs) < 2:
        if output and output not in outputs:
            raise RuntimeError(f"Output not found: {output}")
        return {"target": None, "source": None}

    windows = snapshot["windows"]
    source = None
    if source_window:
        matches = [w for w in windows if w["id"] == source_window]
        if len(matches) == 1:
            source = matches[0]
    else:
        for pid in chain:
            matches = [w for w in windows if w["pid"] == pid]
            if len(matches) > 1:
                raise RuntimeError(
                    "Ancestor owns multiple windows; use --source-window with a KWin UUID from --inspect."
                )
            if matches:
                source = matches[0]
                break
    if source is None:
        raise RuntimeError("No unique invoking window found; use --source-pid or --source-window (see --inspect).")

    others = sorted(name for name in outputs if name != source["output"])
    if output and output not in others:
        raise RuntimeError("Requested output is missing or contains the invoking window.")
    if not others:
        raise RuntimeError("No alternative output available.")
    return {"source": source, "target": output or others[0]}


# Require process ancestry unless the caller explicitly opts into app-ID matching.
def matches_launch(window, pid, app_id=None):
    if not pid:
        return False
    return pid in ancestors(window["pid"]) or bool(app_id and window["appId"] == app_id)


# Handle the temporary KWin listener's D-Bus callbacks.
class LaunchSession(dbus.service.Object):
    # Keep callback state scoped to one wrapper invocation.
    def __init__(self, bus, args, chain):
        self.args = args
        self.chain = chain
        self.loop = GLib.MainLoop()
        self.error = None
        self.plan = None
        self.snapshot = None
        self.child = None
        self.result = None
        self.name = dbus.service.BusName(f"org.kde.OtherScreen.p{os.getpid()}", bus)
        super().__init__(self.name, "/Launcher")

    # Handle listener events without exposing a shell executor.
    @dbus.service.method("org.kde.OtherScreen", in_signature="s", out_signature="s")
    def Event(self, payload):
        try:
            event = json.loads(str(payload))
            kind = event["kind"]
            if kind == "plan":
                self.snapshot = event
                try:
                    self.plan = placement(event, self.chain, self.args.source_window, self.args.output)
                except RuntimeError as error:
                    if not self.args.inspect:
                        raise
                    self.plan = {"error": str(error)}
                    return json.dumps({"target": None})
                return json.dumps(self.plan)
            if kind == "consider":
                return json.dumps(
                    matches_launch(event["window"], self.child.pid if self.child else None, self.args.app_id)
                )
            if kind == "moved":
                self.result = event["window"]
                if self.plan["target"] and self.result["output"] != self.plan["target"]:
                    raise RuntimeError("KWin did not place the new window on the requested output.")
                if self.args.activate and not self.result.get("active"):
                    raise RuntimeError("KWin did not activate the new window; do not send keyboard input.")
            elif kind == "error":
                raise RuntimeError(event["message"])
            elif kind != "ready":
                raise RuntimeError(f"Unknown KWin event: {kind}")
            self.loop.quit()
            return "null"
        except (RuntimeError, KeyError, ValueError) as error:
            self.error = str(error)
            self.loop.quit()
            return json.dumps({"error": self.error})

    # Bound every wait, leaving the launched app untouched on failure.
    def wait(self, seconds):
        timer = GLib.timeout_add(int(seconds * 1000), self.expire)
        try:
            self.loop.run()
        finally:
            if GLib.MainContext.default().find_source_by_id(timer):
                GLib.source_remove(timer)
        if self.error:
            raise RuntimeError(self.error)

    # Stop the Python wait when the portal-free KWin operation takes too long.
    def expire(self):
        self.error = (
            "Timed out waiting for the new window; placement may have occurred. "
            "Inspect before retrying; app left running."
        )
        self.loop.quit()
        return False

    # Handle termination through the main loop so the finally block unloads KWin code.
    def interrupt(self):
        self.error = "Launcher interrupted; app left running."
        self.loop.quit()
        return False


# Separate wrapper options from the command after `--`.
def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-pid", type=int, help="invoking OpenCode client/terminal PID when ancestry is unavailable"
    )
    parser.add_argument("--source-window", help="explicit source KWin UUID for terminals owning multiple windows")
    parser.add_argument("--output", help="target output name; otherwise choose the first other name alphabetically")
    parser.add_argument(
        "--app-id", help="also accept the first new window with this exact KWin resourceClass (process reuse)"
    )
    parser.add_argument(
        "--activate", action="store_true", help="activate the matched new window and verify focus before returning"
    )
    parser.add_argument("--timeout", type=float, default=15, help="window wait in seconds (default: %(default)s)")
    parser.add_argument("--inspect", action="store_true", help="print windows, outputs and placement without launching/moving")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if args.command[:1] == ["--"]:
        args.command = args.command[1:]
    if not args.inspect and not args.command:
        parser.error("provide a command after --")
    if not 0 < args.timeout <= 300:
        parser.error("--timeout must be between 0 and 300 seconds")
    if args.source_pid is not None and args.source_pid <= 1:
        parser.error("--source-pid must be greater than 1")
    return args


# Load one listener, launch after readiness, and always unload it.
def main():
    args = arguments()
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    try:
        chain = [] if args.source_window else caller_ancestors(bus, args.source_pid)
    except (RuntimeError, dbus.DBusException) as error:
        # A one-output desktop needs no caller identity; multi-output placement still fails closed.
        if args.source_pid or args.source_window:
            raise
        print(f"Caller identification: {error}", file=sys.stderr)
        chain = []
    session = LaunchSession(bus, args, chain)
    # Disable introspection because dbus-python cannot resolve KWin's loadScript overloads.
    scripting = dbus.Interface(
        bus.get_object("org.kde.KWin", "/Scripting", introspect=False), "org.kde.kwin.Scripting"
    )
    plugin = f"other-screen-{uuid.uuid4().hex}"
    config = {
        "service": session.name.get_name(),
        "plugin": plugin,
        "timeout": int((args.timeout + 10) * 1000),
        "inspect": args.inspect,
        "activate": args.activate,
    }
    template = Path(__file__).with_name("other-screen.js").read_text()
    hooks = [GLibUnix.signal_add(GLib.PRIORITY_DEFAULT, sig, session.interrupt)
             for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)]
    loaded = False
    try:
        with tempfile.TemporaryDirectory(prefix="kde-other-screen-") as directory:
            script = Path(directory) / "main.js"
            script.write_text(template.replace("__CONFIG__", json.dumps(config)))
            script_id = int(scripting.loadScript(str(script), plugin, signature="ss"))
            if script_id < 0:
                raise RuntimeError("KWin refused to load the temporary script.")
            loaded = True
            runner = dbus.Interface(
                bus.get_object("org.kde.KWin", f"/Scripting/Script{script_id}"), "org.kde.kwin.Script"
            )
            runner.run()
            session.wait(5)
            if args.inspect:
                print(json.dumps({"ancestors": chain, "placement": session.plan,
                                  "snapshot": session.snapshot}, indent=2))
                return

            # Redirect app output so this bounded launcher does not hold a tool pipe open.
            log_dir = Path(os.environ.get("XDG_RUNTIME_DIR", tempfile.gettempdir())) / "kde-other-screen"
            log_dir.mkdir(mode=0o700, exist_ok=True)
            log_path = log_dir / f"{plugin}.log"
            with log_path.open("x") as log:
                session.child = subprocess.Popen(
                    args.command,
                    stdin=subprocess.DEVNULL,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    start_new_session=True,
                )
            print(json.dumps({"pid": session.child.pid, "log": str(log_path), **session.plan}), flush=True)
            if session.plan["target"] or args.activate:
                session.wait(args.timeout)
                print(json.dumps({"window": session.result}), flush=True)
            else:
                print("Only one output: launched normally; no window moved.")
    finally:
        if loaded:
            scripting.unloadScript(plugin)
        session.remove_from_connection()
        context = GLib.MainContext.default()
        for hook in hooks:
            if context.find_source_by_id(hook):
                GLib.source_remove(hook)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, dbus.DBusException) as error:
        print(f"launch-on-other-screen: {error}", file=sys.stderr)
        sys.exit(1)

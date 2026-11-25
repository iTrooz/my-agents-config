// Move one newly created matching window without changing persistent settings.
const config = __CONFIG__;
let finished = false;
let connected = false;
let target = null;

// Send events only to this launcher's D-Bus endpoint.
function event(kind, values, callback) {
    const payload = JSON.stringify(Object.assign({kind: kind}, values || {}));
    callDBus(config.service, "/Launcher", "org.kde.OtherScreen", "Event", payload,
             callback || function () {});
}

// Provide identity and output for launcher-side verification.
function describe(window) {
    return {id: String(window.internalId), pid: window.pid,
            appId: String(window.resourceClass), caption: window.caption,
            output: window.output ? window.output.name : null};
}

// Ignore queued matches after the first accepted window.
function finish() {
    finished = true;
    if (connected) {
        workspace.windowAdded.disconnect(added);
        connected = false;
    }
}

// Wait for Wayland to report the requested output and focus.
function verifyPlacement(window) {
    const timer = new QTimer();
    timer.interval = 50;
    let attempts = 0;
    timer.timeout.connect(function () {
        try {
            const info = describe(window);
            const placed = !target || info.output === target.name;
            const active = workspace.activeWindow === window;
            if (placed && (!config.activate || active)) {
                timer.stop();
                info.active = active;
                event("moved", {window: info});
            } else if (++attempts >= 100) {
                throw new Error("KWin did not confirm the requested placement/focus; inspect before typing or retrying.");
            }
        } catch (error) {
            timer.stop();
            event("error", {message: String(error)});
        }
    });
    timer.start();
}

// Verify ownership before moving a normal window.
function added(window) {
    if (finished || !window.normalWindow) {
        return;
    }
    event("consider", {window: describe(window)}, function (reply) {
        if (finished || JSON.parse(reply) !== true) {
            return;
        }
        finish();
        try {
            if (target) {
                workspace.sendClientToScreen(window, target);
            }
            if (config.activate) {
                workspace.activeWindow = window;
            }
            verifyPlacement(window);
        } catch (error) {
            event("error", {message: String(error)});
        }
    });
}

// Unload this listener if the launcher exits without cleanup.
const watchdog = new QTimer();
watchdog.singleShot = true;
watchdog.interval = config.timeout;
watchdog.timeout.connect(function () {
    finish();
    callDBus("org.kde.KWin", "/Scripting", "org.kde.kwin.Scripting", "unloadScript", config.plugin);
});
watchdog.start();

// Resolve the source output before launching.
event("plan", {
    outputs: workspace.screens.map(function (output) { return output.name; }),
    windows: workspace.windowList().filter(function (window) { return window.normalWindow; }).map(describe)
}, function (reply) {
    try {
        const plan = JSON.parse(reply);
        if (plan.error) {
            finish();
            return;
        }
        if ((plan.target || config.activate) && !config.inspect) {
            if (plan.target) {
                target = workspace.screens.find(function (output) { return output.name === plan.target; });
                if (!target) {
                    throw new Error("Target output disappeared before launch.");
                }
            }
            workspace.windowAdded.connect(added);
            connected = true;
        }
        event("ready");
    } catch (error) {
        finish();
        event("error", {message: String(error)});
    }
});

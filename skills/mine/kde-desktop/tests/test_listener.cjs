// Exercise listener matching and cleanup without a live desktop.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

// Provide the signal methods used by KWin.
function signal() {
    const listeners = new Set();
    return {
        connect(listener) { listeners.add(listener); },
        disconnect(listener) { listeners.delete(listener); },
        emit(value) { [...listeners].forEach(listener => listener(value)); },
        count() { return listeners.size; }
    };
}

// Mock KWin and its synchronous/asynchronous D-Bus callbacks.
function harness(options = {}) {
    const added = signal();
    const outputs = [{name: "DP-1"}, {name: "eDP-1"}];
    const moved = [];
    const events = [];
    const timers = [];
    const unloaded = [];
    const pending = [];
    const workspace = {
        screens: outputs,
        windowAdded: added,
        windowList() { return [window("existing", true)]; },
        sendClientToScreen(window, output) {
            moved.push(window.internalId);
            if (!options.deferMove) {
                window.output = output;
            }
        }
    };
    const context = {
        workspace,
        QTimer: function () {
            this.timeout = signal();
            this.start = function () {};
            this.stop = function () {};
            timers.push(this);
        },
        callDBus(service, object, iface, method, payload, callback) {
            if (method === "unloadScript") {
                unloaded.push(payload);
                return;
            }
            const event = JSON.parse(payload);
            events.push(event);
            let reply = null;
            if (event.kind === "plan") {
                reply = {target: options.singleOutput ? null : "eDP-1"};
            } else if (event.kind === "consider") {
                reply = event.window.appId === "intended";
                if (options.queueReplies) {
                    pending.push(() => callback(JSON.stringify(reply)));
                    return;
                }
            }
            callback(JSON.stringify(reply));
        }
    };
    const template = fs.readFileSync(path.join(__dirname, "../scripts/other-screen.js"), "utf8");
    const config = {service: "test", plugin: "unique-test", timeout: 10, inspect: false,
                    activate: Boolean(options.activate)};
    vm.runInNewContext(template.replace("__CONFIG__", JSON.stringify(config)), context);
    return {added, moved, events, timers, unloaded, pending, outputs, workspace};
}

// Build minimal window metadata for the listener.
function window(id, intended, normal = true) {
    return {internalId: id, pid: 42, resourceClass: intended ? "intended" : "unrelated",
            caption: id, output: {name: "DP-1"}, normalWindow: normal};
}

const live = harness();
assert.equal(live.added.count(), 1);
assert.deepEqual(live.moved, [], "must not move the matching pre-existing window");
live.added.emit(window("unrelated", false));
live.added.emit(window("dialog", true, false));
assert.deepEqual(live.moved, [], "must ignore unrelated windows and dialogs");
live.added.emit(window("new", true));
live.added.emit(window("second", true));
assert.deepEqual(live.moved, ["new"], "must move exactly one new matching window");
assert.equal(live.added.count(), 0);
assert.equal(live.events.some(event => event.kind === "moved"), false, "must wait for configure acknowledgement");
live.timers[1].timeout.emit();
assert.equal(live.events.find(event => event.kind === "moved").window.output, "eDP-1");

const abandoned = harness();
abandoned.timers[0].timeout.emit();
assert.equal(abandoned.added.count(), 0);
assert.deepEqual(abandoned.unloaded, ["unique-test"], "watchdog unloads only its own script");

const delayed = harness({deferMove: true, activate: true});
const intended = window("delayed", true);
delayed.added.emit(intended);
delayed.timers[1].timeout.emit();
assert.equal(delayed.workspace.activeWindow, intended);
assert.equal(delayed.events.some(event => event.kind === "moved"), false, "must not confirm the old output");
intended.output = delayed.outputs[1];
delayed.timers[1].timeout.emit();
assert.equal(delayed.events.find(event => event.kind === "moved").window.active, true);

const queued = harness({queueReplies: true});
queued.added.emit(window("first-queued", true));
queued.added.emit(window("second-queued", true));
queued.pending.forEach(reply => reply());
assert.deepEqual(queued.moved, ["first-queued"], "late replies must not move a second window");

const single = harness({singleOutput: true, activate: true});
single.added.emit(window("single-output", true));
single.timers[1].timeout.emit();
assert.deepEqual(single.moved, [], "single-output focus must not move a window");
assert.equal(single.events.find(event => event.kind === "moved").window.active, true);
console.log("KWin listener ownership, deferred output/focus, queued replies and watchdog tests passed.");

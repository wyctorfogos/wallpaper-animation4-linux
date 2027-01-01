// Moves the gifwall player window into the shell's background layer: above the wallpaper, under the desktop icons.
const { Clutter, GLib, Meta } = imports.gi;
const Main = imports.ui.main;

const TITLE = 'gifwall-player';
let sigs = [];
let moved = [];
let clone = null;
let ovSigs = [];

function container() {
    // shortcut: primary monitor only, and lost if the shell rebuilds its background managers (re-run the player)
    const m = Main.layoutManager._bgManagers[Main.layoutManager.primaryIndex];
    return m && m._container;
}

// mutter re-lowers desktop windows after mapping, so this runs on every restack (idempotent)
function place(actor, c) {
    const bg = c.get_children().find(x => x instanceof Meta.BackgroundActor);
    if (bg && c.get_children().indexOf(actor) !== c.get_children().indexOf(bg) + 1)
        c.set_child_above_sibling(actor, bg);
}

function scan() {
    const c = container();
    if (!c) return GLib.SOURCE_REMOVE;
    for (const actor of global.get_window_actors()) {
        const w = actor.meta_window;
        if (!w || w.get_title() !== TITLE || w.get_window_type() !== Meta.WindowType.DESKTOP) continue;
        if (actor.get_parent() !== c) {
            if (actor.get_parent()) actor.get_parent().remove_child(actor);
            c.add_child(actor);
            moved.push(actor);
            actor.connect('destroy', () => { moved = moved.filter(a => a !== actor); });
        }
        place(actor, c);
    }
    return GLib.SOURCE_REMOVE;
}

// The overview hides window_group and draws its own copy of the wallpaper (Main.overview._backgroundGroup),
// so show a live clone of the player there, dimmed roughly like the shell dims the image.
function showClone() {
    const actor = moved.find(a => a.width > 100);
    if (!actor || clone) return;
    clone = new Clutter.Clone({ source: actor });
    const fx = new Clutter.BrightnessContrastEffect();
    fx.set_brightness(-0.3);
    clone.add_effect(fx);
    Main.layoutManager.overviewGroup.insert_child_above(clone, Main.overview._backgroundGroup);
}

function hideClone() {
    if (clone) clone.destroy();
    clone = null;
}

function enable() {
    const idle = () => GLib.idle_add(GLib.PRIORITY_DEFAULT, scan);
    sigs = ['window-created', 'restacked'].map(s => global.display.connect(s, idle));
    ovSigs = [Main.overview.connect('showing', showClone), Main.overview.connect('hidden', hideClone)];
    scan();
}

function disable() {
    ovSigs.forEach(s => Main.overview.disconnect(s));
    ovSigs = [];
    hideClone();
    sigs.forEach(s => global.display.disconnect(s));
    sigs = [];
    moved.forEach(a => { if (a.get_parent()) a.get_parent().remove_child(a); global.window_group.add_child(a); });
    moved = [];
}

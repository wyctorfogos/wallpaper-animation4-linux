#!/usr/bin/python3
"""Usage: gifwall-player [file.gif]  — plays a GIF as the desktop wallpaper (X11/GNOME)."""
import os, sys, cairo, gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0"); gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

MAX_BYTES = 600 * 1024 * 1024  # preloaded-frame budget; above it we decode live (slower, but any size works)

def preload(anim, sw, sh, native):
    """Decode the whole loop once. native=True: frames at the GIF's own size, stretched at draw time;
    native=False: frames scaled+cropped to the screen (cover). Returns (surfaces, delays_ms, (w, h)) or None."""
    fw, fh = (anim.get_width(), anim.get_height()) if native else (sw, sh)
    k = max(sw / anim.get_width(), sh / anim.get_height())
    tw, th = max(sw, round(anim.get_width() * k)), max(sh, round(anim.get_height() * k))
    tv = GLib.TimeVal(); tv.tv_sec = 1000  # fake clock so we step frames deterministically
    it, t = anim.get_iter(tv), 0
    surfaces, delays, first, prev_same = [], [], None, True
    while True:
        pb = it.get_pixbuf()
        raw = pb.get_pixels()
        first = first or raw
        same = raw == first
        if surfaces and same and not prev_same: break  # back at frame 0: loop complete
        prev_same = same
        if (len(surfaces) + 1) * fw * fh * 4 > MAX_BYTES or len(surfaces) > 10000: return None
        s = pb
        if not native:
            s = pb.scale_simple(tw, th, GdkPixbuf.InterpType.BILINEAR)
            s = s.new_subpixbuf((tw - sw) // 2, (th - sh) // 2, sw, sh)
        surfaces.append(Gdk.cairo_surface_create_from_pixbuf(s, 1, None))
        d = max(it.get_delay_time(), 20)
        delays.append(d)
        t += d
        tv.tv_sec, tv.tv_usec = 1000 + t // 1000, (t % 1000) * 1000
        if not it.advance(tv): break  # frame stopped changing (GIF that doesn't loop)
    return surfaces, delays, (fw, fh)

def kill_others():
    """Swap seamlessly: the old player stays up until this one is on screen, then it goes. Runs once."""
    me = os.getpid()
    for d in filter(str.isdigit, os.listdir("/proc")):
        try: c = open(f"/proc/{d}/cmdline", "rb").read().split(b"\0")
        except OSError: continue
        if int(d) != me and b"python" in os.path.basename(c[0]) and any(
                x.endswith(b"gifwall-player") or x == b"gifwall.player" for x in c[1:3]):
            try: os.kill(int(d), 15)
            except OSError: pass
    return False

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "/home/wytcor/Desktop/gif-desktop-wallpaper.gif"
    anim = GdkPixbuf.PixbufAnimation.new_from_file(path)  # fails loudly on bad file

    win = Gtk.Window(title="gifwall-player", type_hint=Gdk.WindowTypeHint.DESKTOP, decorated=False, app_paintable=True)  # title is how the shell extension finds us
    scr = Gdk.Screen.get_default()
    sw, sh = scr.get_width(), scr.get_height()
    win.set_default_size(sw, sh)
    win.move(0, 0)  # shortcut: primary-monitor origin only, multi-monitor not handled

    # keep frames at the GIF's own size when it's not bigger than the screen (same CPU as screen-size frames, less RAM);
    # bigger GIFs are downscaled to the screen once
    pre = preload(anim, sw, sh, anim.get_width() * anim.get_height() <= sw * sh)
    if pre:
        frames, delays, (fw, fh) = pre
        state = {"i": 0}
        k = max(sw / fw, sh / fh)  # 1.0 for screen-sized frames
        def draw(w, cr):
            cr.set_operator(cairo.OPERATOR_SOURCE)  # opaque frame: skip blending
            cr.translate((sw - fw * k) / 2, (sh - fh * k) / 2)
            cr.scale(k, k)
            cr.set_source_surface(frames[state["i"]], 0, 0)
            cr.paint()
        def tick():
            state["i"] = (state["i"] + 1) % len(frames)
            win.queue_draw()
            GLib.timeout_add(delays[state["i"]], tick)
            return False
        first_delay = delays[0]
    else:  # fallback: decode and scale every frame live
        it = anim.get_iter(None)
        def draw(w, cr):
            pb = it.get_pixbuf()
            k = max(sw / pb.get_width(), sh / pb.get_height())
            cr.translate((sw - pb.get_width() * k) / 2, (sh - pb.get_height() * k) / 2)
            cr.scale(k, k)
            Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0)
            cr.paint()
        def tick():
            it.advance(None)
            win.queue_draw()
            GLib.timeout_add(max(it.get_delay_time(), 20), tick)
            return False
        first_delay = max(it.get_delay_time(), 20)

    win.connect("draw", draw)
    win.connect("destroy", Gtk.main_quit)
    win.show_all()
    GLib.timeout_add(first_delay, tick)
    GLib.timeout_add(700, kill_others)  # give the shell extension time to slot our window in first
    Gtk.main()

if __name__ == "__main__":
    main()

"""GUI to manage a GIF wallpaper library and set the active one (uses gifwall.player)."""
import os, shutil, subprocess, sys, gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0"); gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib

DATA = os.path.expanduser("~/.local/share/gifwall")  # all user data lives here, outside the package
LIB = os.path.join(DATA, "gifs")
CUR = os.path.join(DATA, "current.txt")
os.makedirs(LIB, exist_ok=True)

def stop():
    subprocess.run(["pkill", "-f", "gifwall.player"])

def apply(path):  # no stop(): the new player replaces the old one itself once it is on screen
    subprocess.Popen([sys.executable, "-m", "gifwall.player", path], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    open(CUR, "w").write(path)

def current():
    return open(CUR).read() if os.path.exists(CUR) else None

def thumb(pb):
    k = min(160 / pb.get_width(), 100 / pb.get_height())
    return pb.scale_simple(int(pb.get_width() * k), int(pb.get_height() * k), GdkPixbuf.InterpType.BILINEAR)

class Card(Gtk.FlowBoxChild):
    def __init__(self, path):
        super().__init__()
        self.path, self.timer = path, None
        self.ebox = Gtk.EventBox()  # EventBox needed: Image has no window to receive hover events
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, margin=6)
        try:  # animation loader copes with GIFs that new_from_file_at_scale rejects
            self.anim = GdkPixbuf.PixbufAnimation.new_from_file(path)
            self.img = Gtk.Image.new_from_pixbuf(thumb(self.anim.get_static_image()))
        except Exception:  # unreadable: keep listed so it can be deleted
            self.anim = None
            self.img = Gtk.Image.new_from_icon_name("image-missing", Gtk.IconSize.DIALOG)
        name = os.path.basename(path)
        on = path == current()
        self.label = Gtk.Label(ellipsize=3, max_width_chars=20)
        self.label.set_markup(f"<b>● {GLib.markup_escape_text(name)}</b>" if on else GLib.markup_escape_text(name))
        v.pack_start(self.img, False, False, 0); v.pack_start(self.label, False, False, 0)
        self.ebox.add(v); self.add(self.ebox)
        self.ebox.connect("enter-notify-event", self.play)
        self.ebox.connect("leave-notify-event", self.pause)

    def play(self, *_):
        if not self.anim or self.timer: return
        self.iter = self.anim.get_iter(None)
        def step():
            self.iter.advance(None)
            self.img.set_from_pixbuf(thumb(self.iter.get_pixbuf()))
            self.timer = GLib.timeout_add(max(self.iter.get_delay_time(), 40), step)
            return False
        self.timer = GLib.timeout_add(0, step)

    def pause(self, *_):
        if self.timer: GLib.source_remove(self.timer); self.timer = None
        if self.anim: self.img.set_from_pixbuf(thumb(self.anim.get_static_image()))

class App(Gtk.Window):
    def __init__(self):
        super().__init__(title="Gif Wallpaper", default_width=820, default_height=560)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(box)
        hb = Gtk.HeaderBar(title="Gif Wallpaper", show_close_button=True)
        self.set_titlebar(hb)
        for label, cb in (("Adicionar…", self.add_dialog), ("Parar", lambda b: (stop(), self.refresh()))):
            b = Gtk.Button(label=label); b.connect("clicked", cb); hb.pack_start(b)
        self.flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.SINGLE, max_children_per_line=6,
                                homogeneous=True, valign=Gtk.Align.START, margin=8)
        self.flow.connect("child-activated", lambda f, c: (apply(c.path), self.refresh()))
        self.flow.connect("button-press-event", self.on_click)
        self.flow.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new("text/uri-list", 0, 0)], Gdk.DragAction.COPY)
        self.flow.connect("drag-data-received", self.on_drop)
        self.empty = Gtk.Label(label="Biblioteca vazia — arraste GIFs para cá ou use “Adicionar…”", margin=40)
        sw = Gtk.ScrolledWindow(); sw.add(self.flow)
        box.pack_start(self.empty, False, False, 0); box.pack_start(sw, True, True, 0)
        self.refresh()

    def refresh(self):
        for c in self.flow.get_children(): self.flow.remove(c)
        names = sorted(n for n in os.listdir(LIB) if n.lower().endswith(".gif"))
        for n in names: self.flow.add(Card(os.path.join(LIB, n)))
        self.empty.set_visible(not names)
        self.show_all(); self.empty.set_visible(not names)

    def import_files(self, paths):
        for p in paths:
            if p.lower().endswith(".gif"): shutil.copy(p, LIB)
        self.refresh()

    def on_drop(self, w, ctx, x, y, data, info, time):
        uris = data.get_uris() or []
        self.import_files([GLib.filename_from_uri(u)[0] for u in uris])
        ctx.finish(True, False, time)

    def on_click(self, w, ev):
        if ev.button != 3: return False
        c = self.flow.get_child_at_pos(ev.x, ev.y)
        if not c: return False
        self.flow.select_child(c)
        m = Gtk.Menu()
        for label, cb in (("Definir como wallpaper", lambda _: (apply(c.path), self.refresh())),
                          ("Excluir", lambda _: self.delete(c.path))):
            i = Gtk.MenuItem(label=label); i.connect("activate", cb); m.append(i)
        m.show_all(); m.popup_at_pointer(ev)
        return True

    def add_dialog(self, _):
        d = Gtk.FileChooserDialog(title="Escolher GIFs", parent=self, action=Gtk.FileChooserAction.OPEN,
                                  select_multiple=True)
        d.add_buttons("Cancelar", Gtk.ResponseType.CANCEL, "Adicionar", Gtk.ResponseType.OK)
        f = Gtk.FileFilter(); f.set_name("GIF"); f.add_mime_type("image/gif"); d.add_filter(f)
        paths = d.get_filenames() if d.run() == Gtk.ResponseType.OK else []
        d.destroy(); self.import_files(paths)

    def delete(self, p):
        m = Gtk.MessageDialog(parent=self, message_type=Gtk.MessageType.QUESTION,
                              buttons=Gtk.ButtonsType.YES_NO, text=f"Excluir {os.path.basename(p)} da biblioteca?")
        ok = m.run() == Gtk.ResponseType.YES; m.destroy()
        if ok:
            if current() == p: stop(); os.remove(CUR)
            os.remove(p); self.refresh()

def main():
    w = App(); w.connect("destroy", Gtk.main_quit); Gtk.main()

if __name__ == "__main__":
    main()

#!/bin/bash
# Installs gifwall into its own venv and adds a menu entry. Re-run to upgrade. Use --autostart to run at login.
set -e
cd "$(dirname "$(readlink -f "$0")")"
DATA=~/.local/share/gifwall; VENV=$DATA/venv
/usr/bin/python3 -c "import gi; gi.require_version('Gtk','3.0')" 2>/dev/null ||
  { echo "Falta o GTK3 do sistema: sudo apt install python3-gi gir1.2-gtk-3.0"; exit 1; }
/usr/bin/python3 -m venv --system-site-packages "$VENV"  # system-site-packages: gi can't be pip-installed
"$VENV/bin/pip" install -q --upgrade pip  # old system pip ignores pyproject.toml
"$VENV/bin/pip" install -q --upgrade .
mkdir -p ~/.local/bin ~/.local/share/applications
ln -sf "$VENV/bin/gifwall" ~/.local/bin/gifwall
ln -sf "$VENV/bin/gifwall-player" ~/.local/bin/gifwall-player
cat > ~/.local/share/applications/gifwall.desktop <<D
[Desktop Entry]
Type=Application
Name=Gif Wallpaper
Comment=Wallpapers animados com GIFs
Exec=$VENV/bin/gifwall
Icon=preferences-desktop-wallpaper
Categories=Settings;GTK;
D
# clickable shortcut on the Desktop (GNOME needs +x and the "trusted" flag to allow launching)
D=$(xdg-user-dir DESKTOP 2>/dev/null || echo ~/Desktop)
if [ -d "$D" ]; then
  cp ~/.local/share/applications/gifwall.desktop "$D/"; chmod +x "$D/gifwall.desktop"
  gio set "$D/gifwall.desktop" metadata::trusted true 2>/dev/null || true
fi
# GNOME Shell layer extension: draws the player under the desktop icons (needs a shell restart once)
E=~/.local/share/gnome-shell/extensions/gifwall@local
mkdir -p "$E"; cp extension/gifwall@local/* "$E/"
# gnome-extensions lists system-default extensions too; write the full list so we don't override them
L=$(gnome-extensions list --enabled | grep -v '^gifwall@local$' | sed "s/.*/'&'/" | paste -sd, -)
gsettings set org.gnome.shell enabled-extensions "[${L:+$L, }'gifwall@local']"
echo "Reinicie o GNOME Shell uma vez: Alt+F2, digite r, Enter (ou faça logout/login)."
if [ "$1" = "--autostart" ]; then
  mkdir -p ~/.config/autostart
  cat > ~/.config/autostart/gifwall.desktop <<D
[Desktop Entry]
Type=Application
Name=Gif Wallpaper (restore)
Exec=sh -c 'f=$DATA/current.txt; [ -f "\$f" ] && exec $VENV/bin/gifwall-player "\$(cat \$f)"'
D
fi
echo "Pronto. Abra 'Gif Wallpaper' no menu ou rode: gifwall"

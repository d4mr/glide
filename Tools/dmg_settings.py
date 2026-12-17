# dmgbuild settings for Glide's disk image. Run by Tools/release.sh:
#   uvx dmgbuild -s Tools/dmg_settings.py -D app=<Glide.app> -D background=<bg.tiff> "Glide 1.2" out.dmg
# dmgbuild writes the window layout (.DS_Store) itself, so no Finder
# scripting and no Automation prompts. Layout matches Tools/dmg_background.swift.
import os

app = defines["app"]
files = [app]
symlinks = {"Applications": "/Applications"}
icon = os.path.join(app, "Contents/Resources/AppIcon.icns")
format = "ULMO"
filesystem = "APFS"

background = defines["background"]
window_rect = ((200, 160), (640, 400))
show_status_bar = False
show_tab_view = False
show_toolbar = False
show_pathbar = False
show_sidebar = False
default_view = "icon-view"
icon_size = 112
text_size = 13
arrange_by = None
icon_locations = {
    os.path.basename(app): (170, 196),
    "Applications": (470, 196),
}

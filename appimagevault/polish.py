"""Hand-written names and descriptions for popular apps. Everything else keeps the project's own text."""
import base64
import os
import re

from . import community

# repository id (lower case): (display name, plain description or None)
APPS = {
    "localsend/localsend": ("LocalSend", "Send files to nearby devices. An open-source alternative to AirDrop."),
    "laurent22/joplin": ("Joplin", "Write notes and to-do lists, with syncing across your devices."),
    "anomalyco/opencode": ("OpenCode", "An open-source AI coding agent."),
    "obsidianmd/obsidian-releases": ("Obsidian", "A note-taking app for linking your notes together."),
    "keepassxreboot/keepassxc": ("KeePassXC", "A password manager that keeps your passwords in an encrypted file."),
    "audacity/audacity": ("Audacity", "Record and edit audio."),
    "freecad/freecad": ("FreeCAD", "Design 3D models with this open-source parametric CAD program."),
    "bambulab/bambustudio": ("Bambu Studio", "Prepare models for 3D printing."),
    "azahar-emu/azahar": ("Azahar", "An open-source Nintendo 3DS emulator."),
    "agalwood/motrix": ("Motrix", "A download manager."),
    "4ian/gdevelop": ("GDevelop", "An open-source engine for making 2D, 3D and multiplayer games."),
    "ultimaker/cura": ("UltiMaker Cura", "Prepare models for 3D printing."),
    "heroic-games-launcher/heroicgameslauncher": ("Heroic Games Launcher", "A launcher for your GOG, Epic and Amazon games."),
    "aandrew-me/ytdownloader": ("ytDownloader", None),
    "bitwarden/clients": ("Bitwarden", "A password manager."),
    "nukeop/nuclear": ("Nuclear", "A streaming music player."),
    "beekeeper-studio/beekeeper-studio": ("Beekeeper Studio", "Browse and query SQL databases."),
    "4gray/iptvnator": ("IPTVnator", None),
    "arduino/arduino-ide": ("Arduino IDE", "Write code and upload it to Arduino boards."),
    "antimicrox/antimicrox": ("AntiMicroX", "Map game controller buttons to keyboard and mouse actions."),
    "aleksey-hoffman/sigma-file-manager": ("Sigma File Manager", None),
    "abdenasser/neohtop": ("NeoHtop", "A system monitor."),
    "betterdiscord/installer": ("BetterDiscord Installer", None),
    "upscayl/upscayl": ("Upscayl", "Enlarge and sharpen images using AI."),
    "appimage/appimagetool": ("appimagetool", "A tool for developers who package AppImages."),
    "benjamimgois/goverlay": ("GOverlay", "Set up gaming overlays on Linux."),
}
# Categories corrected by hand where the automatic guess is wrong
CATEGORIES = {
    "emudeck/emudeck-electron": "Games", "davidotek/protonup-qt": "Games", "4ian/gdevelop": "Developer",
    "localsend/localsend": "Internet", "heroic-games-launcher/heroicgameslauncher": "Games",
    "appimage/appimagetool": "Developer", "bitwarden/clients": "Security", "keepassxreboot/keepassxc": "Security",
    "obsidianmd/obsidian-releases": "Office", "laurent22/joplin": "Office", "betterdiscord/installer": "Internet",
    "bambulab/bambustudio": "Graphics", "ultimaker/cura": "Graphics", "upscayl/upscayl": "Graphics",
}
APPS.update({"emudeck/emudeck-electron": ("EmuDeck", "Set up game console emulators."),
             "davidotek/protonup-qt": ("ProtonUp-Qt", "Install and manage Proton and Wine versions for Steam and Lutris.")})
APPS.update({
    'rustdesk/rustdesk': ('RustDesk', 'Control another computer from anywhere. Open-source remote desktop.'),
    'neovim/neovim': ('Neovim', 'A text editor based on Vim, mainly used in a terminal.'),
    'flameshot-org/flameshot': ('Flameshot', 'Take screenshots and mark them up.'),
    'hluk/copyq': ('CopyQ', 'A clipboard manager that remembers what you copy.'),
    'freetubeapp/freetube': ('FreeTube', 'A privacy-focused app for watching YouTube.'),
    'cryptomator/cryptomator': ('Cryptomator', 'Encrypt your files before you store them in the cloud.'),
    'onlyoffice/desktopeditors': ('ONLYOFFICE', 'An office suite for documents, spreadsheets and presentations.'),
    'xournalpp/xournalpp': ('Xournal++', 'Take handwritten notes and mark up PDF files.'),
    'jgraph/drawio-desktop': ('draw.io', 'Draw diagrams and flowcharts.'),
    'marktext/marktext': ('MarkText', None),
    'sigil-ebook/sigil': ('Sigil', 'Edit EPUB e-books.'),
    'stellarium/stellarium': ('Stellarium', 'A planetarium that shows the night sky.'),
    'darktable-org/darktable': ('darktable', 'Organize and develop your photos.'),
    'mltframework/shotcut': ('Shotcut', 'Edit videos.'),
    'lmms/lmms': ('LMMS', 'Make music on your computer.'),
    'jannisx11/blockbench': ('Blockbench', 'Create low-poly 3D models.'),
    'mifi/lossless-cut': ('LosslessCut', 'Cut and join video and audio quickly without re-encoding.'),
    'prismlauncher/prismlauncher': ('Prism Launcher', 'Manage and play multiple Minecraft setups.'),
    'moonlight-stream/moonlight-qt': ('Moonlight', 'Play games streamed from another computer.'),
    'sunshinestream/sunshine': ('Sunshine', 'Stream games from this computer to Moonlight.'),
    'lizardbyte/sunshine': ('Sunshine', 'Stream games from this computer to Moonlight.'),
    'stenzek/duckstation': ('DuckStation', 'A PlayStation 1 emulator.'),
    'ppy/osu': ('osu!', 'A free rhythm game.'),
    'endless-sky/endless-sky': ('Endless Sky', 'Explore, trade and fight in space.'),
    'shiftkey/desktop': ('GitHub Desktop (Linux fork)', None),
    'httpie/desktop': ('HTTPie Desktop', None),
    'browser-use/desktop': ('Browser Use Desktop', None),
    'farion1231/cc-switch': ('CC Switch', None),
    'werwolv/imhex': ('ImHex', None),
    'pear-devs/pear-desktop': ('Pear Desktop', None),
    'hiddify/hiddify-app': ('Hiddify', None),
    'lyswhut/lx-music-desktop': ('LX Music', 'A music player. The project describes itself in Chinese.'),
    'qishibo/anotherredisdesktopmanager': ('Another Redis Desktop Manager', None),
    'sqlitebrowser/sqlitebrowser': ('DB Browser for SQLite', 'View and edit SQLite database files.'),
    'orcaslicer/orcaslicer': ('OrcaSlicer', None),
    'harbourmasters/shipwright': ('Ship of Harkinian', 'A fan-made PC port of Zelda: Ocarina of Time. You need your own copy of the game.'),
    'wezterm/wezterm': ('WezTerm', None),
    'koreader/koreader': ('KOReader', None),
    'espanso/espanso': ('Espanso', 'Type short codes that expand into longer text.'),
    'kopia/kopia': ('Kopia', None),
    'wekan/wekan': ('WeKan', None),
    'hovancik/stretchly': ('Stretchly', 'Reminds you to take breaks.'),
    'theassassin/appimagelauncher': ('AppImageLauncher', None),
})
CATEGORIES.update({
    "wezterm/wezterm": "Developer", "guardicore/monkey": "Security", "wekan/wekan": "Office",
    "werwolv/imhex": "Developer", "xonsh/xonsh": "Developer", "appimage/appimagekit": "Developer",
    "theassassin/appimagelauncher": "System", "jgraph/drawio-desktop": "Office", "rustdesk/rustdesk": "Internet",
    "neovim/neovim": "Developer", "storytold/wordcraft": "Office", "shiftkey/desktop": "Developer",
    "qishibo/anotherredisdesktopmanager": "Developer", "flameshot-org/flameshot": "Utilities",
    "hluk/copyq": "Utilities", "cryptomator/cryptomator": "Security", "dail8859/notepadnext": "Developer",
})
# Names that a project writes in lower case on purpose, so leave them alone
KEEP = {"appimagetool", "darktable", "conky", "xonsh", "nvtop", "bb", "qutebrowser", "imgui", "mpv"}
ACRONYMS = {w.lower(): w for w in ("AI", "API", "CLI", "GUI", "UI", "IDE", "PC", "SSH", "USB", "VPN", "PDF", "3D",
                                   "TV", "YT", "DLP", "Qt", "GTK", "KDE", "GPU", "CPU", "LLM", "MCP", "FTP", "RSS", "OS")}
TRAILING = {"appimage", "linux", "desktop", "app", "electron"}  # packaging words that are not part of a name
APPS.update({
    "komi-store/komi-store": ("Komi Store", "Browse and install apps from GitHub, Codeberg and Forgejo releases."),
    "xiaoyouchr/ghost-downloader-3": ("Ghost Downloader", "A download manager that also handles torrents and streams."),
})
APPS.update({
    "zen-browser/desktop": ("Zen Browser", None),
    "obs-rust/obs-studio": ("OBS Studio Rust (independent rewrite)",
                            "Describes itself as an independent rewrite of OBS Studio in Rust."),
    "nextcloud-releases/desktop": ("Nextcloud", "Keep files in sync with a Nextcloud server."),
    "rpcs3/rpcs3-binaries-linux": ("RPCS3", "A PlayStation 3 emulator."),
    "vencord/vesktop": ("Vesktop", None),
})
CATEGORIES.update({"rpcs3/rpcs3-binaries-linux": "Games", "nextcloud-releases/desktop": "Internet",
                   "vencord/vesktop": "Internet"})
CATEGORIES.update({"komi-store/komi-store": "System", "xiaoyouchr/ghost-downloader-3": "Internet"})
SHORTCODE = re.compile(r"^(?::[a-z0-9_+-]+:|[^\w\"'(\[])+", re.I)  # leading emoji and :tv: style codes


def tidy(text):
    return SHORTCODE.sub("", " ".join((text or "").split()))


GENERIC = {"desktop", "app", "apps", "releases", "client", "desktop-app", "desktop-client", "desktop-releases",
           "app-releases", "appimage", "linux", "electron", "gui"}


def own_name(app_id, name):
    """A repository called only "desktop" or "app" is better known by its publisher's name."""
    if name.lower() not in GENERIC:
        return pretty(name)
    owner = re.sub(r"[-_](desktop|releases?|apps?|hq|org|official|io|dev)$", "", app_id.split("/")[0], flags=re.I)
    return pretty(owner)


def pretty(name):
    """Turn a project code name such as `my-photo-tool` into `My Photo Tool`."""
    if name.lower() in KEEP or "." in name or " " in name:
        return name
    words = [w for w in re.split(r"[-_]+", name) if w]
    if len(words) == 1 and words[0] != name.lower():
        return name  # already written the way the project likes it
    while len(words) > 1 and words[-1].lower() in TRAILING:
        words.pop()
        if len(words) > 1 and words[-1].lower() == "for":  # "Tool for Linux" must not end in "for"
            words.pop()
    if not words:
        return name
    return " ".join(ACRONYMS.get(w.lower()) or (w[0].upper() + w[1:] if w == w.lower() else w) for w in words)


ICONS = os.path.join(community.ROOT, "icons")


ICON_TYPES = community.ICON_TYPES


def icon_file(app_id):
    """Path of the bundled icon for an app, or None."""
    base = os.path.join(ICONS, app_id.lower().replace("/", "__"))
    return next((base + ext for ext in ICON_TYPES if os.path.isfile(base + ext)), None)


def bundled_icon(app_id):
    """An app's own icon shipped with AppImage Vault, used instead of the publisher's profile picture."""
    path = icon_file(app_id)
    if not path:
        return None
    with open(path, "rb") as f:
        return f"data:{ICON_TYPES[os.path.splitext(path)[1]]};base64," + base64.b64encode(f.read()).decode()


# Projects that package other people's apps. A repository named after the format is treated the same way.
REPACKERS = {"pkgforge-dev", "ivan-hc"}
REPACKS = {"zydou/chrome-linux"}  # single projects the naming rules miss
FORMAT_PROJECTS = {"appimage", "appimagecommunity", "theassassin", "probonopd"}  # make the format and its tools
PACKAGING_NAME = re.compile(r"[-_.]app-?images?([-_]?\d+)?$", re.I)
UNOFFICIAL = re.compile(r"\bunofficial\b|非官方", re.I)


def is_community_build(app_id):
    """True when the project looks like someone's packaging of an app, not the app developer's own."""
    owner, repo = app_id.split("/", 1)
    owner = owner.lower()
    if app_id.lower() in REPACKS:
        return True
    return owner not in FORMAT_PROJECTS and (owner in REPACKERS or bool(PACKAGING_NAME.search(repo)))


def apply(catalog):
    submissions, blocked = community.load(), community.blocked()
    catalog["apps"] = [a for a in catalog["apps"] if a["id"].lower() not in blocked]
    for app in catalog["apps"]:
        name, desc = APPS.get(app["id"].lower(), (None, None))
        app["name"] = name or own_name(app["id"], app["name"])
        app["app_icon"] = bundled_icon(app["id"]) or app.get("app_icon")
        entry = submissions.get(app["id"].lower())
        app["beta"] = community.BETA_NOTE if entry and entry.get("beta") else None
        app["by_developer"] = bool(entry) and community.submitted_by_owner(entry)
        if entry:  # reviewed details take the place of automatic ones
            app["name"], app["desc"], app["category"] = entry["name"], entry["description"], entry["category"]
        app["community_build"] = not entry and is_community_build(app["id"])
        app["unofficial"] = bool(UNOFFICIAL.search(app["desc"] or ""))
        app["desc"] = desc or tidy(app["desc"])
        app["category"] = CATEGORIES.get(app["id"].lower(), app["category"])
    names = {}
    for app in catalog["apps"]:
        names.setdefault(app["name"].lower(), []).append(app)
    for group in names.values():  # same name from different publishers: say so
        for app in group:
            app["namesakes"] = [a["id"] for a in group if a is not app]
            others = max((a.get("stars", 0) for a in group if a is not app), default=0)
            # the card label is left off a clear original; its app page still lists the others
            app["shared"] = bool(app["namesakes"]) and app.get("stars", 0) < max(10 * others, 1000)
    return catalog

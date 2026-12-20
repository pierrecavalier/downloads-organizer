"""Default settings and constants."""

SMALL_THRESHOLD_MB = 20      # < 20 MB  -> small file
LARGE_THRESHOLD_MB = 500     # > 500 MB -> large file or folder
INACTIVE_DAYS = 30           # large file/folder unused for 30 days -> deleted
INSTALLER_DAYS = 30          # installer (any size above "small") unused for 30 days -> deleted
SIMILARITY = 0.80            # 0..1, how alike two titles must be to be grouped

SMALL_FILES_DIR = "Small files"
LOG_FILE = ".downloads_organizer_log.json"
FALLBACK_TRASH_DIR = "_Organizer_Trash"

# Installer packages / setup programs (Linux, Windows, macOS)
INSTALLER_EXTENSIONS = {
    ".deb", ".rpm", ".appimage", ".snap", ".flatpak", ".flatpakref",
    ".sh", ".run", ".bin",
    ".exe", ".msi", ".msix", ".msixbundle", ".appx",
    ".dmg", ".pkg",
}

# Downloads in progress / files never to touch
IGNORED_EXTENSIONS = {".part", ".crdownload", ".tmp", ".download", ".partial", ".!ut", ".opdownload"}
# Compared in lowercase; includes the app's own folders (and the old French version's)
IGNORED_NAMES = {"desktop.ini", "thumbs.db", LOG_FILE,
                 SMALL_FILES_DIR.lower(), FALLBACK_TRASH_DIR.lower(), "fichiers légers"}

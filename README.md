# Downloads Organizer

A small app (Linux and Windows) to tidy up your Downloads folder:

- **Small files** (< 20 MB) are gathered into `Small files/`, and put into a subfolder
  when several have a similar title
  (`Annual report.pdf`, `Annual report (1).pdf`, `annual_report_v2.docx` → `Annual report/`).
- **Installers** (`.deb`, `.rpm`, `.AppImage`, `.sh`, `.exe`, `.msi`, `.dmg`…) of 20 MB or more,
  unused for 30 days, are moved to the trash.
- **Large files and large folders** (> 500 MB) unused for 30 days are moved to the trash.
  A folder counts as used when anything inside it was opened or changed.
- **Identical numbered copies** (`report (1).pdf`, `package (2)`…) go to the trash, whatever their size or age,
  but only when their content is exactly the same as another copy (checked byte by byte, folders included).
  The copy without a number is kept, otherwise the lowest number. Copies that differ are left alone.
  This is checked at the top of Downloads and in every folder inside `Small files`
  (items are only compared with others in the same folder).
  Turn this off with the checkbox or `--keep-duplicates`.
- With the "Delete permanently" box checked, they are deleted instead of going to the trash.
- Medium-sized, recent, hidden and in-progress items (`.part`, `.crdownload`, `.tmp`…) are left alone,
  as are the app's own `Small files` and `_Organizer_Trash` folders.

Every threshold can be changed in the window. Nothing changes until you click **Apply**,
and **Undo last run** puts the moved files back where they were.

## Running it

You only need Python 3.8 or newer (tkinter is included).

- **Linux**: `python3 launch.pyw` (if tkinter is missing: `sudo apt install python3-tk`)
- **Windows**: double-click `launch.pyw`.
  Recommended: `py -m pip install send2trash` to use the real Recycle Bin.
  Without it, large files go to `_Organizer_Trash` inside Downloads, which you empty yourself.

Or, from this folder: `python3 -m downloads_organizer`.

### Install as a command (optional)

```
pip install .              # adds the `downloads-organizer` and `downloads-organizer-gui` commands
pip install ".[trash]"     # with send2trash
```

## Console mode

```
python3 -m downloads_organizer --cli                 # preview
python3 -m downloads_organizer --cli --apply         # make the changes
python3 -m downloads_organizer --cli --undo          # undo the last run
python3 -m downloads_organizer --cli --small 10 --large 1000 --days 180 --installer-days 14
```

Console mode can run as a scheduled task (cron on Linux, Task Scheduler on Windows).

## Project layout

```
downloads-organizer/
├── launch.pyw                  # double-click launcher
├── pyproject.toml
├── README.md
├── downloads_organizer/
│   ├── __main__.py             # command-line options, window or console
│   ├── config.py               # default thresholds, names, ignored extensions
│   ├── analysis.py             # scans the folder and builds the plan (changes nothing)
│   ├── grouping.py             # title cleanup and similarity grouping
│   ├── duplicates.py           # identical "(1)", "(2)" copies
│   ├── operations.py           # applies the plan, log file, undo
│   ├── system.py               # Downloads folder and trash, per OS
│   ├── utils.py                # sizes, dates, free file names
│   └── ui/
│       ├── cli.py              # console mode
│       └── gui.py              # tkinter window
└── tests/
    ├── test_duplicates.py
    ├── test_grouping.py
    └── test_operations.py
```

Tests: `python3 -m unittest` from this folder.

## About "unused"

"Last used" is the most recent of the last access and last modification dates.
Some systems don't update the access date reliably: always check the list before applying.

## License

MIT, see [LICENSE](LICENSE).

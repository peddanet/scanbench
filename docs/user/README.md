# scanbench user guide

Back to: [Documentation home](../README.md)

The complete user documentation in one page. Terms are explained in the
[glossary](../glossary.md).

## Contents

1. [Overview](#1-overview)
2. [Installation](#2-installation)
3. [Starting, commands and files](#3-starting-commands-and-files)
4. [Choosing the scanner](#4-choosing-the-scanner)
5. [Scanning documents](#5-scanning-documents)
6. [Scanning photo albums](#6-scanning-photo-albums)
7. [Printing](#7-printing)
8. [Updating](#8-updating)
9. [Troubleshooting](#9-troubleshooting)
10. [Settings and presets](#10-settings-and-presets)
11. [References](#11-references)

## 1. Overview

| Tab or function | What it does |
|---|---|
| Documents | scan from flatbed or feeder, one or both sides; arrange pages; save as PDF in five sizes; print |
| Photo album | scan the full A4 glass; find every photo; check and correct the frames; save each photo straightened as PNG or JPEG; print |
| Printing | every CUPS printer with all options of its driver, e.g. photo tray or CD/DVD tray |
| Updates | every release in its own environment; an open window switches when it is idle |

![Photo-album tab with a selected frame and its grips](img/photo-frame-editor.png)

The screenshots show the real program with simulated scanner input from
copyright-free sample photos ([sources](img/samples/SOURCES.md)).

## 2. Installation

scanbench installs per user into its own virtual environment. Only the system
packages need administrator rights.

### 2.1 System packages

~~~bash
sudo apt install sane-utils sane-airscan ghostscript cups-client
~~~

| Package | Provides | Needed for |
|---|---|---|
| `sane-utils` | `scanimage`, the SANE command line program scanbench calls | scanning (required) |
| `sane-airscan` | SANE backend for network scanners (eSCL, WSD) | network scanners |
| `ghostscript` | `gs` | reduced PDF sizes (optional; without it only lossless PDFs) |
| `cups-client` | `lp`, `lpstat`, `lpoptions` | printing (optional; usually installed) |

Privilege: `sudo` from your user context, because packages are written below
`/usr`; a root shell is not needed. Package names are those of Debian and
Ubuntu (including Pop!_OS). The Python libraries (Qt, OpenCV, NumPy, Pillow,
img2pdf, tomli-w) come with `install.sh` into the release environment.

### 2.2 Install a release

~~~bash
curl -fsSLO https://raw.githubusercontent.com/peddanet/scanbench/main/install.sh
less install.sh
bash install.sh
~~~

| Line | What it does | Privilege |
|---|---|---|
| 1 | downloads the installer; `-f` fail on HTTP errors, `-sS` quiet but show errors, `-L` follow redirects, `-O` keep the file name | normal user |
| 2 | lets you read the script before running it | normal user |
| 3 | finds the newest release tag, creates `venvs/X.Y.Z`, installs, checks the version, switches the link `venv`, links the launcher, adds the desktop entry | normal user; writes only below your home directory |

A specific release: `bash install.sh v0.2.1`.

### 2.3 Where the installation goes

scanbench follows the
[XDG Base Directory Specification](https://specifications.freedesktop.org/basedir-spec/latest/):
each kind of file goes to the base folder of its category, then to a
`scanbench` folder there (section 3 lists every file). The base folders come
from the variables `XDG_CONFIG_HOME`, `XDG_STATE_HOME`, `XDG_DATA_HOME` and
`XDG_CACHE_HOME`; unset (the normal case) they are `~/.config`,
`~/.local/state`, `~/.local/share` and `~/.cache`.

| Variable | Default | Meaning |
|---|---|---|
| `SCANBENCH_BIN` | `~/.local/bin` | directory of the `scanbench` launcher link |

Each release gets its own venv, `~/.local/share/scanbench/venvs/X.Y.Z`; the
link `venv` names the active one. A running scanbench keeps its own files
while a newer release is installed next to it; the active and the previous
release are kept.

**Older installations:** releases up to 0.3.x could keep everything in one
folder (`SCANBENCH_HOME`, e.g. `~/scripts/scanbench.d`). This variable is no
longer used. On its first start a new release moves settings, logs,
sessions, patch archives, privacy lists and the update lock from such a
folder (and from `~/.local/share/scanbench/config` and `logs`, written by
older menu entries) into the XDG folders. It never overwrites a file, reports
every move on the terminal and in
`~/.local/state/scanbench/logs/layout-move.log`, and removes folders it
emptied. Installed releases (`venvs/`) are not moved - install the release
again with `install.sh`, then delete the old folder; the cache is not moved
either (it is rebuilt).

### 2.4 Launcher entry

`install.sh` runs `scanbench install-desktop`, which writes
`~/.local/share/applications/io.github.peddanet.scanbench.desktop` and the
icon `~/.local/share/icons/hicolor/scalable/apps/io.github.peddanet.scanbench.svg`.
The entry starts `<installation>/venv/bin/scanbench`, a link that stays valid
across releases. `scanbench uninstall-desktop` removes both files.

### 2.5 Uninstall

~~~bash
scanbench uninstall-desktop
rm -r ~/.local/share/scanbench
rm ~/.local/bin/scanbench
~~~

Normal user, everything is in your home directory. Adjust the last path if
you set `SCANBENCH_BIN`. Settings in `~/.config/scanbench`, logs in
`~/.local/state/scanbench` and the cache in `~/.cache/scanbench` stay unless
you delete them too.

## 3. Starting, commands and files

Start from the application menu, or with `scanbench` in a terminal. The status
bar shows the version; **scanbench > About scanbench** shows it as well.

| Command | Purpose |
|---|---|
| `scanbench` or `scanbench gui` | start the graphical interface |
| `scanbench doctor` | version, directories, external programs; exit status 1 if a required program is missing |
| `scanbench devices [--test]` | scanners with sources, modes, resolutions; `--test` adds SANE's virtual scanner |
| `scanbench printers` | CUPS printers, the default printer, driver options |
| `scanbench install-desktop` / `uninstall-desktop` | add or remove the launcher entry |
| `scanbench update` | install a newer release; maintainer: then apply and release delivered patch archives ([section 8](#8-updating)) |
| `scanbench publish` | maintainer: first publication on GitHub |
| `scanbench --version` | print the version |

All commands run as normal user.

| Content | Location (XDG default) | Category |
|---|---|---|
| Settings and presets | `~/.config/scanbench` | configuration |
| Logs: `scanbench.log` (start, end, every status text, errors with traceback; rotated at 1 MB, 5 files), `crash.log` (call stacks after a hard crash), `layout-move.log` (moves from an older installation) | `~/.local/state/scanbench/logs` | state |
| Lock against two updates at the same time | `~/.local/state/scanbench/update.lock` | state |
| Saved document projects (`documents/<name>/`) and the handover to a new release | `~/.local/share/scanbench/sessions` | data |
| Installed releases | `~/.local/share/scanbench/venvs/X.Y.Z`, active one linked as `venv` | data |
| Applied patch archives | `~/.local/share/scanbench/releases` | data |
| Raw scans of the running session, deleted on exit | `~/.cache/scanbench/session-*` | cache |
| Scanners and their options from the last run (`devices.json`; may be deleted, it is rebuilt) | `~/.cache/scanbench` | cache |

Back up `~/.config/scanbench`, `~/.local/state/scanbench` and
`~/.local/share/scanbench` without `venvs/` (install releases again with
`install.sh`); the cache needs no backup.

## 4. Choosing the scanner

The bar above the tabs lists every scanner SANE can reach. Sources, colour
modes and resolutions in both tabs follow the selected scanner.

Searching takes several seconds with network scanners, so scanbench does not
wait for it:

- At start the bar shows at once the scanners of the last run, with the last
  used one selected and its remembered options; you can scan right away. The
  status bar says "… known from the last run; searching in the background".
- The search runs in the background. Its result replaces the list; the
  selected scanner stays selected. A scanner that is no longer found is
  named in the status bar.
- If you choose a scanner before the search has finished, scanbench reads its
  options at once; this also checks that it can be reached ("Scanner not
  reachable: …" otherwise).
- **Search scanners** searches again and reads the options of the selected
  scanner anew (e.g. after a firmware update).

Without hardware, try SANE's virtual scanner (normal user, this start only):

~~~bash
SCANBENCH_TEST_DEVICE=1 scanbench
~~~

## 5. Scanning documents

![Documents tab](img/documents-tab.png)

### 5.1 Settings

| Setting | Choices | Notes |
|---|---|---|
| Source | Flatbed · Feeder, one side · Feeder, both sides | only what the scanner offers |
| Colour | Color · Gray · Black and white | black and white (line art) gives the smallest files for text |
| Resolution | as offered, e.g. 75 to 1200 dpi | 300 dpi for documents, 150 dpi for screen reading |
| Paper | A4 · A5 · A6 · Letter | limited to the scanner's maximum area |

### 5.2 Scan and arrange

| Action | How |
|---|---|
| scan | **Scan**: one page from the flatbed, or every sheet in the feeder |
| more pages | **Scan** again; new pages are appended |
| turn a page | select it, **Rotate left/right**, or right-click: 90°, 180° |
| reorder | **Move up / Move down** |
| remove | **Delete page** or right-click > Delete page |
| start over | **Start new document** |
| keep the raw pages for later | **Save project ...**: a name; the pages are kept unchanged with order and rotation |
| continue later | **Open project ...**: choose a saved project; it replaces the current pages (asks first if they are not saved) |

Rotations are applied when saving, so editing never degrades the scan.

**Projects:** saving a project is optional. It keeps the raw scans as the
scanner delivered them, with order, rotation and resolution, in
`~/.local/share/scanbench/sessions/documents/<name>/`; saving under the same
name again replaces it after a question. Names may contain letters (also
umlauts), digits, spaces, `-` and `_`; `/` becomes `-`. After **Save PDF ...**
scanbench asks whether to start a new document; "No" keeps the pages.

**Two-sided with the feeder (Feeder, both sides):** the Canon PIXMA feeder
delivers every back side upside down. scanbench turns the back sides by 180°
at once (setting **Back sides** in the section *Feeder*; "as scanned" turns
nothing). The turn is a normal page rotation: the thumbnails show it, and a
single page can be turned back by hand.

**Two-sided without a duplex feeder (manual duplex):** scan the stack, turn it
over without re-sorting, scan again, then **Merge fronts + backs**. The runs
are interleaved into reading order; both must have the same number of sheets.

### 5.3 Save as PDF

| PDF size | Ghostscript preset | Typical use |
|---|---|---|
| Original (lossless) | none | archive; pages embedded unchanged with img2pdf |
| Screen (72 dpi) | `/screen` | smallest file, screen only |
| E-book (150 dpi) | `/ebook` | e-mail, reading on screen (default) |
| Printer (300 dpi) | `/printer` | printing |
| Prepress (300 dpi, best) | `/prepress` | printing with the highest quality |

Every reduced size is made from the lossless original. If a reduction would
not be smaller (possible with black-and-white pages), the lossless file is
kept. **Print ...** prints the lossless pages ([section 7](#7-printing)).

## 6. Scanning photo albums

### 6.1 Placing the photos

- Up to four photos fit on the A4 glass, e.g. three 10 x 15 cm landscape
  photos and one portrait photo, or three postcards.
- A few millimetres between the photos help, but photos lying edge to edge
  are separated as well: along a light seam, or along the edge line between
  two photos of a standard size (9 x 13, 10 x 15, postcard A6, 13 x 18 cm).
- Skewed or 90-degree turned photos are detected. Close the lid.

### 6.2 Settings

| Setting | Default | Notes |
|---|---|---|
| Colour | Color | Gray for black-and-white photos |
| Resolution | 600 dpi | 300 dpi for small prints, 600 dpi for archiving |
| Format | PNG (lossless) | JPEG (quality 92) is about a tenth of the size |
| Album | `~/Pictures/scanbench-album` | remembered across restarts |
| Fit frames to photo sizes | on | frames within 6 % of 9 x 13, 10 x 15, postcard A6 or 13 x 18 cm get exactly that size, but never grow by more than 1 mm per side (that would show the lid) |
| Keep full-page scans | off | also stores the whole page in `scans/` |

### 6.3 Preview first, then scan only the photos

High resolutions take long for the whole glass (a full A4 page at 1200 dpi
takes minutes). The fast way:

| Step | Button | What happens |
|---|---|---|
| 1 | **Preview scan** | the whole glass at the lowest resolution of at least 75 dpi; the photos are found |
| 2 | correct the frames | as in [section 6.4](#64-check-and-correct-the-frames); delete or draw frames |
| 3 | **Scan photos** | only the area around all frames (plus 3 mm) at the chosen resolution; the frames are taken over |
| 4 | **Confirm N photo(s)** | as in [section 6.5](#65-confirm-and-continue) |

Every photo page starts with the preview scan (decision D10); the whole
glass is never scanned at full resolution. A preview cannot be confirmed.

**Progress:** while scanning, the image builds up in the preview and the
status bar shows a progress bar and e.g. `Page 1 of 1 · 45 % · 0:12 · about
0:15 left`; in the feeder the page count is `Page 3 of ?`.

**Cancel:** while a job runs, **Cancel (Esc)** appears below the scan buttons
of the tab (and in the status bar); the **Esc** key does the same.

| Job | What Cancel does |
|---|---|
| scan (flatbed, feeder, preview, Scan photos) | stops `scanimage`; pages already scanned from the feeder are kept |
| Detect again | the running detection finishes, its result is discarded; the previous frames stay |
| Confirm (saving photos) | stops before the next photo; saved photos stay in the album, the frames not yet saved keep waiting and **Confirm** saves only those |
| Save PDF, Print | cannot be cancelled (they take seconds) |

The status bar then says e.g. `Cancelled - Saved 1 photo(s); 1 still waiting`.

| Scanner backend | Resolutions | Note |
|---|---|---|
| `pixma` (USB or network) | up to 2400 dpi | the preview is worth it from 600 dpi on |
| `airscan` (eSCL) | usually 150, 300, 600 dpi | the backend decides what it offers |

### 6.4 Check and correct the frames

![Frame editor with toolbar](img/photo-frame-editor.png)

After a scan every found photo has a blue frame with its number in a blue box
at the top-left corner (the number of the photo in this scan, also used in
`album.json`) and an arrow pointing to the side that becomes the top. The
sides are placed on the photo edges at full resolution: lid colour, a light
strip up to 1.5 mm and the grey shadow line along an edge are left outside.
A print border that clearly differs from the lid (grey, coloured) stays part
of the photo; a white or cream border close to the lid colour cannot be told apart
from the lid and may be left outside, as with prints 1 and 3 in the picture
above. Then drag the side grips outwards, or use **Exact values ...**.

Every command below changes **only the selected frame**; each photo has its
own size, skew and turn.

**Toolbar above the preview.** Each button shows a symbol and its name; the
standard ones (undo, zoom, previous/next) come from your desktop's icon theme,
the others are drawn by scanbench. A narrow window puts the buttons on two
rows.

| Button | Key | Effect |
|---|---|---|
| Undo / Redo | Ctrl+Z / Ctrl+Shift+Z | step back and forth through frame changes; a new scan starts a new history |
| Zoom in / Zoom out | Ctrl++ / Ctrl+-, or Ctrl + mouse wheel | magnify the preview, up to 16 x |
| Fit / 100 % | Ctrl+0 / Ctrl+1 | whole scan / one scan pixel per screen pixel |
| Draw frame | D (Esc stops) | drag on the scan to draw a new frame (at least 5 mm), e.g. when a photo was not found |
| Horizontal guide / Vertical guide | H / V | magenta dashed line to align frames; drag it into place. Quicker, as in GIMP: press the mouse on the ruler at the top (horizontal guide) or on the left (vertical guide) and drag the line onto the scan; released outside the scan it is not kept |
| Remove guides | | removes all guides; a single guide: drag it out of the scan or right-click > Remove guide |
| Exact values ... | E | width, height (mm, 0.1 steps), skew (0.1° steps) and turn of the selected frame |
| Previous photo / Next photo | PgUp / PgDown | select the frame with the next lower / higher number and show it |

**Rulers.** Along the top and the left edge of the preview, in centimetres
from the top-left corner of the scan; they follow zoom and scrolling. Several
guides pulled out of them show at a glance whether the frames sit straight
on the photos.

**Mouse and keyboard on a frame**

| You want to | Do this |
|---|---|
| see the values of a frame | click it; the line below the preview shows size, skew and orientation, e.g. `Frame 2: 100 x 70 mm, skew -0.8°, saved as framed` |
| move a frame | drag it, or arrow keys: one screen pixel (with Shift ten); zoom in for finer steps, down to one scan pixel |
| resize a frame | drag a white grip on a side or corner; the opposite side stays |
| rotate a frame freely | drag the orange grip above the top edge; hold Shift for 0.5° steps; `+` / `-` turn by 0.1° |
| turn the saved photo by 90° or 180° | right-click > Rotate 90° clockwise / counter-clockwise / 180° |
| remove the skew | right-click > Align horizontally (remove skew) |
| give it an exact photo size | right-click > Fit to size > 9 x 13 cm ... |
| delete a frame | right-click > Delete frame, or the Delete key |
| add a frame | **Draw frame**, or right-click on free space > Add frame here > size, or Add frame: whole page |
| join frames (one photo was split by mistake) | select both (Ctrl + click), right-click > Merge 2 selected frames |
| split a frame (two photos were found as one) | right-click > Split into top and bottom, or Split into left and right; then adjust each half |
| add a frame next to or on top of another | right-click on a frame or on free space > Add frame here > size |
| type exact values | right-click > Exact values ..., or **E** |

The orange grip marks the top of the frame: if you rotate a frame so that the
grip points to the right, the photo is saved turned accordingly. The result is
always a straight rectangle: photos are only rotated, never distorted into a
trapezoid.

### 6.5 Confirm and continue

**Confirm N photo(s)** cuts, straightens and saves the photos as
`photo-0001.png`, `photo-0002.png` ...; numbering continues after the highest
number already in the album. Then put the next page on the glass. **Discard
scan** throws a scan away; **Detect again** repeats the detection, e.g. after
switching the size fitting off.

~~~text
album/
  photo-0001.png ...   the photos, numbered in scan order
  album.json           per photo: file, source scan, resolution, frame
  scans/               full-page scans (only with "Keep full-page scans")
~~~

![A flatbed scan and the photos saved from it](img/photo-album-result.png)

**Print saved photos ...** prints the photos of the last confirmed page with
"Scale to fit the page" preselected.

## 7. Printing

scanbench prints through CUPS, the printing system of Linux desktops. Check
what scanbench sees (normal user):

~~~bash
scanbench printers
~~~

| Field of the print dialog | Meaning |
|---|---|
| Printer | all CUPS queues; the default printer is preselected |
| Copies | 1 to 99 |
| Scale to fit the page | `-o fit-to-page`; preselected for photos |
| Driver options | one choice per option of the driver (PPD), important ones first: paper source (`InputSlot`), media type, page size, colour, quality, duplex; readable names instead of driver keywords (the keyword is the tooltip) |

![Print dialog with example driver options](img/print-dialog.png)

Only options you change are sent; everything else keeps the printer defaults.

| Job | Paper source | Media type | Page size |
|---|---|---|---|
| document on A4 | cassette or automatic | plain paper | A4 |
| photo 10 x 15 cm | photo tray or rear tray | glossy photo paper | 10x15 / 4x6 |
| printable CD/DVD | CD/DVD tray | printable disc | disc size of the driver |

The choices come from the printer driver; scanbench shows them with readable
names: `4x6.Borderless` becomes "Photo 10 x 15 cm (4 x 6 in), borderless",
`ByPassTray` "Rear tray (manual feed)", `DuplexNoTumble` "Two-sided, flip on
long edge (book)". Photo sizes (9 x 13, 10 x 15, 13 x 18, 20 x 25 cm,
postcard) are listed below the other sizes, after a separator.

**Paper white (documents, on by default):** the paper of a scan is never
pure white but light grey or cream; printed, that tone forms a faint area that
ends at the printer's margin like a frame. With **Output > Paper white** each
page is corrected when it is saved or printed: the paper tone (the brightness
reached by 90 % of the page) becomes pure white, every colour channel is scaled
accordingly, which also removes a colour cast. Pages whose "paper" is darker
than a medium grey (photos, dark pages) and line art stay unchanged. Switch it
off if very faint pencil marks must be kept.

**Two-sided printing of documents:** every page of the PDF has exactly the
paper size chosen for scanning (e.g. A4); the scan is fitted into it without
loss. The choice "2-Sided Printing" is always sent to the printer, also as the
standard `sides` value. (Up to 0.3.2 the pages kept the scanned size, which
differs slightly between front and back sides of a duplex scan, and the
choice was only sent when it differed from the printer's default; the MX925
with the Gutenprint driver then printed every back side on a new sheet,
turned by 180°.)

A CD/DVD tray is only offered if the installed driver supports it; the
driverless IPP Everywhere queue often has fewer options than the
manufacturer's driver. If the driver has no disc tray, the dialog says so
below the options. Templates such as `Custom.WIDTHxHEIGHT` are not offered,
because they cannot be sent as they are.

**PIXMA MX92x with the driverless queue:** the sources are `Auto`, `Top`
(upper cassette) and `Bottom` (lower cassette); there is no CD/DVD tray. The
upper cassette takes 10 x 15 and 13 x 18 cm photo paper; with **Automatic**
the printer takes photo paper from it when one of these sizes is chosen, so
choosing the size is enough
([Canon manual: paper sources](https://ij.manual.canon/ij/webmanual/Manual/W/MX920%20series/EN/BG/Bg-Loading1100.html)).

Which choices your driver has (normal user, reads only):

~~~bash
lpoptions -p QUEUE -l
~~~

## 8. Updating

### 8.1 Install a newer release

~~~bash
scanbench update
~~~

Normal user. Step 1 of the update compares the installed release with the
newest tag `vX.Y.Z` of the repository (`git ls-remote`, no download) and
installs a newer one with `install.sh` of the clone. Without a clone it names
the command instead; the same works by hand:

~~~bash
bash ~/Projects/scanbench/install.sh
~~~

Each release goes into its own `venvs/X.Y.Z`; the link `venv` is switched in
one atomic step. The active and the previous release are kept. An
unreachable repository only skips step 1.

### 8.2 A running window switches by itself

| Situation | Behaviour |
|---|---|
| update started from this window (**scanbench > Update ...**) | switches automatically when done |
| update installed from a terminal or another window | asks "Switch to it now?" |
| a scan, save or print job runs | waits and switches when the job is done; a bar above the tabs says so and offers **Switch now**, which cancels the job and switches at once |

**The open work is handed over:** the new window selects the same scanner,
opens the same tab and shows the photo scan waiting for confirmation (with
its frames) and the pages of the unsaved document. The raw scans are copied
to `sessions/handover/` below the installation directory (or
`~/.local/share/scanbench/sessions/handover/`) and removed once the new window
has taken them over. The window title and the right end of the status bar
show the running version.

A window started from a git clone (source checkout) never switches.

### 8.3 Maintainer: release delivered patches

Step 2 of `scanbench update` needs the clone (`~/Projects/scanbench`, or
`--clone DIR`) with `tools/release.sh`. It takes the patch archives
`scanbench-feature-<name>.tar.gz` and `scanbench-hotfix-<name>.tar.gz` from
`~/Downloads`, oldest first. Each archive holds the patches and `patch.info`
(branch, base branch, expected trees, release part, message). For each one the
update asks once, e.g.

~~~text
feature/update-two-step apply and publish as minor? [y/N]
~~~

and after `y`: checks that the base branch equals `origin` and has the tree
the patches were built on, creates the branch, applies the patches
(`git am`), checks the resulting tree and hands over to
`tools/release.sh <part> -m "<message>" --yes` (`release=none`:
`tools/release.sh --merge-only --yes`). The release script runs the gates, the
pull request checks on GitHub, the release, the same-code check and the
installation ([CONTRIBUTING](../../CONTRIBUTING.md#integrating-and-releasing-toolsreleasesh)).
**scanbench > Update ...** runs `scanbench update --yes` and shows its output
in a log window with a progress bar.

| Situation | What the update does by itself |
|---|---|
| several archives | applied oldest first; archives with `release=none` one after the other; the run ends after the first archive that releases, because the next one is built on its result (run the update again) |
| an archive applied before (by hand or by an earlier run) | its result tree is already on `origin`: no question, no check, it is moved and listed as `applied before` |
| browser copies (`… (1).tar.gz`) | the newest copy is used, older ones are moved away |
| a check fails | the update stops with `STOP: …` before anything is pushed; a branch it created for patches that do not apply is removed again |
| `tools/release.sh` fails | the archive stays in `~/Downloads`; after a cause outside the code (network, GitHub) continue with `scanbench update --resume`, otherwise undo the local release with `scanbench update --abandon`, fix and run again |
| archives `scanbench-X.Y.Z-patch-N.tar.gz` of scanbench 0.3 | of an installed version: moved away; of a newer version: refused (old format) |
| used and old files | moved to `<installation>/releases`; a file of the same name there is kept as `<name>.~1~`; nothing is deleted, each move is printed |

| Option | Meaning |
|---|---|
| `-y`, `--yes` | apply every archive without asking |
| `--list` | only show the installed and the newest release and the archives |
| `--resume` / `--abandon` | continue / undo an interrupted release (`tools/release.sh --resume` / `--abandon`); `--resume` then continues the update |
| `--clone DIR` | git clone (default `$SCANBENCH_CLONE` or `~/Projects/scanbench`) |
| `--downloads DIR` | folder with the archives (default `~/Downloads`) |

`SCANBENCH_REPO` replaces the repository URL of step 1 (as in `install.sh`).
`scanbench publish` does the first publication once. Normal user for both:
`git` and `gh` act with your GitHub login. Details:
[release process](../developer/release-process.md), [CI](../developer/ci.md).

## 9. Troubleshooting

**First step**, normal user:

~~~bash
scanbench doctor
~~~

It shows version, directories and every external program with its location
or the package to install.

**After a crash or an error**, send the end of the logs (normal user, reads
only):

~~~bash
tail -n 80 "${XDG_STATE_HOME:-$HOME/.local/state}/scanbench/logs/scanbench.log"
tail -n 80 "${XDG_STATE_HOME:-$HOME/.local/state}/scanbench/logs/crash.log"
~~~

| Problem | Check |
|---|---|
| scanner not found | `scanimage -L` lists what SANE sees; install `sane-airscan` for network scanners; scanner and computer in the same network; close other scanning programs that hold the device. `scanbench devices --test` must at least show the virtual scanner `test` |
| photos not found or merged | close the lid; very light photos on a white lid: draw the frame (D) or split a merged frame (right-click > Split ...) and adjust it with the grips |
| frame editor empty after a high-resolution scan (frames visible, no image; terminal: `Rejecting image as it exceeds the current allocation limit`) | fixed in 0.2.8; in older versions start with `QT_IMAGEIO_MAXALLOC=4096 scanbench` (limit in MB for this start only). Confirming saves the photos correctly in either case |
| tool buttons cut off | they wrap into more rows in a narrow window; nothing is hidden |
| no reduced PDF sizes | `sudo apt install ghostscript` |
| printing fails | `lpstat -t` shows scheduler, queues and waiting jobs; "No printer is set up in CUPS" means no queue exists: add the printer in the printer settings of your desktop |
| an option such as the CD/DVD tray is missing | the queue uses a driver without it (often IPP Everywhere) |
| no icon in dock or menu | run `scanbench install-desktop` again; on Wayland the window is matched by the app ID `io.github.peddanet.scanbench`, so the desktop file name must stay unchanged |

## 10. Settings and presets

Every option of a tab is shown with a small **badge** that says where its
value comes from, and a reset button **↺**:

| Badge | Meaning |
|---|---|
| built-in | the value scanbench starts with |
| default | your saved default (**Save as default**) |
| preset | the value of the chosen preset |
| changed | changed in this run (bold); **↺** brings back the value below it |
| not offered | the scanner does not offer the wanted value (e.g. 1200 dpi); the nearest one is used |

The line above the scan or page area sums up the effective values, e.g.
`Color · 600 dpi · PNG (lossless) · fit frames to photo sizes · preset: Album
· 1 changed`. Options beyond the basic ones are in collapsible sections below
the form (**Frames**, **Output**); a section title shows how many of its
values are not built-in, e.g. `Output  (1 set)`.

**Presets** are named sets of all options of one tab:

- **Save as preset ...** asks for a name and saves the current values of the
  tab; the preset is then chosen.
- Choosing a preset sets all options of the tab at once and drops the
  changes of this run; `(no preset)` goes back to your defaults.
- **Save as default** makes the current values of the tab the start values;
  a chosen preset is then unselected, because it would hide them.
- The album folder is always remembered at once, as before; presets do not
  contain it.

Files (normal user; editable by hand, format [TOML](https://toml.io/en/v1.0.0)):

| File | Content |
|---|---|
| `~/.config/scanbench/settings.toml` | your defaults |
| `~/.config/scanbench/presets/<tab>-<name>.toml` | one preset each |

~~~toml
schema = 1
name = "Album 1200 dpi JPEG"     # presets only

[photos]
resolution = 1200
format = "JPEG"
jpeg_quality = 90
~~~

Keys scanbench does not know (e.g. written by a newer version) are kept when
the file is written again. An invalid value is named in the status bar and in
the log with file, key and reason, e.g. `settings.toml: photos.jpeg_quality =
120 must be 70 to 95; the built-in value is used`. The album folder of
`settings.json` (0.2.x) is taken over once; the old file is renamed to
`settings.json.migrated`.

All options (generated from the program, `tools/settings_table.py`):

<!-- settings-table:start -->
| Tab | Setting | Section | Values | Built-in | File key | Meaning |
|---|---|---|---|---|---|---|
| documents | Source | Basic | Flatbed / Feeder, one side / Feeder, both sides (as offered by the scanner) | Flatbed | `documents.source` | Where the paper is taken from: flatbed or document feeder (one or both sides). |
| documents | Colour | Basic | Color / Gray / Black and white (as offered by the scanner) | Color | `documents.colour` | Colour, grey or black and white. Grey and black and white give smaller files. |
| documents | Resolution | Basic | as offered by the scanner (dpi) | 300 dpi | `documents.resolution` | Dots per inch. 300 dpi is enough for text; doubling it quadruples pixels, memory and scan time. |
| documents | Paper | Basic | A4 / A5 / A6 / Letter | A4 | `documents.paper` | Scanned area. The flatbed is at most 215.9 mm wide. |
| documents | PDF size | Basic | Original (lossless) / Screen (72 dpi) / E-book (150 dpi) / Printer (300 dpi) / Prepress (300 dpi, best) | E-book (150 dpi) | `documents.pdf_size` | Reduction of the saved PDF with Ghostscript, always from the lossless pages. E-book is small and readable; Original keeps every pixel. |
| documents | Back sides | Feeder | turn 180 degrees / as scanned | turn 180 degrees | `documents.duplex_backs` | Turn of every back side when the feeder scans both sides. The Canon PIXMA feeder delivers the back sides upside down; 180 degrees turns them upright. Each page can still be turned by hand. |
| documents | Paper white | Output | on / off | on | `documents.paper_white` | Make the paper of each page pure white: the grey or cream tone of the scanned paper disappears, prints show no frame at the margin and use less ink. Very faint pencil lines may get lighter. |
| photos | Colour | Basic | Color / Gray / Black and white (as offered by the scanner) | Color | `photos.colour` | Colour or grey for the photos. |
| photos | Resolution | Basic | as offered by the scanner (dpi) | 600 dpi | `photos.resolution` | Dots per inch of the photo scan. 600 dpi keeps the detail of paper prints; 1200 dpi quadruples size and time, mostly without gain. |
| photos | Format | Basic | PNG (lossless) / JPEG (smaller) | PNG (lossless) | `photos.format` | PNG keeps every pixel; JPEG files are about five times smaller. |
| photos | Album | Basic | folder | ~/Pictures/scanbench-album | `photos.album` | Folder of the saved photos; numbering continues after the last photo there. |
| photos | Fit frames to photo sizes | Basic | on / off | on | `photos.snap` | Frames that nearly match a photo size (10 x 15 cm, 9 x 13 cm ...) get its exact size; they never grow more than 1 mm per side. |
| photos | Keep full-page scans | Basic | on / off | off | `photos.keep_scans` | Also save each full flatbed scan in the album folder (subfolder scans). |
| photos | Size tolerance | Frames | 2 to 10 % | 6 % | `photos.snap_tolerance` | How far a frame may differ from a photo size, per side, to be fitted to it. |
| photos | JPEG quality | Output | 70 to 95 | 92 | `photos.jpeg_quality` | Higher means fewer artefacts and larger files; 92 is visually lossless. Only for the format JPEG. |
| photos | PNG compression | Output | 0 to 9 | 6 | `photos.png_compression` | 0 = fastest, 9 = smallest. Always lossless; only time and size change. Only for the format PNG. |
<!-- settings-table:end -->

## 11. References

- [scanimage(1)](https://manpages.debian.org/scanimage) and [sane-test(5)](https://manpages.debian.org/sane-test)
- [img2pdf](https://gitlab.mister-muffin.de/josch/img2pdf)
- [TOML 1.0](https://toml.io/en/v1.0.0), [tomllib](https://docs.python.org/3/library/tomllib.html) (reading) and [Tomli-W](https://pypi.org/project/tomli-w/) (writing)
- [Ghostscript: PDF output and PDFSETTINGS](https://ghostscript.readthedocs.io/en/latest/VectorDevices.html)
- [CUPS: command-line printing and options](https://openprinting.github.io/cups/doc/options.html)
- [OpenCV: minAreaRect and contour functions](https://docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html)

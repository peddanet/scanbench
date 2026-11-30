# Changelog

All notable changes are documented here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), versions follow
[Semantic Versioning 2.0.0](https://semver.org/).

## [Unreleased]

## [1.0.1] - 2026-11-30

### Changed

- `scanbench update` reports in units (dev-conventions v24, rule 12): the
  archives are listed numbered before work starts, each one is announced as
  `Archive n/N` and ends with one line `done:`, `skipped:` or `failed:` with
  its duration, and the run ends with
  `Result: … done, … applied before, … skipped, … failed - mm:ss total`.
- CONTRIBUTING: transitions between the branches, one owner per feature
  branch, rebase instead of merge, `--force-with-lease` only on the own
  feature branch, no foxtrot merges (dev-conventions v24).
- `scanbench publish` sets "Require linear history" explicitly off; ci.md
  names the merge methods (merge commits only).

### Fixed

- `examples/settings.toml.sample` no longer names `SCANBENCH_HOME`, which is
  not used since the XDG layout.

## [1.0.0] - 2026-11-30

### Added

- Documents: **Save project ...** keeps the raw pages (order, rotation,
  resolution) under a name in `~/.local/share/scanbench/sessions/documents/`;
  **Open project ...** continues one later. After **Save PDF ...** scanbench
  asks whether to start a new document.
- Quality gate `[1] shell`: ShellCheck checks `install.sh`, `tools/*.sh` and
  the pre-push hook, locally and in CI.
- `tools/check.sh` runs each gate once per tree: a gate that passed for the
  same tree, Python and packages is skipped next time, so a stopped run
  continues at the first gate not passed; `privacy` and `shell` always run
  (`CHECK_FULL=1` runs all; CI and `--only` never skip).
- Tests run in parallel (pytest-xdist) on `TEST_WORKERS` workers: `free`
  (default), `all`, a number or `ask`; answers can be given in advance in
  `release.conf` (sample `examples/release.conf.sample`).
- Shared tools of dev-conventions v23, byte for byte: `tools/output.sh`,
  `tools/answers.sh`, `tools/same-code.sh`, `tools/review.sh`,
  `tools/release.sh`, `tools/pytest_progress.py`, `tools/bundle_tests.py`;
  their tests are skipped while `tools/bundle.sha256` matches.
- `examples/` with samples of every local file: settings, a preset, the
  privacy deny and allow lists; tests keep them in step with the code.
- CONTRIBUTING: table "Local files of a developer" with the copy commands for
  the privacy lists.
- `docs/images/social-preview.svg` and `.png` (GitHub preview, 1280 x 640),
  rendered with `tools/social_preview.py`.

### Changed

- Privacy gate with the rules of mediatools: terms match whole words only,
  an allow list of phrases permits a term inside them, author, committer and
  tagger of the whole history must use a no-reply address (or be listed),
  tag annotations are searched. Without deny terms it fails (exit status 2)
  instead of passing neutrally; only CI skips it. Lists are named
  `denylist.txt` and `allowlist.txt` in `~/.config/scanbench/privacy/`; the
  old `deny.txt` is still read, with a hint to rename it.
- `tools/check.sh` activates the project's `.venv` itself if no venv is
  active.
- `tools/check.sh` follows the dev-conventions v23 template: one console
  look for all scripts (stages `▶ [n/7]`, result lines, progress bar of the
  tests, result block). The update dialog reads the new stage lines.
- Line length 120 for pycodestyle and pylint (was 100).
- Releases are built with `tools/release.sh` (no `release/X.Y.Z` branches by
  hand any more); CONTRIBUTING describes features, hotfixes, `--resume` and
  `--abandon`. The privacy lists are copied with `cp --update=none`.
- CI (workflow `quality-gates`) after the dev-conventions v23 template: pull
  requests run the jobs `gates (3.12)` and `gates (3.14)`, one step
  `gate: <name>` per gate, tests on all runner threads; a tag runs only
  `release-check`. The required checks of the branch protection are now
  `gates (3.12)` and `gates (3.14)`.
- `scanbench publish` sets the branch protection of dev-conventions v23:
  required checks `gates (3.12)` and `gates (3.14)` from GitHub Actions only,
  no required pull request (`tools/release.sh` pushes exactly the commit
  whose pull request passed), rules for admins too, no force push, no
  deletion.

- Tests are isolated from the desktop and the user's data: temporary `HOME`,
  XDG folders and runtime directory, a non-existent `WAYLAND_DISPLAY`, no
  `DISPLAY` or session bus; every wait for a child process is bounded.
- The program icon moved to `src/scanbench/data/scanbench.svg`; installed
  file names are unchanged.
- XDG layout only: `SCANBENCH_HOME` (everything in one folder, e.g.
  `~/scripts/scanbench.d`) is no longer used. On its first start scanbench
  moves settings, logs, sessions, patch archives, privacy lists and the
  update lock from such a folder - and `config/` and `logs/` below
  `~/.local/share/scanbench`, written by menu entries of older releases -
  into the XDG folders; it never overwrites, reports every move (terminal and
  `layout-move.log`) and removes emptied folders. Installed releases are not
  moved.
- The update lock moved to `~/.local/state/scanbench/update.lock`.
- `scanbench update` works in the two steps of dev-conventions v24: step 1
  installs a newer release of the repository (`git ls-remote`); step 2
  applies the archives `scanbench-feature-<name>.tar.gz` /
  `scanbench-hotfix-<name>.tar.gz` (with `patch.info`) oldest first, asks
  once per archive, guards base and result trees, and hands over to
  `tools/release.sh` (`--merge-only` for `release=none`). An archive applied
  before is filed away without a question; used and old downloads move to
  the releases folder, an existing name is kept as `<name>.~N~`. New options
  `--list`, `--resume`, `--abandon`; `-y` short for `--yes`.
- `tools/make_patch_archive.py` builds archives of the new format.

### Removed

- `tools/gate_summary.py` and the job summary in CI (`check.sh` has no
  `--json` output any more).
- The update flow of 0.3: versioned archives `scanbench-X.Y.Z-patch-N.tar.gz`
  with `BASE`, one hotfix and three CI runs per delivery, the option
  `--upto`. Such archives are no longer applied (refused, or moved away when
  their version is installed).

### Fixed

- Documents: after deleting or turning a page the window could jump to
  another monitor, shrink and refuse to maximise. The large preview asked for
  the size of its picture as minimum, and a picture drawn for a maximised
  window made the window demand more than the screen. The preview now takes
  the space it gets and is drawn again when that changes.
- Two-sided feeder scans showed every back side upside down (the Canon PIXMA
  feeder delivers them so); the back sides are now turned by 180 degrees
  (setting **Back sides** in the section Feeder; "as scanned" switches it
  off).
- Update dialog: a line of the update output that arrived in two pieces was
  shown as two lines (an unbuffered `print` writes text and newline
  separately); the dialog now waits for the end of the line.
- The menu entry no longer sets `SCANBENCH_HOME`: started from the menu,
  scanbench kept settings and logs below `~/.local/share/scanbench` instead
  of the XDG folders used when started in a terminal.

## [0.3.3] - 2026-11-19

### Fixed

- Two-sided printing of documents: every back page came out on a new sheet,
  turned by 180° (MX925, Gutenprint driver), while other programs printed the
  same printer two-sided. The PDF pages now have exactly the chosen paper
  format (the scan is fitted in losslessly; before, each page kept its scanned
  size, which differs between fronts and backs), and the two-sided choice is
  always sent, also as IPP `sides`. Saved PDFs get the paper format, too.

### Added

- Documents: "Paper white" (section Output, on by default) maps the grey or
  cream tone of the scanned paper to pure white when saving or printing, so
  prints show no tinted area with a frame at the printer's margin.

## [0.3.2] - 2026-11-19

### Added

- Frame editor: rulers in centimetres along the top and the left edge; as in
  GIMP, a guide line is pulled out of a ruler by pressing the mouse on it
  and dragging onto the scan (top ruler: horizontal, left ruler: vertical).
- Frame editor toolbar: symbols on every button (desktop icon theme for the
  standard actions, drawn symbols for the others); the buttons look like
  buttons.

### Changed

- GitHub Actions: the release matrix tests Python 3.12 and 3.14 only; 3.13
  stays supported and is tested locally.
- Tests: mouse events in the frame editor tests carry their real screen
  position, and the test window is not at the screen origin. A click test
  passed locally but failed on GitHub, because Qt finds the item under the
  mouse from the screen position and the rulers had moved the view.

## [0.3.1] - 2026-11-13

### Fixed

- Update dialog and `scanbench update` in a pipe: the step lines (version,
  pull request, CI run with link, tag, install) appeared only at the end,
  after the output of the quality gates, because Python buffers a pipe in
  blocks; the dialog looked idle for minutes and its progress bar stood
  still. The command line now passes every line on at once, and the dialog
  starts it with `PYTHONUNBUFFERED=1`.

## [0.3.0] - 2026-11-12

### Added

- Settings model: every option is described once (schema); its value comes
  from the highest of the layers built-in, default, preset and changed. Each
  option shows a badge of its source and a reset button; options beyond the
  basic ones are in collapsible sections (Frames, Output) whose titles count
  the set values; a summary line shows the effective values of the tab.
- Presets per tab: save the current values under a name, choose a preset,
  "(no preset)"; "Save as default" makes the current values the start values.
- Defaults and presets in TOML files (`settings.toml`, `presets/*.toml`);
  unknown keys are kept, invalid values are reported with file, key and
  reason. The album folder of `settings.json` (0.2.x) is taken over once.
- New options: JPEG quality (70 to 95), PNG compression (0 to 9), size
  tolerance for fitting frames to photo sizes (2 to 10 %).
- The options table of the user guide is generated from the schema
  (`tools/settings_table.py`); a test fails if it is outdated.
- New dependency: `tomli-w` (writing TOML).
- Update: the pending archives are listed in the order they are applied,
  with the version each was built on; clearer question ("Apply all up to
  X? [Enter = all, or the version to stop at]").
- Update: archives name their base version (file `BASE`, built with
  `tools/make_patch_archive.py`); a missing or doubled link in the chain
  stops the update before anything changes, naming the missing archive.

## [0.2.8] - 2026-11-12

### Fixed

- Empty frame editor after a high-resolution scan (e.g. 1200 dpi): Qt 6
  refuses to decode images above 256 MB. The editor now reads a reduced
  copy (longest side 1600 px) with the limit raised for that one read; if a
  scan still cannot be read, the editor says so and keeps the frames.

## [0.2.7] - 2026-11-12

### Added

- Scanner selection without waiting: the scanners and options of the last
  run are shown at once (cache `devices.json` in the cache directory); the
  search runs in the background; a scanner chosen before the search has
  finished is checked by reading its options.

## [0.2.6] - 2026-11-12

### Fixed

- Crash (segmentation fault) while the live image of a scan was shown,
  observed after adding a frame: the frame editor no longer deletes graphics
  items that Python still references; it reuses one picture item.

### Added

- Update dialog (scanbench > Update ...): progress bar with step, number of
  steps, finished quality gates and elapsed time.
- Concept "Image correction" (`docs/concept/image-correction.md`).

## [0.2.5] - 2026-11-12

### Added

- Cancel for every scan and for saving and re-detecting photos: a **Cancel
  (Esc)** button below the scan buttons and the Esc key. Saving stops before
  the next photo; saved photos stay, the rest keeps waiting. A cancelled
  detection keeps the previous frames.
- Bar above the tabs while a new release waits for the switch, with the
  reason and **Switch now** (cancels the running job, then switches).
- Frame menu: **Split into top and bottom / left and right**, and **Add
  frame here** also on a frame.
- Log files in the log directory (`$SCANBENCH_HOME/logs`): `scanbench.log`
  with start, end, status texts and errors with traceback (1 MB, 5 files),
  `crash.log` with the call stacks after a hard crash.
- The tool buttons of the frame editor wrap into more rows in a narrow
  window instead of hiding behind an overflow arrow.

### Changed

- The frame editor's Esc (end draw mode) is active only in draw mode.

### Fixed

- Live image while scanning: only a reduced copy (longest side 1600 pixels,
  every n-th row read) goes to the display; before, the whole image received
  so far was copied twice every 0.4 s, close to a gigabyte per update at
  2400 dpi. The finished page is saved without extra copies.

## [0.2.4] - 2026-11-12

### Changed

- Print dialog: readable names instead of driver keywords (paper sizes with
  dimensions, trays, duplex, colour); photo sizes marked "Photo ..." and
  listed after a separator; the keyword is the tooltip. A hint says when
  the driver offers no CD/DVD tray. Checked against the driverless queue of
  a PIXMA MX925: upper/lower cassette, Canon media names such as "Photo
  Paper Plus Glossy II", sizes in mm (`200x148mm`), JIS B5.

- Photo album: every page starts with the preview scan (decision D10); the
  button "Scan whole page" is gone.
- `scanbench update`: deliveries may carry a number (`…-patch-N.tar.gz`,
  used from 0.2.5 on); the highest number wins. A local hotfix branch built
  from another delivery of the same version is discarded and rebuilt (one
  already on GitHub stops the update). Archives that are no longer needed are
  moved from the download folder to the archive store at every run.

### Fixed

- Print dialog: templates such as `Custom.WIDTHxHEIGHT` are no longer offered;
  chosen, they were sent literally and the job failed.

## [0.2.3] - 2026-11-12

### Added

- Preview scan: the whole glass at the lowest resolution of at least 75 dpi;
  then **Scan photos** scans only the area around the frames (plus 3 mm) at
  the chosen resolution and takes the frames over. **Scan whole page** keeps
  the old one-step way.
- Live progress for every scan: the image builds up in the preview; the
  status bar shows a progress bar and page, percent, elapsed and remaining
  time; **Cancel** stops the scan (feeder pages already scanned are kept).
  `scanimage` output is streamed as PNM and read with `--progress`.
- Frame editor toolbar: undo/redo, zoom (also Ctrl + wheel, up to 16 x),
  fit and 100 %, draw frame (D), horizontal and vertical guide lines,
  exact values per frame (width, height, skew in 0.1 degree steps, turn),
  previous/next photo (PgUp/PgDown).
- Context menu: merge selected frames (when one photo was split).
- Frame numbers in a blue box at the top-left corner of every frame.
- Version in the window title and permanently at the right of the status bar.
- Release switch hands over the open work: scanner, tab, the photo scan
  waiting for confirmation with its frames and the document pages
  (`sessions/handover/`).

### Changed

- Photos lying edge to edge are separated (`FrameSplitter`): along a light
  seam, or along an edge line if both parts have a standard photo size; up to
  three cuts per blob, slanted seams up to 3 degrees.
- Frame sides are placed on the photo edges at full scan resolution
  (`EdgeRefiner`): lid colour, a light strip up to 1.5 mm and the grey
  shadow line along an edge stay outside; a wider white print border stays
  inside. Detection tests now require 1.5 mm instead of 3 mm accuracy.
- Fitting to photo sizes never grows a frame by more than 1 mm per side.
- Arrow keys move a frame by one screen pixel (Shift: ten), so zooming in
  gives finer steps down to one scan pixel; previously fixed 1 mm / 10 mm.
- An unconfirmed photo scan or an unsaved document no longer delays a
  release switch, because the work is handed over.
- `ScanimageBackend.scan` takes a path prefix instead of directory and stem.

### Fixed

- Guide lines: `shape()` of a line with a cosmetic pen no longer recurses.

## [0.2.2] - 2026-11-12

### Documentation

- README with a "See it in action" section: screenshots of the real program
  (photo detection with a turned print, the saved photos, documents tab,
  print dialog), made with simulated scanner input from copyright-free sample
  photos; sources and licences in `docs/user/img/samples/SOURCES.md`.
- `tools/screenshots.py` regenerates all screenshots.
- Concept "Detailed settings, transparency and sessions"
  (`docs/concept/settings-and-sessions.md`).

## [0.2.1] - 2026-11-11

### Added

- Frame editor of the photo-album tab: a line below the preview shows size,
  skew and output orientation of the selected frame; grips on the selected
  frame resize it (the opposite side stays) and an orange grip above the top
  edge rotates it freely (Shift: 0.5 degree steps); arrow keys move by 1 mm
  (Shift: 10 mm), `+`/`-` turn by 0.1 degrees, Delete removes the frame.

### Documentation

- User documentation merged into one user guide (`docs/user/README.md`) with
  a clickable table of contents.
- Developer documentation split into one page per functional unit:
  architecture overview, core and updates, scanning and documents, photo
  album, printing, GUI and threads.
- Project README rewritten: features, installation, usage, documentation map.

## [0.2.0] - 2026-11-11

### Added

- Documents tab: scanner selection shared by all tabs; flatbed, feeder one
  side, feeder both sides (as offered by the device); colour, grey, black and
  white; resolution and paper (A4, A5, A6, Letter); page thumbnails with large
  preview; rotate, reorder, delete; manual duplex (merge fronts and reversed
  backs); PDF in five sizes: lossless (img2pdf) or reduced with Ghostscript
  `/screen`, `/ebook`, `/printer`, `/prepress`, always from the lossless
  original.
- Photo-album tab: full A4 frame scan; detection of several photos and
  postcards, including grey or white borders and photos turned by 90 degrees;
  frames fitted to 9 x 13, 10 x 15, postcard A6, 13 x 18 cm; frame editor
  with context menu (rotate 90/180 degrees, remove skew, fit to size, delete,
  add frame) and drag to move; confirmation per page; deskewed photos saved as
  PNG or JPEG with continuing numbers and `album.json`; optional full-page
  scans; album folder remembered.
- Printing through CUPS: all printers, default preselected, copies, fit to
  page, every driver option (paper source such as photo tray or CD/DVD tray,
  media type, page size, quality); for documents and photos.
- Commands `scanbench devices [--test]` and `scanbench printers`;
  `scanbench doctor` also checks `lp` and `lpoptions`.
- About box in the menu.
- `SCANBENCH_TEST_DEVICE=1` offers SANE's virtual test scanner.

### Changed

- The desktop entry passes `SCANBENCH_HOME` and `SCANBENCH_BIN`, so an update
  started from the window installs into the same places as one started in a
  terminal.
- A release switch also waits for an unconfirmed photo scan or an unsaved
  document, not only for running jobs.
- Raw scans of a session are kept in `~/.cache/scanbench` and deleted on exit.
- New runtime dependencies: OpenCV (headless), NumPy, Pillow, img2pdf. CI
  installs `sane-utils` and `ghostscript` for the integration tests.

### Documentation

- User pages: scanning documents, scanning photo albums, printing;
  troubleshooting for photos and printing; glossary terms.
- Developer architecture: modules, class and sequence diagrams of 0.2.0.

## [0.1.0] - 2026-11-11

### Added

- Milestone M0: repository skeleton with the layers domain, application,
  infrastructure and ui.
- Main window with placeholder tabs "Documents" and "Photo album"; version in
  the status bar, marked when run from a source checkout.
- Command line: `scanbench`, `scanbench doctor`, `scanbench install-desktop`,
  `scanbench uninstall-desktop`, `scanbench update`, `scanbench publish`,
  `scanbench --version`.
- Per-user desktop entry and icon; Wayland app ID `io.github.peddanet.scanbench`.
- XDG directory layout, single-root layout via `SCANBENCH_HOME`.
- Six quality gates in `tools/check.sh` with numbered stages, log directory,
  `--fast`, `--full`, `--json`, `--only`; pre-push hook.
- GitHub Actions workflow: one Python version per pull request, matrix
  3.12/3.13/3.14 and release check on tags.
- `install.sh`: installation from a release tag into its own venv
  `venvs/X.Y.Z`; the link `venv` is switched atomically, the previous release
  is kept.
- `scanbench update` and menu "Update ...": delivered patch archives become
  releases through hotfix branch, pull requests, tag and back-merge with all
  CI runs, then the newest release is installed; resumable, locked, numbered
  output with a CI summary.
- `scanbench publish`: first publication on GitHub including repository
  settings, branch protection and first tag.
- Open windows switch to a newly installed release when idle: automatically
  after an update from the window, after a question otherwise.
- The desktop entry passes `SCANBENCH_HOME` to programs started from the menu.

### Documentation

- Documentation tree with lead documents for user, developer and concept
  documentation; concept revision 1 with diagrams.

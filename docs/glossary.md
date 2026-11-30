# Glossary

Back to: [Documentation home](README.md)

Terms used anywhere in the scanbench documentation, alphabetically. The
concept has a longer glossary of design terms:
[concept glossary](concept/scanbench-concept.md#glossary).

**ADF** -- automatic document feeder; pulls sheets through the scanner. Not
for photos.

**airscan (sane-airscan)** -- SANE backend for network scanners speaking eSCL
or WSD. [sane-airscan](https://github.com/alexpevzner/sane-airscan)

**Allow list (privacy gate)** -- local file of phrases in which a deny-list
term is permitted, and of e-mail addresses accepted as commit or tag
identities although they are no no-reply address; see
[quality gates](developer/quality-gates.md#privacy-gate-deny-list-and-allow-list).

**Annotated tag** -- git tag with author, date and message; marks releases.
[git-tag](https://git-scm.com/docs/git-tag)

**Answer file** -- `release.conf` below `~/.config/dev-conventions/` or
`~/.config/scanbench/`: answers given in advance to the questions of
`tools/check.sh` and `tools/release.sh` (read, never executed); see
[quality gates](developer/quality-gates.md#answers-given-in-advance).

**Area scan** -- scan of only a part of the glass (`scanimage -l -t -x -y`,
in mm); scanbench scans the area around the frames found by a preview scan.
[scanimage(1)](https://manpages.ubuntu.com/manpages/noble/man1/scanimage.1.html)

**bandit** -- security linter for Python. [bandit](https://bandit.readthedocs.io/)

**Branch coverage** -- share of statements and of taken branches executed by
the tests. [coverage.py](https://coverage.readthedocs.io/en/latest/branch.html)

**Branch protection** -- server rule that blocks direct pushes and merges
without passing checks.
[GitHub Docs](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

**Canny edge detector** -- classic algorithm that marks strong brightness
changes; finds the shadow line around photos.
[OpenCV tutorial](https://docs.opencv.org/4.x/da/d22/tutorial_py_canny.html)

**Check cache** -- memory of `tools/check.sh` in `.git/checked-gates`: a
gate that passed for the same tree, Python and packages is skipped next time;
see [quality gates](developer/quality-gates.md#each-gate-once-per-tree).

**CUPS** -- printing system of Linux and macOS; scanbench uses its command
line clients `lp`, `lpstat`, `lpoptions`.
[CUPS documentation](https://openprinting.github.io/cups/doc/options.html)

**dev-conventions bundle** -- the shared scripts, templates and rules of all
command-line tools of the author (repository `peddanet/dev-conventions`, one
tag per version); scanbench follows v24. Its files are copied byte for byte
and listed in `tools/bundle.sha256`.

**Deny list (privacy gate)** -- local file of terms (names, host names,
addresses) that must never appear in the repository; see
[quality gates](developer/quality-gates.md#privacy-gate-deny-list-and-allow-list).

**Deskew** -- turning a slightly skewed scan back to horizontal; scanbench
rotates only, so results stay rectangles.

**Desktop entry** -- `.desktop` file that registers a program with menus and
launchers. [Desktop Entry Specification](https://specifications.freedesktop.org/desktop-entry-spec/latest/)

**docparams** -- pylint extension that requires documented arguments, return
values and exceptions.
[pylint optional checkers](https://pylint.readthedocs.io/en/latest/user_guide/checkers/extensions.html)

**Duplex** -- scanning both sides of a sheet.

**Edge refinement** -- placing each frame side on the real photo edge at full
scan resolution after the rough detection at 75 dpi (`EdgeRefiner`).

**flock** -- Linux advisory file lock; the kernel releases it when the process
ends, so a crashed update leaves no stale lock. [flock(2)](https://man7.org/linux/man-pages/man2/flock.2.html)

**gh (GitHub CLI)** -- command-line client for GitHub: pull requests, workflow
runs, repository settings. [GitHub CLI manual](https://cli.github.com/manual/)

**Ghostscript** -- PostScript and PDF interpreter; its `pdfwrite` device with
`-dPDFSETTINGS` reduces PDF files.
[Ghostscript documentation](https://ghostscript.readthedocs.io/en/latest/VectorDevices.html)

**git format-patch / git am** -- export commits as patch files / apply them as
commits. [git-format-patch](https://git-scm.com/docs/git-format-patch)

**git-flow** -- branch model with `main`, `develop` and short-lived feature,
release and hotfix branches.
[V. Driessen](https://nvie.com/posts/a-successful-git-branching-model/)

**Grip (frame editor)** -- small circle on the selected photo frame; white
grips resize, the orange grip above the top edge rotates the frame.

**Guide line** -- dashed helper line in the frame editor to align frames;
pulled out of a ruler or added with a button, movable along one axis,
removed by dragging it out of the scan.

**Icon theme** -- set of symbols of the desktop; programs ask for them by
standard names such as `zoom-in`.
[freedesktop Icon Naming Specification](https://specifications.freedesktop.org/icon-naming-spec/latest/)

**Handover** -- the open work (scanner, tab, waiting photo scan, document
pages) written by a window before a release switch and taken over by the new
window (`sessions/handover`).

**hicolor** -- fallback icon theme every freedesktop desktop searches.
[Icon Theme Specification](https://specifications.freedesktop.org/icon-theme-spec/latest/)

**img2pdf** -- converts images to PDF without re-encoding them.
[img2pdf](https://gitlab.mister-muffin.de/josch/img2pdf)

**InputSlot** -- PPD option for the paper source (tray, cassette, CD/DVD tray).

**Keep a Changelog** -- convention for human-readable change logs.
[keepachangelog.com](https://keepachangelog.com/en/1.1.0/)

**Lab colour space** -- colour space with lightness L and two colour axes a
and b; distances in it follow perceived colour differences.
[OpenCV colour conversions](https://docs.opencv.org/4.x/de/d25/imgproc_color_conversions.html)

**Lead document** -- the `README.md` of a documentation area; links every page
of that area.

**Line art** -- 1-bit black-and-white scan mode; smallest files for text.

**Manual duplex** -- two-sided scanning with a one-sided feeder: front sides
first, the turned stack second; the runs are interleaved afterwards.

**Matrix (CI)** -- one job definition run once per value, here per Python version.
[GitHub Docs](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/run-job-variations)

**McCabe complexity** -- number of independent paths through a function.
[pylint optional checkers](https://pylint.readthedocs.io/en/latest/user_guide/checkers/extensions.html)

**Mermaid** -- text format for diagrams; GitHub renders it in Markdown.
[mermaid.js.org](https://mermaid.js.org/)

**Minimum-area rectangle** -- smallest rotated rectangle around a set of
points (`cv2.minAreaRect`); gives position, size and skew of a photo.
[OpenCV](https://docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html)

**mypy** -- static type checker for Python. [mypy](https://mypy.readthedocs.io/)

**No-reply address** -- e-mail address provided by GitHub
(`<ID>+<user>@users.noreply.github.com`) for commits, so no private address
becomes public.
[GitHub Docs](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-personal-account-on-github/managing-email-preferences/setting-your-commit-email-address)

**offscreen platform** -- Qt platform plugin that renders without a display;
used for GUI tests. [pytest-qt troubleshooting](https://pytest-qt.readthedocs.io/en/latest/troubleshooting.html)

**patch.info** -- key file in a patch archive: branch, base branch, tree
hashes before and after, release part and message; `scanbench update` reads
it ([release process](developer/release-process.md#patch-delivery-and-scanbench-update)).

**PDFSETTINGS** -- Ghostscript presets `/screen` (72 dpi images), `/ebook`
(150 dpi), `/printer` and `/prepress` (300 dpi).

**PEP 668** -- marks the system Python as externally managed; packages go into
virtual environments. [PEP 668](https://peps.python.org/pep-0668/)

**PNM** -- portable anymap, the simple uncompressed image formats P4 (1 bit),
P5 (grey) and P6 (colour); `scanimage --format=pnm` streams it row by row.
[pnm(5)](https://manpages.debian.org/unstable/netpbm/pnm.5.en.html)

**PPD** -- PostScript Printer Description; lists the options of a printer
driver as shown by `lpoptions -l`.

**pre-push hook** -- script git runs before a push; a non-zero exit stops the
push. [githooks](https://git-scm.com/docs/githooks)

**Preset** -- named set of all settings of one tab, chosen with one click;
stored as `presets/<tab>-<name>.toml`. Not to be confused with the Ghostscript
`PDFSETTINGS` presets. [User guide, section 10](user/README.md#10-settings-and-presets)

**Preview scan** -- quick scan of the whole glass at a low resolution (at
least 75 dpi) that only locates the photos.

**pycodestyle** -- checker for PEP 8 style. [pycodestyle](https://pycodestyle.pycqa.org/)

**pylint** -- static analyser; scores code from 0 to 10. [pylint](https://pylint.readthedocs.io/)

**PySide6** -- official Python binding of Qt 6. [Qt for Python](https://doc.qt.io/qtforpython-6/)

**pytest-xdist** -- pytest plugin that spreads the tests over several worker
processes. [pytest-xdist](https://pytest-xdist.readthedocs.io/)

**pytest-qt** -- pytest plugin for Qt applications. [pytest-qt](https://pytest-qt.readthedocs.io/)

**Quality gate** -- automated check that must pass before a change moves on.

**Required check** -- CI job that branch protection requires to be green
before a commit may enter `main` or `develop`; here `gates (3.12)` and
`gates (3.14)` from GitHub Actions.
[GitHub docs](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

**rclone** -- program that copies files to cloud storage. [rclone](https://rclone.org/docs/)

**Release switching** -- an open scanbench window restarts into a newly
installed release at a safe moment (no running job).

**SANE** -- Scanner Access Now Easy, the scanner framework of Linux.
[SANE project](http://www.sane-project.org/)

**scanimage** -- command-line frontend of SANE, used by scanbench.
[scanimage(1)](https://manpages.ubuntu.com/manpages/noble/man1/scanimage.1.html)

**Seam (photo splitting)** -- straight line between two photos lying edge to
edge: a thin light line or an edge line; `FrameSplitter` cuts blobs there.

**Semantic Versioning** -- `MAJOR.MINOR.PATCH` with defined meaning.
[semver.org](https://semver.org/)

**Settings layer** -- source of a setting value: built-in, default, preset or
changed (this run); the highest layer that sets a value wins.
[Settings](developer/settings.md)

**ShellCheck** -- static analysis tool that finds bugs in shell scripts;
gate `[1] shell`. [shellcheck.net](https://www.shellcheck.net/)

**Social preview** -- picture GitHub shows when a repository link is shared;
1280 x 640 pixels, PNG, JPG or GIF below 1 MB.
[GitHub Docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/customizing-your-repositorys-social-media-preview)

**Source checkout** -- code run from a git clone instead of an installed
release; scanbench marks it in its version text.

**Symbolic link** -- file system entry that points to another path; scanbench
switches its active release by replacing the link `venv` atomically.
[symlink(7)](https://man7.org/linux/man-pages/man7/symlink.7.html)

**Test backend (SANE)** -- virtual SANE scanner `test`; delivers test pictures
without hardware. [sane-test(5)](https://manpages.debian.org/sane-test)

**TOML** -- configuration file format with tables and typed values; read with
Python's `tomllib`, written with Tomli-W. [toml.io](https://toml.io/en/v1.0.0),
[tomllib](https://docs.python.org/3/library/tomllib.html),
[Tomli-W](https://pypi.org/project/tomli-w/)

**Virtual environment (venv)** -- self-contained Python directory with its own
packages. [venv](https://docs.python.org/3/library/venv.html)

**Wayland app ID** -- identifier compositors match with the desktop file name
to show the right icon.
[QGuiApplication::desktopFileName](https://doc.qt.io/qt-6/qguiapplication.html#desktopFileName-prop)

**XDG base directories** -- standard locations for configuration, data and
state. [XDG Base Directory Specification](https://specifications.freedesktop.org/basedir-spec/latest/)

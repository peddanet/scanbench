# Application core, updates and live switching

Back to: [Developer documentation](README.md) · [Architecture](architecture.md) · [Documentation home](../README.md)

Modules of the application core, the desktop integration and the release
workflows (`scanbench update`, `scanbench publish`), and how an open window
switches to a newly installed release. The git-flow rules behind the
workflows are in the [release process](release-process.md).

## Application core and desktop integration

| Module | Class | Responsibility |
|---|---|---|
| `app_info.py` | -- | application name and ID (`io.github.peddanet.scanbench`) |
| `cli.py` | `Cli` | parse commands, dispatch, wire objects (`main`) |
| `wiring.py` | -- | composition of the release workflows (`release_context`) |
| `domain/tool_requirement.py` | `ToolRequirement` | an external program and its importance |
| `application/doctor.py` | `Doctor` | diagnosis report of version, directories, programs |
| `infrastructure/app_paths.py` | `AppPaths` | XDG layout (config, state with logs and update lock, cache, data); clone and download folder |
| `infrastructure/legacy_layout.py` | `LegacyLayout` | one-time move of files of the old single-root layout (`SCANBENCH_HOME`) at program start |
| `infrastructure/release_layout.py` | `ReleaseLayout` | `venvs/X.Y.Z`, `venv` link, launcher, archive store |
| `infrastructure/version_info.py` | `VersionInfo` | version text with source-checkout marker |
| `infrastructure/tool_probe.py` | `ToolProbe` | find programs on `PATH` (injectable lookup) |
| `infrastructure/desktop_installer.py` | `DesktopInstaller` | write and remove desktop file and icon |
| `ui/gui_application.py` | `GuiApplication` | Qt identity, wiring of window, update dialog, watcher, restart |
| `ui/main_window.py` | `MainWindow` | tabs, menu, busy state, safe release switching |
| `ui/update_dialog.py` | `UpdateDialog` | runs `scanbench update --yes`, shows the output live |
| `ui/release_watcher.py` | `ReleaseWatcher` | polls the `venv` link, signals newer releases |
| `resources/` | -- | desktop file template (package data) |
| `data/` | -- | program icon `scanbench.svg` (package data); installed as `<APP_ID>.svg` |

## Release workflows (update, publish)

| Module | Class | Responsibility |
|---|---|---|
| `domain/version.py` | `Version` | `MAJOR.MINOR.PATCH`, ordering, tag |
| `domain/patch_archive.py` | `PatchArchive`, `LegacyArchive` | recognise `scanbench-<kind>-<name>[ (n)].tar.gz` and the versioned archives of 0.3 |
| `domain/patch_info.py` | `PatchInfo`, `BlobGuard` | the keys of `patch.info` |
| `domain/command_result.py` | `CommandResult` | exit status and output of a command |
| `domain/update_error.py` | `UpdateError` | a workflow step failed |
| `application/progress.py` | `Progress` | numbered stages, CI run table if there were runs (Observer of the workflow) |
| `application/release_context.py` | `ReleaseContext` | the collaborators of a workflow |
| `application/update_service.py` | `UpdateService`, `UpdateOptions`, `UpdateTools` | lock; step 1 newer release; step 2 archives: applied before, question, guards, `git am`, `tools/release.sh`, releases folder |
| `application/first_publication.py` | `FirstPublication` | create repository, settings, protection, first tag |
| `infrastructure/shell.py` | `Shell` | argument-list commands, retries for reading calls, live output |
| `infrastructure/git_repo.py` | `GitRepo` | branches, fast-forward, patches, pushes, tags (Adapter) |
| `infrastructure/git_work_tree.py` | `GitWorkTree` | `origin` URL, clean working tree, `git am --abort`, tree and blob hashes, tree in a history |
| `infrastructure/git_refs.py` | `GitRefs` | branch exists locally |
| `infrastructure/git_versions.py` | `GitVersions` | newest release tag of a remote or URL, checked-out version line |
| `infrastructure/github_cli.py` | `GitHubCli` | CI runs and repository settings of the first publication through `gh` (Adapter) |
| `infrastructure/release_script.py` | `ReleaseScript` | runs `tools/release.sh` of the clone with live output |
| `infrastructure/dev_environment.py` | `DevEnvironment` | development venv of the clone, gates |
| `infrastructure/release_installer.py` | `ReleaseInstaller` | run `install.sh`, read the active release |
| `ui/update_dialog.py`, `ui/update_progress.py` | `UpdateDialog`, `UpdateProgress` | runs `scanbench update --yes` as child process (with `PYTHONUNBUFFERED=1`), shows its output and a progress bar read from the `-- [n]` step lines, the `pending:` line and the gate lines |
| `infrastructure/archive_finder.py` | `ArchiveFinder` | pending, stale and refused archives, unpack with `patch.info`, move into the releases folder |
| `infrastructure/update_lock.py` | `UpdateLock` | exclusive `flock` against parallel updates |

Output order: `cli.main` switches `stdout` to line buffering
(`line_buffered`). Without it Python buffers a pipe in blocks, and the gate
output of the child process `tools/check.sh` overtook the program's own step
lines, which only appeared at exit (0.2.x to 0.3.0). Tests run with
`PYTHONUNBUFFERED` unset where the order matters
(`test_line_buffered_keeps_the_order_in_a_pipe`).

## Update and live switch

~~~mermaid
sequenceDiagram
  actor U as Maintainer
  participant W as MainWindow
  participant D as UpdateDialog
  participant C as scanbench update (child process)
  participant G as git and gh
  participant I as install.sh
  participant R as ReleaseWatcher
  U->>W: menu Update ...
  W->>D: open, start child process
  D->>C: scanbench update --yes
  C->>G: step 1: git ls-remote, newest tag
  C->>I: newer: install it into venvs/X.Y.Z, switch link venv
  loop each archive, oldest first, until the first release
    C->>G: applied before? else guards, branch, git am, guards
    C->>G: tools/release.sh: gates, pull request checks, release, same-code
    G->>I: tools/release.sh installs the new tag
  end
  C-->>D: exit status 0, summary
  D-->>W: succeeded
  W->>W: idle? then restart into the new release
  R-->>W: newer release seen (updates from elsewhere): ask, switch when idle
~~~

## When a switch may happen

`MainWindow.is_busy()` is true while a background job runs (counted through
the task runner's `started`/`finished` signals, see [GUI](gui.md)). An
offered switch is then kept in the `SwitchBanner` above the tabs, with the
reason, and retried after every job end and every status message, i.e. after
each user command. **Switch now** emits `MainWindow.cancel_requested`
(connected to `ProgressPanel.cancel`) and marks the switch as confirmed; it
happens as soon as the job has stopped. (`MainWindow.unsaved` can
still postpone switches; since 0.2.3 it is not wired, because open work is
handed over.)

## Handing the open work over

~~~mermaid
sequenceDiagram
  participant O as old window
  participant H as sessions/handover
  participant N as new window
  O->>H: handover.json + raw scans (photo, pages)
  O->>N: start stable launcher (detached)
  O->>O: quit, remove its work directory
  N->>H: take(): copy scans into its work directory
  N->>H: remove
  N->>N: select scanner, tab, show photo scan and pages
~~~

`GuiApplication.restart` writes the handover (`SessionHandover.save`)
before it starts the new process; if the start fails, the handover is
removed again. `GuiApplication.show` takes a waiting handover over
(`SessionHandover.take`) and passes it to `Workbench.restore`. A broken
`handover.json` is discarded. The directory is
`AppPaths.sessions_dir / "handover"`, i.e.
`~/.local/share/scanbench/sessions/handover`.

# For developers

[← Back to the main page](../../README.en.md) · [Guide](guide.md) · [All optimizations](tweaks.md) · [FAQ](faq.md) · [For developers](development.md) · [Українська](../uk/development.md)

How to run OptimaX from source, build the installer, run the tests and publish a release. Before a pull request, read [CONTRIBUTING.md](../../.github/CONTRIBUTING.md).

## Running from source

```bash
pip install -r requirements.txt
python optimizer.py              # normal start
python optimizer.py --dry-run    # preview: shows every command, changes nothing
python optimizer.py --lang=en    # language: uk, en, fr, zh, hi or pl
python optimizer.py --tray       # start minimized to the tray
python optimizer.py --selftest=report.json --selftest-ui   # self-test (changes nothing)
```

Service modes (called by the installer and Task Scheduler): `--maintenance`, `--set-autostart`, `--no-autostart`, `--uninstall [--revert-all]`, `--check-crash` (the “OptimaX Safety” task after changes). Windowless processes the program starts itself: `--freeze-watch` (the freeze catcher), `--hw-test=…`, `--vram-test`, `--gpu-bench`, `--gpu-probe`, `--dns-service`.

The **self-test** `--selftest` runs with a temporary settings folder and in preview mode: modules, translations, every tweak (reading state only), hardware detection, Rescue file generation, smart optimization logic, the ad blocker, and with `--selftest-ui` the main window with all sections and the result card. Next to the JSON report there is a short `report.md` and screenshots of the sections. The built `OptimaX.exe` can be checked the same way.

## Building

| Script | What it does | Result |
| --- | --- | --- |
| `packaging\build_installer.bat` | Builds the program folder (PyInstaller, onedir) and the installer (Inno Setup) | `Output\OptimaX-Setup-<version>.exe` and winget manifests |

You need Python 3.10+, and for the installer [Inno Setup](https://jrsoftware.org/isdl.php) 6.3+ or 7 (`winget install JRSoftware.InnoSetup`). The version is set in one place, `VERSION` in `src/core/engine.py`; `version_info.txt`, the installer and the manifests pick it up themselves.

The `packaging/` folder: `OptimaX.iss` (installer script), `OptimaX-Rescue.cmd` (the emergency rollback launcher for the Start menu), installer wizard images, `release.py` (version, `version_info.txt`, `buildinfo.py`, winget manifests, SHA256SUMS). In CI neither build script waits for a key press (the `CI` variable).

The built program checks for updates in the releases of `hatogg/OptimaX-by-X44TO`. For a fork, set `set OPTIMAX_UPDATE_REPO=owner/repo` before building.

### Code signing

Without a digital signature Windows SmartScreen shows “Unknown publisher”, and some antiviruses are wary of PyInstaller programs. If you have a certificate (Azure Trusted Signing, OV or EV):

```bat
set OPTIMAX_PFX=C:\certs\x44to.pfx
set OPTIMAX_PFX_PASS=password
packaging\build_installer.bat
```

The script signs `OptimaX.exe`, the installer and the uninstaller (`signtool` from the Windows SDK).

### Publishing a release

**Your own build:** run `packaging\build_installer.bat`, then `tools\publish_github.ps1 -Release`. The script creates the `v<version>` release with the files from `Output\` and their `SHA256SUMS.txt`; the CI release workflow sees that the release already exists and leaves your files as they are.

**Built by GitHub Actions:** the Actions tab → **Release** → **Run workflow** releases the version from `VERSION` in `src/core/engine.py`, and the workflow creates the `v<version>` tag itself. Or with a tag:

1. Bump `VERSION` in `src/core/engine.py`, run `python packaging/release.py version-info` and commit.
2. `git tag v6.3 && git push origin v6.3`, or in one step together with the code: `tools\publish_github.ps1 -Tag`.
3. The **Release** workflow checks that the tag matches the version, runs the whole CI (including the tweaks on real Windows), builds the installer and publishes the release: `OptimaX-Setup-<version>.exe`, `OptimaX-Rescue.cmd`, `SHA256SUMS.txt`, winget manifests. Installed copies see the update within a day.

**Beta.** The tag scheme is `v<version>-beta.<n>`, e.g. `v7.2.0-beta.1` (order: `7.2.0-beta.1` < `7.2.0-beta.2` < `7.2.0` < `7.2.1-beta.1`). Set `VERSION = "7.2.0-beta.1"` in `engine.py` and `MyAppVersion` in `packaging/OptimaX.iss`, run `python packaging/release.py version-info`, commit and run **Release** with the **prerelease** switch on (`gh workflow run release.yml --ref main -f prerelease=true -f full_checks=true`) or push the tag `v7.2.0-beta.1`. The release is marked pre-release: only users who picked the «Beta» channel in Settings get it; the «Stable» channel only reads `releases/latest`. The workflow refuses to publish a beta without the switch and a stable version with it. Beta notes: a `## [7.2.0-beta.1]` section in CHANGELOG.md or `docs/releases/7.2.0-beta.1.md`; «What's new»: the `"7.2.0-beta.1"` key in `whatsnew.NOTES`.

For signing in CI, add the repository secrets `OPTIMAX_PFX_BASE64` (the .pfx file in base64: `[Convert]::ToBase64String([IO.File]::ReadAllBytes("x44to.pfx"))`) and `OPTIMAX_PFX_PASS`.

To make the program installable with `winget install X44TO.OptimaX`, submit the manifests from `Output\winget\<version>\` to [microsoft/winget-pkgs](https://github.com/microsoft/winget-pkgs); the easiest way is `wingetcreate submit`.

## Tests and CI

`.github/workflows/ci.yml` runs on every push and pull request:

| Job | Where | What it checks |
| --- | --- | --- |
| **linux** | Ubuntu 24.04 | Translations, every tweak on five demo configurations (apply → journal → roll back), the Rescue file and rollback order, smart optimization logic, the live DNS filter (sockets, cache, TCP, API, DoH), the GPU test scene on Mesa OpenGL, the main window on real PyQt6 (offscreen) with all scenarios, a fake Windows that checks the checker itself, documentation links |
| **windows-tests** | Windows Server 2022 and 2025 | The same tests, plus the self-test from source on real hardware and Qt, in preview mode only |
| **windows-tweaks** | Windows Server 2022 and 2025 | **The real system.** Every reversible tweak that suits the machine: apply → the values really changed → roll back → *every* journal record restored the original state (registry, services, tasks, power) + side effects (power scheme, BCD, TCP, services). Then as a batch, like in the program: rollback through `OptimaX-Rescue.cmd /all` and separately through the journal |
| **windows-build** | Windows Server 2022 | The installer, `--selftest-ui` of the program, silent install → files, shortcuts, the Apps entry → the Rescue launcher → silent uninstall → nothing left behind |

Each job's summary is on the run page; reports and window screenshots are in the artifacts.

Not checked in CI: network tweaks that reconnect adapters (the machine would lose its connection), removing OneDrive and CompactOS. Defender, Recall, reserved storage and hibernation may not apply on a virtual machine; the report shows them separately without failing the build.

Locally:

```bash
pip install -r requirements.txt pytest cryptography
python -m pytest tests -v          # or without pytest: python tests/run_tests.py
```

The tests run only in preview mode with a temporary settings folder and change nothing. The exception is `tests/windows/tweak_roundtrip.py`: it **changes the system** and refuses to run without the `CI` variable (for a disposable virtual machine there is the `--yes-change-this-pc` flag).

## Project structure

```
OptimaX/
├── optimizer.py       ← main window, sidebar, tray, background timers, hotkeys
├── optimax_path.py    ← puts the module folders on sys.path (imports stay flat: import engine as E)
├── src/               ← program code (folders below)
│   ├── core/          ← engine: tweak catalog and journal (engine.py), settings, languages, path safety, updates, rollback, smart optimization
│   │     abtest baseline bugreport ecomode engine features guard hotkeys i18n lifecycle modes power report rescue secfs selftest shellrestart telemetry transfer updater verify whatsnew whyzero wuhold
│   ├── ui/            ← widgets and theme, motion, smart optimization window, FPS overlay, result card, QR
│   │     game_ui netpath_ui onboarding overlay_ui qr sharecard smart_ui ui_kit ui_motion
│   ├── pages/         ← app pages (pages_*.py)
│   ├── lang/          ← uk / en strings (lang_*.py) and the fr / zh / hi / pl layer (lang_more.py), registered in core/i18n.py
│   ├── hw/            ← hardware and diagnostics: detection, sensors, CPU-Z, Hardware Center tests, drives, BSOD, PC Health
│   │     acready boottime bottleneck cpusensors cpuz crashlog display dumpanalyzer gameready hardware healthcheck hwinfo hwnative hwreport hwtests memtools monitor native pawnio perfdiag procmon sensors stability storagehealth
│   ├── gpu/           ← graphics cards: GPU test, card selection, GPU-Z, fans and undervolt, NVIDIA profile, mining cards
│   │     gamedb gameengine gpubench gpudiag gpuinfo gpuselect gputune gpuz mining nvdrs overlay vibrance vramtest
│   ├── games/         ← games: library, game profiles, FPS test, latency test, freeze catcher
│   │     anticheat bgrules fpstest freezecatch gamepresets gameprof gamereport gamescene latencytest library steamopt unhobblex winkey
│   ├── mouse/         ← mice: detection, ASUS / ATK / Razer / Rapoo / SinoWealth protocols, settings
│   │     mice mouse_asus mouse_atk mouse_rapoo mouse_razer mouse_sino mousetools
│   ├── net/           ← network: DNS and ping, ad blocking (DNS filter), phone monitor
│   │     adblock gameserver netlab netpath phonemon
│   ├── programs/      ← programs: winget, Repair winget, third-party benchmarks
│   │     apps benchtools dxruntime wingetfix
│   ├── sound/         ← Sound: settings, engine and devices, soundboard
│   │     soundboard soundcfg sounddev soundengine
├── assets/            ← icon.ico, icon.png, bench.png (GPU test scene preview)
├── native/            ← optimax-native Rust helper (Cargo), built by build_installer.bat
│   └── sound/         ← optimax_sound.dll (microphone processing) and optimax-sound.exe (soundboard)
├── pawnio/            ← PawnIO modules (put there by CI)
├── packaging/         ← build_installer.bat (installer), OptimaX.iss, OptimaX-Rescue.cmd, release.py, version_info.txt
├── tests/             ← tests (pytest), tests/windows/ — real-Windows checks for CI
├── .github/           ← CODE_OF_CONDUCT.md, CONTRIBUTING.md, SECURITY.md, ci.yml, release.yml, pages.yml, issue and PR templates
├── docs/              ← guide, FAQ, list of optimizations (uk, en), pictures
├── site/              ← the program's GitHub Pages site
├── tools/             ← gen_docs.py (optimization list from code), build_site.py, publish_github.ps1
└── requirements.txt
```

To add your own optimization, one `tw(...)` line in `engine.py` and a line with its title and description in `src/lang/lang_tweaks.py` are enough: the interface, profiles, search, review, guard and rollback pick it up on their own.

## Optimization list in the docs

`docs/uk/tweaks.md` and `docs/en/tweaks.md` are generated from the code: `python tools/gen_docs.py`. CI checks that they are current, so after changing a tweak run the script and commit both files.

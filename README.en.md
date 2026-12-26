<p align="center">
  <img src="docs/assets/banner-en.png" alt="OptimaX — Windows optimization you can measure" width="100%">
</p>

<p align="center">
  <a href="https://github.com/hatogg/OptimaX-by-X44TO/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/hatogg/OptimaX-by-X44TO?style=flat-square&label=release&color=5B8CFF"></a>
  <a href="https://github.com/hatogg/OptimaX-by-X44TO/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/hatogg/OptimaX-by-X44TO/ci.yml?branch=main&style=flat-square&label=CI"></a>
  <a href="https://github.com/hatogg/OptimaX-by-X44TO/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/hatogg/OptimaX-by-X44TO/total?style=flat-square&label=downloads&color=9B6BFF"></a>
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?style=flat-square&logo=windows&logoColor=white">
  <a href="LICENSE"><img alt="AGPL-3.0 license" src="https://img.shields.io/badge/license-AGPL--3.0-3DD68C?style=flat-square"></a>
  <a href="https://optimax.x44to.xyz/vt.html"><img alt="VirusTotal scan" src="https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fhatogg%2FOptimaX-by-X44TO%2Fbadges%2Fvt-en.json"></a>
</p>

<p align="center"><a href="README.md">Українська</a> &nbsp;|&nbsp; <b>English</b></p>

**OptimaX** is a free Windows 10 and 11 app that first figures out what hardware your PC has and then suggests an optimization plan. You see every change before it's applied, the result is checked with FPS measurements, and changes roll back to *your* original values (irreversible actions are marked). For gaming PCs, laptops, old computers and server Xeons on X99 boards.

<p align="center">
  <a href="https://github.com/hatogg/OptimaX-by-X44TO/releases/latest"><img alt="Download the installer" src="https://img.shields.io/badge/Download-installer-5B8CFF?style=for-the-badge&logo=windows&logoColor=white"></a>
  &nbsp;
  <a href="https://optimax.x44to.xyz/"><img alt="Website" src="https://img.shields.io/badge/Website-OptimaX-181D27?style=for-the-badge"></a>
</p>

<p align="center">
  <img src="docs/assets/screens/en/analysis.png" alt="OptimaX main screen: a dashboard with the PC score, quick actions and live readings" width="88%">
</p>

## What it does

<table>
<tr>
<td width="50%" valign="top">

### Smart optimization

Measures FPS before and after and keeps only what doesn't hurt: if things got worse, it finds the culprit by splitting the changes in halves and removes it. “Proven” is shown only for changes measured on their own.

<img src="docs/assets/screens/en/smart.png" alt="Smart optimization: before and after measurements, the FPS gain shown with its measurement error">
</td>
<td width="50%" valign="top">

### Before/after FPS test

3–5 runs in a row and the median: average FPS, 1% and 0.1% lows, stutters and frame pacing through PresentMon. The gain is shown with its measurement error, so you see whether it's real. If it got worse, one button rolls back the changes between the measurements.

<img src="docs/assets/screens/en/fps-test.png" alt="Before/after FPS test with a frame-time graph">
</td>
</tr>
<tr>
<td valign="top">

### Every change in plain sight

Before applying, the plan is colour-coded: red affects everyday habits, yellow is moderate, blue is safe. For every item you see exactly what will change.

<img src="docs/assets/screens/en/review.png" alt="Review of changes before applying">
</td>
<td valign="top">

### Emergency rollback

After changes OptimaX watches for blue screens and crash restarts for three days and offers to roll back exactly that batch. `OptimaX-Rescue.cmd` rolls everything back even from Safe Mode.

<img src="docs/assets/screens/en/crash-banner.png" alt="Banner after a crash restart">
</td>
</tr>
<tr>
<td valign="top">

### Own GPU test and stress test

A heavy 3D scene with a score and 1% lows. Every 10 seconds the stress test compares a check frame bit for bit, so an unstable overclock or undervolt shows up, not only overheating.

<img src="docs/assets/screens/en/gpu-test.png" alt="OptimaX GPU test">
</td>
<td valign="top">

### Ad blocker like Pi-hole

A DNS filter right on your PC: statistics, query log, StevenBlack and HaGeZi lists, encrypted DNS, protection for the whole home network. No Raspberry Pi needed.

<img src="docs/assets/screens/en/ad-blocker.png" alt="Ad blocker panel">
</td>
</tr>
<tr>
<td valign="top">

### Why is it lagging?

While you play, it watches the CPU, GPU, memory, disk and temperatures, then names the main limit (CPU, GPU, memory, drive, overheating) and explains in plain words what to do about it.

<img src="docs/assets/screens/en/diagnose.png" alt="Lag diagnostics">
</td>
<td valign="top">

### Result card

An image for Telegram, Discord or a forum: FPS before and after, Windows boot time, processes, memory. Only numbers that were actually measured.

<img src="docs/assets/screens/en/share-card.png" alt="Result card for social networks">
</td>
</tr>
<tr>
<td colspan="2" valign="top">

### Memory: an honest clean-up

How much RAM is really in use and what holds it. “Free up memory” trims only apps asleep in the background and clears the cache — never the game, the active window, system processes or the antivirus. It shows before → after, and a minute later how much stayed free.

<p align="center"><img src="docs/assets/screens/en/memory.png" alt="The Memory page: RAM in use, what holds it, and the Free up memory button" width="70%"></p>
</td>
</tr>
</table>

Also: **PC health** (one Windows check-up with a 0–100 score: drives, crashes, drivers, updates, antivirus, firewall, UAC, SMBv1, time and sound — explained, with safe fixes you can roll back), **Why did the PC crash?** (blue screens and sudden restarts from the Windows log in plain words), **Why does it freeze?** (a background freeze catcher: driver, drive, graphics card, AMD fTPM or firmware), a **game library** with covers, launch, play time, FPS history, a profile on every game's card (including NVIDIA color vibrance) and PhysX on all cores for older games (UnhobbleX), **Sound** (an equalizer with game presets, a microphone with noise reduction, a soundboard, VST 2), an after-game report, removal of Edge and other built-in apps, a **phone monitor** via a QR code, a simple view with one Optimize button, settings transfer to another PC, Safe, Gaming, Low-end PC and Manual modes that build the plan for your PC, a wizard and an expert menu with 130 optimizations in 17 sections, 6 profiles (gaming PC, laptop, old PC, Xeon / X99…), game mode with “Lowest latency” and “Stable frametime” profiles, **games on a P106 / P104 / CMP mining card** (Universal GPU Renderer: a render mode per game — native, DXVK for DirectX 9–11, Mesa for OpenGL — and a check of which card really renders the game), per-game cores on Ryzen X3D and Intel with P/E cores, a settings guard after Windows updates, trial mode, the fastest DNS and ping to game servers, cleanup and a disk analyzer, app updates through winget. Full description in the [guide](docs/en/guide.md).

<sub>Screenshots were taken in preview mode on a demo configuration; the numbers illustrate the interface, they don't promise a gain on your PC.</sub>

## How it works

1. **Analysis.** OptimaX detects the CPU (P/E cores, AMD X3D, Xeon), graphics cards, memory, drives, monitor and battery and shows the weakest spot of the build.
2. **Plan.** A mode (Safe, Gaming, Low-end PC) builds the plan for your hardware and for what limits your FPS; the wizard asks a few simple questions, and the expert menu gives full control over every item.
3. **Review.** You see every change before it's applied. Anything that harms your particular hardware (such as turning off Game Bar on Ryzen X3D) is blocked with an explanation.
4. **Apply.** A Windows restore point first, then the changes with a console and a Stop button. Optionally, trial mode until the next restart.
5. **Measure.** The FPS test or smart optimization shows whether things really got better — with the measurement error — and changes that hurt your particular PC are removed.

## Safe by design

- Every change is written to a journal **before** it happens and restored to your original value, not to a “default”. If OptimaX crashes in the middle of a change, it reverts what had already changed on the next start.
- The journal has a backup copy, and before its first change OptimaX records your original Windows settings — even if the journal is lost, it finds and reverts its changes.
- Updates run only after a check: the SHA-256 must match and the digital signature, if there is one, must not be broken; if OptimaX itself is signed, the update must be signed by the same publisher. The check is repeated right before launch.
- `OptimaX-Rescue.cmd` duplicates the journal as Windows commands: it works without the program, from Safe Mode.
- Before every release, GitHub Actions on clean Windows Server 2022 and 2025 applies the reversible tweaks that can be tested there, checks that they worked, rolls them back and checks that everything returned. Irreversible, network and inapplicable ones are skipped.
- Preview mode `--dry-run` shows every command without changing anything.
- All the code is open, under the GNU AGPL-3.0-or-later license (MIT up to and including 7.2.1).

## Installation

1. Download `OptimaX-Setup-<version>.exe` from the [latest release](https://github.com/hatogg/OptimaX-by-X44TO/releases/latest) and run it.
2. Pick a language (Українська, English, Français, 中文, हिन्दी or Polski); it also becomes the program's language. In the last four, optimization descriptions are still in English.
3. On the main screen click Start the wizard or open the Expert menu.

You need Windows 10 1809+ or Windows 11 (64-bit) and administrator rights; the program asks for them on its own.

> Windows SmartScreen may show “Unknown publisher” because the file isn't signed with a paid certificate. Click More info → Run anyway. You can check that the file wasn't tampered with using `SHA256SUMS.txt` in the release.

## Documentation

| Page | What's inside |
| --- | --- |
| [Hardware Center](docs/en/hardware-center.md) | Hardware diagnostics and tests, the system latency test, GPU fans & undervolt (test mode), the FPS overlay, reports, what existed and what was added |
| [Guide](docs/en/guide.md) | Everything it can do: smart optimization, emergency rollback, benchmarks, ad blocker, install and uninstall |
| [All optimizations](docs/en/tweaks.md) | 130 changes with explanations, profiles and a rollback mark, generated from the program code |
| [FAQ](docs/en/faq.md) | Administrator rights, antivirus, SmartScreen, what to do if Windows doesn't start |
| [For developers](docs/en/development.md) | Running from source, building the installer, tests, CI, publishing a release |
| [Code signing and privacy](docs/en/code-signing.md) | The code signing policy (SignPath), roles, which network requests the program makes and why |
| [Changelog](CHANGELOG.md) | What's new in every version |

## Contributing

Found a bug or have an idea for a new optimization? [Open an issue](https://github.com/hatogg/OptimaX-by-X44TO/issues/new/choose). Pull requests are welcome: how to add an optimization in two lines and run the tests is in [CONTRIBUTING.md](.github/CONTRIBUTING.md). Report vulnerabilities privately as described in [SECURITY.md](.github/SECURITY.md).

## Support

OptimaX is free, with no ads and no paid features. If it helped you, you can support development through the [Monobank jar](https://send.monobank.ua/jar/8c6mp6KcpG). A star on GitHub and a post about your result help a lot too.

## License

[GNU AGPL-3.0-or-later](LICENSE) © X44TO. Mouse protocols are derived from [OpenMouse](https://github.com/OpenMouse-Project/openmouse) (AGPL-3.0-or-later). Versions up to and including 7.2.1 were released under MIT.

Free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org) (from the first signed release; [code signing policy](docs/en/code-signing.md)).

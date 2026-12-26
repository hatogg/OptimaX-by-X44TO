# OptimaX guide

[← Back to the main page](../../README.en.md) · [Guide](guide.md) · [All optimizations](tweaks.md) · [FAQ](faq.md) · [For developers](development.md) · [Українська](../uk/guide.md)

Everything the program can do, from the first analysis to the emergency rollback. The full list of changes is in [All optimizations](tweaks.md), answers to common questions are in the [FAQ](faq.md).

## Contents

- [How it works](#how-it-works)
- [What other optimizers don't have](#what-other-optimizers-dont-have)
- [Sections of the program](#sections-of-the-program)
- [Optimization modes](#optimization-modes)
- [Profiles](#profiles)
- [Smart optimization](#smart-optimization)
- [Emergency rollback](#emergency-rollback)
- [Benchmarks](#benchmarks)
- [Game library](#game-library)
- [PC health](#pc-health)
- [Why did the PC crash?](#why-did-the-pc-crash)
- [Why does it freeze?](#why-does-it-freeze)
- [Phone monitor](#phone-monitor)
- [Simple view, What's new, settings transfer, error reports](#simple-view-whats-new-settings-transfer-error-reports)
- [Mining graphics card (P106, P104, CMP)](#mining-graphics-card-p106-p104-cmp)
- [Ad blocker (like Pi-hole)](#ad-blocker-like-pi-hole)
- [Result card](#result-card)
- [Installation](#installation)
- [Safety and rollback](#safety-and-rollback)
- [System requirements](#system-requirements)

## How it works

1. **Analysis.** OptimaX detects the CPU (including P/E cores, AMD X3D and Xeon), graphics cards, memory, drives, monitor and battery, and shows the optimization and privacy levels, the speed-up potential and the weakest spot of the build.
2. **Choose a path.** The *Wizard* asks a few simple questions and builds a plan for you. The *Expert menu* has 130 optimizations in 17 sections, each with an explanation, its current state and the exact list of changes.
3. **Review the changes.** Before anything is applied, the plan is colour-coded: red affects everyday habits, yellow is a moderate change, blue is safe.
4. **Apply.** First a Windows restore point, then the changes with a console, progress and a Stop button. Optionally, **Trial mode**: after a restart OptimaX asks whether to keep the changes and puts everything back if nobody answers.
5. **Check.** The **Before/after FPS test** shows whether things really got better, and **Why is it lagging?** explains what slows a game down. **Smart optimization** does this on its own: it measures before and after, keeps only what doesn't hurt and finds a harmful change by splitting the changes in halves, then removes it. “Proven” applies only to changes measured on their own; a batch gain doesn't make each change in it proven.
6. **Rollback and guard.** Every change is written to a journal and restored to *your* original value. The **Settings guard** notices when a Windows update brings back ads, Copilot or telemetry and offers to apply your settings again.
7. **Emergency rollback.** If the PC crashes with a blue screen or freezes after the changes, OptimaX offers to roll back the latest batch. The **OptimaX-Rescue.cmd** file rolls everything back even from Safe Mode, without starting the program.

OptimaX won't let you turn on something that harms your particular hardware. For example, on AMD Ryzen 7950X3D / 7900X3D / 9950X3D / 9900X3D it blocks turning off Game Bar, core parking and Ultimate Performance: the AMD driver relies on them to keep games on the 3D V-Cache die.

## What other optimizers don't have

| Feature | What it does |
| --- | --- |
| **Why is it lagging?** | Watches the CPU, GPU, memory, video memory, disk, temperatures and background processes for 30–120 seconds while you play, then explains in plain words: overheating and throttling, CPU bottleneck, not enough memory, a background app eating the CPU, disk at 100% |
| **Before/after FPS test** | Average FPS, 1% and 0.1% lows, stutters and a frame-time graph through PresentMon (Intel, MIT). If things got worse, one button rolls back the changes made between the two measurements |
| **Settings guard** | After Windows updates and every 6 hours it checks that your changes still apply; anything Windows reverted is applied again with the same backups |
| **Trial mode** | Changes last until a restart; then OptimaX asks whether to keep them and rolls them back if there is no answer within 2 minutes |
| **Cores for each game** | Pins the game to the 3D V-Cache die on Ryzen X3D, to the P-cores on Intel 12th–14th gen and Core Ultra, and to one NUMA node on dual-socket Xeons |
| **Background balancer** | Like ProBalance in Process Lasso, but free: while you play it lowers the priority of apps that suddenly load the CPU, then restores it |
| **Refresh rate by power source** | 60 Hz on battery, the maximum on the charger |
| **Build check** | Monitor plugged into the motherboard, graphics card running at PCIe x4/x8, Resizable BAR off, SSD wear and temperature, games on an HDD, overheating at idle |
| **Forum report** | Hardware, build check, changes, diagnostics and tests in one HTML file or as text for a chat |
| **Own GPU test and stress test** | A heavy 3D scene with a score, 1% lows and a before/after comparison; every 10 seconds the stress test compares a check frame bit for bit, so an unstable overclock or undervolt shows up, not only overheating |
| **Ad blocker like Pi-hole** | A DNS filter right on your PC: statistics, query log, StevenBlack/HaGeZi/OISD lists, encrypted DNS, protection for the whole home network, without a Raspberry Pi or a separate server |
| **Smart optimization (A/B)** | Measures FPS before and after and keeps only what helps; if things got worse it finds the culprit by splitting the changes in halves and removes it. It can also check changes applied earlier |
| **Emergency rollback** | Watches for blue screens, crash restarts and graphics driver failures after the changes and offers to roll back exactly that batch. OptimaX-Rescue.cmd rolls everything back from Safe Mode without the program |
| **PC health** | One Windows check-up with a 0–100 score: drives, stability, devices, updates, antivirus, firewall, security settings, time, sound. Explained in plain words, with the command to check it yourself and safe fixes you can roll back |
| **Why did the PC crash?** | Blue screens and sudden restarts from the Windows log in plain words: what happened, what is usually to blame, which game was running and what to do |
| **Why does it freeze?** | A background freeze catcher: when everything hangs for 1–5 seconds, OptimaX shows what the system was doing — a driver, the drive, the graphics card, AMD fTPM or something outside Windows — and deep WPR recording names the exact driver |
| **Phone monitor** | Temperatures, load and the game's FPS on your phone over the home network — no app, just a QR code |
| **Result card** | An image for social networks and forums: FPS before/after, Windows boot time, processes, memory, services, ping, blocked ads. Only numbers that were actually measured |
| **Tested on real Windows** | Before every release, CI on clean Windows Server 2022 and 2025 applies the reversible tweaks that can be tested there, checks that they worked, rolls them back and checks that everything returned exactly, and once more as a batch through OptimaX-Rescue.cmd. Irreversible, network and inapplicable ones are skipped |

## Sections of the program

| Section | What's there |
| --- | --- |
| **Dashboard** | Optimization and privacy levels, speed-up potential, weakest spot, your PC, build check, live readings, before and after with a card for social networks, notices from the settings guard, trial mode, emergency rollback and about a PC crash; in the simple view — a PC score, one Optimize button and problems with Fix |
| **Optimization** | Wizard and Expert menu, 6 profiles, search, 17 sections in two parts — Speed (what shows up in measurements) and Comfort and privacy, “What will change” for every item, colour-coded review before applying, trial mode, smart optimization. Built-in apps removes Edge (WebView2, bookmarks and passwords stay), Copilot, Teams, News and more; this can't be rolled back, and you see the list first |
| **Library** | All games from Steam, Epic, GOG, Ubisoft and My games with covers, launch with game mode, graphics settings and an FPS limit in the game's file, play time, FPS history and a profile right on each game's card (priority, cores, power, NVIDIA color vibrance), whether the PC is ready for the game's anti-cheat, “PhysX on all cores” (UnhobbleX) for older games |
| **Games** | Game mode (services, background apps, memory, power, timer, Do Not Disturb, background balancer, auto mode — also for Steam / Epic / GOG / Ubisoft games; “Lowest latency” and “Stable frametime” profiles, global or per game); per game: priority, discrete GPU, no Fullscreen Optimizations, cores; an after-game report (Last game: FPS, stutters, what loaded the CPU); interrupts for shooters and MSI mode; on a PC with a mining card — “Games on the P106” (Universal GPU Renderer: a render mode per game, a check of which card renders it, driver, PCIe, memory and shader cache analyzers) |
| **Diagnostics** | PC health with a score and fixes, Why is it lagging? (with PresentMon frames, stutter causes and a history of runs), before/after FPS test with a graph, further down — Why did the PC crash? with a memory test and dump analysis, Why does it freeze? (the freeze catcher) |
| **Benchmarks** | Smart optimization (an A/B test of changes on the GPU test or your game), OptimaX GPU test (1080p, 1440p, 4K), 5–60 minute stress test with a stability check and sensors, result history; FurMark 2 with an automatic result, Superposition, Cinebench, OCCT, CrystalDiskMark, 3DMark |
| **Hardware Center** | Hardware diagnostics and tests: hardware info, CPU, GPU, VRAM, RAM, disks (SMART / NVMe, speed, surface read), display, peripherals, stress tests with an emergency stop, background processes during games, a build check with fix buttons, GPU overclocking with MSI Afterburner, HTML / JSON / PDF reports and an FPS overlay — [details](hardware-center.md) |
| **Laptop** | (shown on laptops only) Battery wear, power on AC and battery, cool mode, sleep without drain, classic S3 sleep, refresh rate by power source, charge limit (ASUS and Dell right from the program, for other makers where to find it in their utility) |
| **Cleanup** | One-time actions: cleanup and repair, shader cache, disk check; the “What takes up space” tab (disk analyzer) and “Old drivers” (old versions in the driver store) |
| **Startup apps** | Apps from the registry, startup folders and Task Scheduler, with switches |
| **Apps** | Update all apps through winget, install popular apps for gaming and work |
| **Sound** | Headphone equalizer with game presets, microphone with noise suppression, auto level and effects, soundboard with hotkeys, VST 2 plugins — for every program at once. While Sound is on, Windows accepts audio modules without a Microsoft signature and some DRM-protected video may not play; Turn off puts everything back |
| **Network** | Fastest DNS (Cloudflare, Google, Quad9, AdGuard, OpenDNS against yours) with DNS-over-HTTPS, ping and jitter to 12 data-centre regions and to your own server, bufferbloat test graded A+…F |
| **Ad blocker** | A Pi-hole-style DNS filter: 24-hour statistics, query log, top blocked domains, devices, 13 lists, custom rules, pause, whole-network mode; light mode with AdGuard DNS or Control D in one click |
| **Backups** | Change journal with rollback, emergency rollback and OptimaX-Rescue.cmd, settings guard, Windows restore points, settings profiles |
| **Settings** | Language, tray, autostart, scheduled maintenance, hotkeys (Ctrl+Alt+G for game mode, Ctrl+Alt+M to clean memory, Ctrl+Alt+Shift+E for Eco), simple view, What's new, report a problem, settings transfer to another PC |

## Optimization modes

The Modes tab on the Optimize page. A mode is not a fixed list: the plan is built for your PC.

| Mode | For whom | What it considers |
| --- | --- | --- |
| **Safe** | Minimal risk | Only low-risk changes, each one reversible; services, power and drivers stay untouched |
| **Gaming** | Max FPS, with proof | The profile for your hardware + what limits FPS: on a GPU-bound PC CPU tweaks are skipped; on an overheating one, nothing that adds heat. After applying, it measures and removes what hurts |
| **Low-end PC** | Little RAM, an HDD, old hardware | Frees RAM and disk; if the diagnosis sees RAM or disk running short, it adds changes for exactly that |
| **Manual** | Full control | The expert menu with nothing preselected |

**What limits FPS** comes from “Why does it lag?” or from the in-game FPS test (the diagnosis runs alongside the frame capture); the newest result is used. A limit counts only if it held for at least half of the measurement.

**What smart optimization proved on this PC:** a change found harmful is never offered in any mode; a change that twice showed no effect beyond the measurement error is not offered in Gaming. Under each mode, “Left out” lists every excluded change with the reason.

## Profiles

| Profile | For whom |
| --- | --- |
| **Full** | A gaming PC, maximum FPS: CPU, GPU, network, timers. Leaves Defender and OneDrive alone |
| **Medium** | Most people: a balance of speed and stability |
| **Light** | A first try: only safe cleanup and privacy |
| **Laptop** | Laptops: full speed on the charger, saving on battery, no aggressive CPU tweaks |
| **Old PC** | 2–4 GB of memory, an HDD, Celeron / Pentium: no animations or background apps, frees up space |
| **Xeon / X99** | Server CPUs on Chinese X99 / X79 boards: aggressive Turbo, 100% minimum processor state |

The recommended profile for your PC is marked automatically.

## Smart optimization

A regular optimizer applies everything and hopes for the best. Smart optimization checks:

1. **Measure before**, three times: the median (one bad run can't shift it) and how much results vary on your PC — the measurement error.
2. **Apply** the plan. If it contains changes that work only after a restart, OptimaX asks you to restart and continues on its own after you sign in.
3. **Measure after**, also three times. A gain counts as proven only if it exceeds the measurement error (95%, depending on the number of runs). Better: the changes stay. Worse, or “hidden worse” (some changes help while one hurts): the search starts. No proven gain: one button removes the performance changes with no effect.
4. **Find the culprit by halving:** temporarily turn off half of the changes, measure, compare. A few measurements are enough to find one or two harmful changes among 20–40; they are removed and the rest stay. A difference within the error (at least ±2%) doesn't count as harm; on pure noise a false “better” or “found harm” happens in no more than ~5% of sessions.

You can measure with the **OptimaX GPU test** (30 seconds, 1280×720, lighter quality) or with **your own game** through PresentMon (45 seconds, just play as usual). **Check my changes** does the same with what you applied earlier. Stopping in the middle of the search brings back everything that was turned off temporarily.

Turn it on with the “Smart optimization — measure before and after” switch on the review screen, or from the card at the top of the Benchmarks section.

## Emergency rollback

After every batch of changes OptimaX watches the Windows event log for three days: a blue screen (event 1001), a crash restart or power loss (41, 6008), a graphics driver failure (4101). If that happens after the changes, a red banner appears on Analysis, and after you sign in to Windows OptimaX asks on its own: **“Roll back these changes?”** Only the latest batch is rolled back; the “It wasn't OptimaX” button dismisses the warning.

**OptimaX-Rescue.cmd** is a plain command file that OptimaX rewrites after every change. It contains all rollback commands from the journal (`reg`, `sc`, `schtasks`, `powercfg`, `bcdedit`, PowerShell) and needs neither Python, nor Qt, nor the program itself.

**If Windows doesn't start normally:**

1. Interrupt the boot three times with the power button, or hold Shift and click Restart on the sign-in screen.
2. Troubleshoot → Advanced options → Startup Settings → Restart → **4** (Safe Mode).
3. Open `C:\ProgramData\OptimaX\rescue\OptimaX-Rescue.cmd` (or the “OptimaX — Emergency rollback” shortcut in the Start menu).
4. Choose **1** for the latest batch of changes or **2** for everything OptimaX changed. Restart.

Without the menu: `OptimaX-Rescue.cmd /last` or `/all` (the exit code is the number of failed steps). When OptimaX starts again it sees what the file has already rolled back and removes those entries from the journal.

## Benchmarks

The **OptimaX GPU test** is a scene of its own: a neon city with the OptimaX logo, ray tracing in a fragment shader, soft shadows, reflections and glow. The test runs as a separate process in its own window (Esc stops it), so even a graphics driver crash won't close the program.

On a laptop with two GPUs or a PC with a mining card there is a **Graphics card** row above the start button: “Auto — high performance” or a specific card. OptimaX asks for the chosen card in the way that suits it (the NVIDIA Optimus driver, the Windows Graphics setting with your consent, Mesa for a mining card), and after the run checks who actually rendered: the result is labelled “confirmed”, “per the OpenGL driver” or “wrong card”. Runs on different cards are never compared with each other.

| Mode | What is measured |
| --- | --- |
| **Benchmark** (1 min, 1080p / 1440p / 4K) | Score = average FPS × 100, minimum FPS, 1% low, temperature, clocks and power draw (NVIDIA). The scene renders at a fixed resolution whatever the window size, so results are comparable |
| **Stress test** (5, 15, 30, 60 min) | Every 10 seconds a check frame that matches bit for bit on a healthy card. Verdict: stable / rendering errors / overheating / clocks dropping (from sensors and FPS drops) / driver crash |

Every result is kept in the history with the percentage against the previous run of the same test and the number of OptimaX changes between them, so you can see what the optimization gave.

**Other benchmarks** install through winget and start in one click: FurMark 2 (OptimaX runs the benchmark and reads the score, FPS and temperature), Unigine Superposition, Cinebench R23, OCCT, CrystalDiskMark and 3DMark (through Steam).

## Game library

The **Library** section gathers games from Steam, Epic, GOG, Ubisoft and My games in one place (the list refreshes once a day and with the Refresh button).

- **Covers** come only from Steam's local cache — nothing is downloaded; other games get a tile with the exe's icon and the name.
- **Play** starts the game through its launcher (steam://, Epic, Ubisoft Connect) or the exe itself — always as the user, like from the desktop, even though OptimaX runs as administrator (otherwise the game's settings and saves would belong to the administrator, and overlays and mods might not work).
- **Game mode on launch** (switch): game mode turns on before the launch and off by itself when the game closes.
- **Play time and sessions.** OptimaX notices when a game starts and closes: total time, last played, number of sessions. A session that didn't close because the PC itself went down is marked — that's how Why did the PC crash? knows what was running.
- **FPS history** (the Record FPS while playing switch, through PresentMon, which comes with the installer): after 2 minutes of play and then every 15 minutes, 60 seconds of recording while the game is in front. A chart of average FPS and 1% lows per game shows whether FPS dropped after a driver, Windows or game update.
- On a PC with a **mining card** the game's render mode and its last check are shown, and Mining card mode opens the mode choice.
- **Game profile** on the game's card: priority, cores, power and NVIDIA color vibrance apply while the game runs and go back after you exit.
- **PhysX on all cores (UnhobbleX).** For Borderlands 2, Metro 2033 and Last Light, Batman: Arkham Asylum and City, Mafia II, Mirror's Edge and Cryostasis Tech Demo a button downloads and opens UnhobbleX (free software, MIT), which spreads PhysX physics across all cores. OptimaX accepts only the unchanged official archive; the UnhobbleX panel itself changes and restores the game's files.

## PC health

The first card on the **Diagnostics** page. Check (up to a minute, read-only) gives a 0–100 score and Problem / Warning / Info / OK cards; the OK ones are folded. Every card says what was found, **why it matters**, **what to do**, and the PowerShell command to check it yourself.

| Check | What is looked at | Problem when |
| --- | --- | --- |
| Drives | SSD health, wear and temperature, free space | < 10 GB free; < 25 GB or < 10 % — warning; health not Healthy, wear from 80 %, over 70 °C |
| Stability | Blue screens, sudden shutdowns, WHEA, memory test (30 days, as in Why did the PC crash?) | A blue screen in 7 days or two in 30 |
| Devices | Devices with an error code in Device Manager (turned off by hand is not an error) | Graphics, drive or network — problem; others — warning |
| Windows Update | Last installed update (Defender updates don't count), failed ones with their error code, pending restart, pause | Over 40 days — warning, over 70 — problem |
| Antivirus | Real-time protection, signature age, quick scan, active threats; another antivirus is OK | Protection off, signatures older than 14 days, threats |
| Firewall | Domain, private and public profiles; another firewall is OK | Off on the public network |
| UAC, SMBv1, Remote Desktop, automatic sign-in, AutoPlay | Windows security settings | UAC off, RDP without NLA; SMBv1 and sign-in with a password in the registry — warning |
| Time | Difference from time.windows.com, time service | Over 60 s — warning, over 5 min — problem |
| Sound | Audiosrv and AudioEndpointBuilder services, active devices | A service stopped, no playback device |
| Uptime | Time since the last restart (Fast Startup aware) | Over 7 days |

**Fixes.** Fix all safe issues builds one plan of steps that turn nothing off: update signatures, turn real-time protection on, sync time, scan for hardware changes, restart sound. Untick anything; a failed step doesn't stop the next one. The rest (a Defender quick scan — it loads the PC for 5–15 minutes, turn the firewall or UAC on, turn SMBv1 off, NLA for RDP, turn off automatic sign-in or AutoPlay, reset Windows Update, turn the time service on) has its own button that says what may stop working. Settings changes go to the rollback journal (Backup page, `OptimaX-Rescue.cmd`), with a restore point before the first one. After a fix OptimaX checks again and says honestly: Fixed, Still a problem, Failed or After a restart.

Privacy: OptimaX never reads the automatic sign-in password — it only checks that the value exists; the fix deletes it without saving it, so undo restores the setting but you'll have to enter the password again. No command turns the antivirus off or adds exclusions to it. The check summary is in the forum report, without PC, user or network names.

## Why did the PC crash?

A card on the **Diagnostics** page reads the last 30 days of the Windows log (read-only) and explains in plain words:

- **Blue screen** — the code and name (for example `0x116 VIDEO_TDR_FAILURE`), what is usually to blame (graphics driver or card, memory, a device driver, disk, CPU, a hardware error) and what to do;
- **Sudden shutdown without a blue screen** — power was lost or the PC froze solid: most often the power supply, overheating or a power surge; a **power-button shutdown** is shown separately;
- **Graphics driver resets** without a restart (Display 4101, nvlddmkm), **WHEA hardware errors** (corrected ones too), codes from the dumps in `C:\Windows\Minidump` and the result of the **Windows memory test**.

OptimaX knows which game was running at the moment of the crash from its own game sessions (see Library). On a PC with a mining card, if the crash happened in a game, the advice “first return the game to the Original mode” has a button that opens exactly that choice — nothing changes without your confirmation. Test memory opens Windows Memory Diagnostic (it runs after a restart, 10–20 minutes); the result appears here. After it starts, OptimaX itself shows a notice about a new crash on the home page (unless it followed its own changes — the emergency rollback already asks about those).

What OptimaX doesn't guess: the “guilty driver” can't be found in a dump without debug symbols, so the cause is named by the code and category.

## Why does it freeze?

A card on the **Diagnostics** page for freezes where everything hangs for 1–5 seconds at once — picture, video, and sound stuttering like a machine gun — whether it's a game or the browser.

- **Catch freezes in the background** starts a separate lightweight process while OptimaX is open or in the tray (under 1% CPU). Its thread, at the highest normal priority, wakes every 50 ms: ordinary load doesn't delay it, so if it “overslept” by more than half a second, the whole system stopped. Sleep and hibernation don't count.
- Each freeze shows a **cause and evidence**: what the Windows counters showed during the freeze itself (DPCs and interrupts on the hottest core, CPU, disk, memory, the busiest process), log events next to it (WHEA hardware errors, drive resets, the graphics driver, USB, network, TPM) and what was on screen. Causes: hardware error, drive, graphics driver, a driver with overly long DPCs (network, USB or other), an overloaded drive, low memory, CPU — or “Windows was doing nothing”: something outside Windows stopped the system (firmware or hardware).
- A **summary** gives the most common cause among recent freezes, whether it's hardware, a driver, software or firmware, and what to do.
- **AMD fTPM.** If the TPM is built into an AMD processor, the card warns that on Ryzen it's a known cause of 1–2 second freezes with stuttering sound. AMD fixed it in BIOS firmware from 2022 onwards, but not every laptop and motherboard maker shipped the fix. The BIOS date is shown along with a safe way to test (turn fTPM off without a recovery key only if the drive isn't encrypted with BitLocker or Device Encryption).
- **Deep driver recording (WPR)**, optional: the recorder built into Windows keeps the last minute of DPCs and interrupts in memory (up to 64 MB) and saves an `.etl` file at the moment of the freeze. The WPR recording button next to a freeze shows it in its folder; open it in [Windows Performance Analyzer](https://apps.microsoft.com/detail/9n0w1b2bxgnz) → DPC/ISR to see which driver held the CPU. The last three recordings are kept.

OptimaX reports a new freeze with a home-page banner and a notification (from the tray too). The data lives in `C:\ProgramData\OptimaX\freezes` and is never sent anywhere.

What OptimaX doesn't guess: without deep recording the exact driver isn't named — only the class of cause and the evidence.

## Phone monitor

A card on the **Diagnostics** page: Turn on, and a QR code appears. Scan it with the camera of a phone on the same Wi-Fi — a page opens with CPU and GPU temperatures, load, video memory, clock and power draw (NVIDIA), memory and the FPS of the game in front (when PresentMon is downloaded). No app is needed.

- The page only shows readings — it can't control the PC.
- The address contains a secret code; New code invalidates the old link. Requests are answered only for devices on the home network.
- The Windows Firewall rule covers private networks and the local subnet only; it is removed when the monitor is turned off and when OptimaX is uninstalled. If Windows marks the network as Public, OptimaX says so — the phone won't connect then.
- Readings are collected only while someone has the page open.

## Simple view, What's new, settings transfer, error reports

- **Simple view** (Settings → View and help, or the Simple view button on the home page): the menu keeps only Home, Eco, Library, Games, Diagnostics, Backups and Settings, and the home page shows a PC score, one **Optimize** button (the recommended mode's plan in the usual change review) and problems with a Fix button. All features brings back the full view.
- **What's new** — a short window once after an update (not after the first install); open it again from Settings.
- **Settings transfer** (Save to file / Load from file): the JSON file holds only the names of the applied optimizations from the OptimaX catalogue (no registry values or system paths), game mode, memory cleaner and library settings, My games and the render modes of games on a mining card. On loading, optimizations open in the change review with a compatibility check against this hardware and Windows (you apply them), My games are added only when the exe exists on this PC, and flags that change the system go through the rollback journal.
- **One-click error reports.** If OptimaX hits an error, it keeps running and offers to send a report: a new GitHub issue page opens with the text filled in (version, Windows, CPU and GPU, the error, the last log lines). The user name, PC name, profile paths and email addresses are removed from the text, and you send it yourself after reviewing it. If OptimaX closed unexpectedly, the report is offered on the next start. Report a problem in Settings opens the same template.

## Mining graphics card (P106, P104, CMP)

Mining cards (P106-090/100, P104-100/101, P102-100, CMP 30HX–170HX) have no video outputs: the monitor is plugged into the motherboard, the integrated graphics show the picture and, unless told otherwise, render the games too. When OptimaX sees such a card, the **Games** page gets a “Games on the P106-100” section (with your card's model):

- **Find games and pick modes.** OptimaX finds installed games (Steam, Epic, GOG, Ubisoft and My games), detects each exe's graphics API (DirectX 9 / 10 / 11 / 12, OpenGL, Vulkan — from the import table of the exe and of the engine, such as UnityPlayer.dll or Source's shaderapidx9.dll), its bitness (x64 / x86) and anti-cheat in the game folder (EasyAntiCheat, BattlEye, XIGNCODE3, GameGuard, PunkBuster, Vanguard), and assigns the exe files to the mining card — the same as “High performance” in Settings → System → Display → Graphics. Your own Graphics choice is never overwritten.
- **Automatic mode picking.** From the game's files OptimaX detects the engine (Unity, Unreal, Source, Godot, CryEngine, XNA, MonoGame and others) and the real graphics API — even when the exe is only a stub: from the game's own libraries and the function names it looks up. That decides what to run it on: straight on the card, through DXVK or through Mesa; the reason is shown in the game's row. After 40 seconds of play it checks which card renders: the mining card — the mode stays; another card or a crash — OptimaX tries the next mode once you close the game. The button downloads DXVK or Mesa when needed. A mode you chose yourself is never changed; to hand a game over, use Mode → Pick automatically. Anti-cheat games and known online games get no extra libraries. The “Pick modes for games automatically” switch does the same for new games every 15 minutes. The engine is a hint, not a guarantee: OptimaX cannot see a black screen or a hang — use ⋯ → Doesn't work and it will offer the next mode.
- **A monitor on a second NVIDIA card** (for example, P106 + GT 710) doesn't work for games. The official NVIDIA driver lets a mining card render only together with Intel / AMD integrated graphics: next to another NVIDIA card it works for compute only (TCC mode, invisible to DirectX), and in WDDM mode the driver stops it with code 43. The `EnableMsHybrid` value doesn't change that (tested with driver 472.12). The Universal GPU Renderer section says so plainly in this case. What to do: connect the monitor to the motherboard and set Primary Display = iGPU in the BIOS; the second NVIDIA card can come out. Games OptimaX assigned start rendering on the mining card as soon as the monitor is on the integrated graphics.
- **Universal GPU Renderer — a mode per game** (the Mode button in the game's row):
  - **DXVK / Mesa as needed** — the best compatible way: DirectX 10–12 and Vulkan straight to the card, DirectX 9 via DXVK, OpenGL via Mesa;
  - **Native GPU** — only “High performance”, no libraries (not enough for DirectX 9 and OpenGL — Windows won't move those to a card without a monitor);
  - **DXVK** — DXVK for DirectX 10 / 11 too (when a game renders on the integrated GPU despite “High performance”, for example in exclusive fullscreen);
  - **OpenGL translation** — Mesa only for this game's OpenGL exe files; what Mesa uses is chosen for all such games: DirectX 12 (default) or Zink (OpenGL → Vulkan, experimental);
  - **Original** — OptimaX reverts everything it did for the game and leaves it alone (background assignment skips it too).
  Before applying, OptimaX shows exactly what will change and checks compatibility: the layer is downloaded and matches its checksums, there is an exe of the right bitness, the game has no anti-cheat, the card has Vulkan (for DXVK and Zink) and DirectX 12 (for Mesa d3d12). Whatever can't be done isn't done — with the reason. DirectX 9 gets only d3d9 / d3d8, DirectX 10 / 11 — dxgi / d3d11 / d3d10core. If something fails midway, the game returns to its previous mode. The mode, check results and your “works / doesn't work” marks are kept in the game's profile; profiles can be exported and imported (JSON). “Remove profile” returns the game to its original state.
- **Checking which card really renders the game.** The Graphics setting is only a request, so OptimaX checks the fact: the Check button (with the game running) watches the Windows “GPU Engine” counters for the game's process for 6 seconds, and which GPU's driver the game loaded (NVIDIA / Intel / AMD / software WARP) and what it renders through (DXVK, Mesa d3d12 / Zink, native DirectX, OpenGL, Vulkan). HD 4000 and other WDDM 1.x drivers have no counters — then the driver in the process decides. The “Check which card a running game renders on” switch does this automatically 40 seconds after a game starts and warns if the integrated GPU renders it.
- **Card analyzers.** Universal GPU Renderer shows the model by PCI ID and what the driver calls it, the driver version, whether DirectX 12 can be created on the card, the Vulkan version and the card with the monitor, plus problems: DirectX doesn't see the card (the stock driver disabled 3D), no Vulkan, integrated GPU without a driver. Measure (with a game running) — 10 seconds of NVIDIA metrics: PCIe generation and width under load against the maximum, link traffic, VRAM, temperature, clock, power. Shader cache — the size of the DirectX / NVIDIA / Intel / AMD / Mesa caches, empty (damaged) files, driver changes; clearing moves the cache into a backup (one, the latest) that can be restored.
- **DirectX 9 via DXVK.** DirectX 9 games (CS:Source, Half-Life 2, older titles) only see the card the monitor is plugged into, so Windows Graphics settings don't apply to them — without a workaround the integrated graphics render them. [DXVK](https://github.com/doitsujin/dxvk) translates DirectX 9 to Vulkan, and Vulkan sees the mining card. It is enabled by the “DXVK / Mesa as needed” or DXVK mode: libraries of the right bitness go next to the exe and are removed by rollback. DXVK is made mainly for Linux, so not every game starts with it on Windows — then just disable it.
- **OpenGL via Mesa.** Windows Graphics settings don't apply to OpenGL — such games (and the OptimaX GPU test) render on whichever card shows the picture. The workaround is [Mesa](https://mesa3d.org): it translates OpenGL to DirectX 12, which Windows can hand to the mining card. Mesa downloads in one click from the OptimaX release (checked against SHA256SUMS.txt) and is enabled per game: the libraries go into the game folder, and any file that was already there is set aside and restored by rollback. Online games with anti-cheat may refuse to start with a foreign opengl32.dll — don't enable Mesa for those. Restart the launcher (Steam etc.) after enabling it.
- **GPU test on the card.** With Mesa downloaded, the OptimaX GPU test and smart optimization render on the mining card instead of the integrated graphics. Mesa scores are compared only with other Mesa scores.
- **Revert all** removes every assignment and the DXVK and Mesa libraries; each change is also in the Backups journal and in OptimaX-Rescue.cmd.
- **“Why lag?” on such a PC** also shows which card rendered the game (and why — DirectX 9 / OpenGL without a layer, exclusive fullscreen), the PCIe link under load (generation, width, utilisation; how much of it the frame copy to the integrated GPU with the monitor takes), VRAM overflow and the game's shared memory, and driver problems — with a button that opens the mode choice for the game. Nothing changes without your confirmation.
- **Fullscreen optimizations** (the “Disable Fullscreen Optimizations” tweak) are blocked on PCs with a mining card: exclusive fullscreen only works on the card with the monitor, so the game would move to the integrated GPU. If it is already applied, the section offers to revert it.

**What OptimaX doesn't do or promise.** DirectX 12 runs natively — VKD3D-Proton is not used as a replacement for system libraries. Windows' DirectX / Vulkan / OpenGL libraries and drivers are never changed: every layer lives only in game folders. Zink is experimental on Windows, and DXVK and Mesa don't work with every game — so the result is verified with the Check button, and a failing mode is marked and reverted. Games with anti-cheat get no layers. Built-in compatibility entries are general knowledge about the game's engine and API; “verified” is only what the check showed on your PC.

## Ad blocker (like Pi-hole)

OptimaX runs its own DNS server on `127.0.0.1:53` (the “OptimaX DNS” scheduled task as SYSTEM, starting with Windows) and sets it as the DNS server of your network adapters.

- Domains from the lists get `0.0.0.0` / `::`, so ads, trackers and malicious sites don't load in any app.
- Allowed queries go to Cloudflare, Quad9, Google or AdGuard **encrypted (DNS-over-HTTPS)** and are cached. If the network blocks DoH, the filter switches to plain DNS on its own.
- Home network names (router, NAS, printer, `*.lan`, `*.home.arpa`, your company domain) and hotel captive portals go to the router's DNS.
- Firefox gets the `use-application-dns.net` canary, so it doesn't bypass the filter with its own DoH.
- **Safe for your internet:** the router's DNS is the adapter's second DNS server, so if the filter stops, Windows switches to it. Your previous DNS servers are saved and restored when you turn the filter off (and when you uninstall the program).
- **For the whole network:** the filter can answer phones, TVs and consoles (only from private addresses); the firewall rule opens only for private networks.

The panel: queries and blocked queries for 24 hours, the blocked share, response speed and cache, top blocked domains and devices, a log of the last 3000 queries with Allow / Block buttons, a pause from 5 min to 4 h, custom rules (`*.example.com`, patterns), choice of lists and weekly list updates.

| List | What it blocks | By default |
| --- | --- | --- |
| StevenBlack Unified | ads and malicious sites (the classic Pi-hole list) | yes |
| HaGeZi Multi PRO | ads, trackers, analytics, scams | yes |
| URLhaus (malware-filter) | sites that spread malware | yes |
| OISD Big, AdGuard DNS filter | additional large ad lists | no |
| HaGeZi Threat Intelligence | phishing, malware, fraud (≈600k domains) | no |
| HaGeZi Windows/Office, Smart TV, Xiaomi/Huawei/OPPO/vivo, TikTok | device telemetry | no |
| HaGeZi Gambling, Social, StevenBlack Adult | unwanted content | no |

The default set is ≈280k domains, ≈26 MB of memory, and a domain check takes a few microseconds.

**Light mode** has no background process: Windows simply gets a DNS server that blocks ads itself (AdGuard DNS, AdGuard DNS Family, Control D), with DNS-over-HTTPS if you like. One button turns it off, and your previous DNS servers come back from the change journal.

> A DNS filter doesn't remove ads on YouTube and Twitch (they come from the same servers as the video) or ads built into the page itself. For those you need the [uBlock Origin](https://ublockorigin.com/) extension.

## Result card

The **Share the result** button on the Before and after card (Dashboard) and in the Benchmarks results creates a 1200×675 image (PNG at double resolution). The main number is FPS before → after in your game, in smart optimization or in the GPU test, plus up to four tiles: Windows boot time, processes, memory, services, ping, blocked ads. The card shows only what OptimaX actually measured; the hardware line (CPU, GPU, memory) can be hidden. **Save PNG** or **Copy**, then paste it into Telegram, Discord or a forum.

## Installation

### Installer (recommended)

Run `OptimaX-Setup-<version>.exe`:

- languages: Ukrainian, English, French, Chinese, Hindi and Polish; the one you pick becomes the program's language (for Chinese and Hindi the installer itself is in English);
- the program goes to `C:\Program Files\OptimaX` and appears in the Start menu together with the “OptimaX — Emergency rollback” shortcut, and on the desktop if you want;
- the “Start OptimaX with Windows” checkbox starts it minimized to the tray without a UAC prompt;
- OptimaX appears in Settings → Apps → Installed apps with its icon, version and publisher;
- a new installer over the old one updates the program and keeps your settings, games and change journal.

**Uninstalling** works through Settings → Apps or the Control Panel. The uninstaller asks:

1. *Roll back every change OptimaX made to your original values?* Yes rolls back every optimization in the journal; No keeps them in the system.
2. *Also delete OptimaX settings and the change journal?* No by default, so everything is in place if you install it again.

Either way the scheduled tasks (autostart, trial mode, maintenance, crash watch, smart optimization) are removed, game mode is turned off and the charge limit is reset. If you keep the changes, `C:\ProgramData\OptimaX\rescue\OptimaX-Rescue.cmd` stays too, so you can roll them back without the program.

Silent install for administrators: `OptimaX-Setup-<version>.exe /VERYSILENT /SUPPRESSMSGBOXES /TASKS="desktopicon,autostart"`.

### One copy of the program

Starting OptimaX again doesn't open a second window; it shows the one already running, even if it's minimized to the tray.

### Updates

OptimaX checks GitHub for a new release at start and then at most once every 6 hours. If there is one, a “new version is available” banner appears on the Dashboard and an Update button in Settings. The program downloads the installer, installs the new version silently and starts again. You can turn the check off in Settings.

The downloaded file runs only after verification: its SHA-256 must match the GitHub checksum and the release's `SHA256SUMS.txt` (when both exist they must agree), and its digital signature must not be broken. If OptimaX itself is signed, the update must be signed by the same publisher. The file is stored in `C:\ProgramData\OptimaX\updates` (regular apps can't write there) and checked again right before launch. If it fails, it doesn't run and OptimaX offers the release page.

## Safety and rollback

- A Windows restore point before every apply.
- Every change goes to the journal `C:\ProgramData\OptimaX\state\back.json` and is restored on the Backups tab to your original value. Rollback goes strictly from newest to oldest, so even if two tweaks changed the same value, it returns to the original.
- The rollback record reaches the disk **before** the change (`back.pending.json`). If OptimaX crashes in the middle of a change, it reverts what had already changed on the next start and offers to roll back the interrupted batch. An error in the middle of an item reverts what that item had changed at once.
- The previous journal version is `back.json.bak`; a damaged journal is set aside as `back.json.corrupt-…` and restored from the copy. If the journal can't be written, OptimaX changes nothing.
- Before its first change OptimaX saves a snapshot of your original Windows settings (`baseline.json`). Backups → Original Windows settings finds OptimaX changes missing from the journal and reverts them.
- Conflicting changes are never applied together; without administrator rights, system-wide settings are skipped with an explanation.
- `C:\ProgramData\OptimaX\rescue\OptimaX-Rescue.cmd` duplicates the journal as Windows commands and rolls everything back without the program, also from Safe Mode. After changes OptimaX watches for blue screens and crash restarts for three days.
- Smart optimization removes changes after which FPS dropped, and brings back what it turned off temporarily if you stop the search.
- Trial mode rolls the changes back on its own if you don't confirm them after a restart.
- Game mode is temporary: if the program was closed by a crash, the next start restores services, the power plan and notifications.
- The only things not rolled back are one-off actions (cleanup, CHKDSK, removing old drivers) and removing built-in apps, which you can reinstall from the Microsoft Store.
- The ad blocker saves the DNS servers of every adapter before changing them and restores them when you turn it off or uninstall the program; while the filter isn't running, Windows uses the router's DNS.
- `--dry-run` shows every command without changing anything.

## System requirements

| Item | Requirement |
| --- | --- |
| OS | Windows 10 (1809+) / Windows 11, 64-bit (on Arm64 through x64 emulation in Windows 11) |
| Rights | Administrator (the program asks on its own) |
| Python | 3.10+ (only to run from source or build) |
| Optional | winget for Apps (PresentMon for FPS measurements comes with the installer) |

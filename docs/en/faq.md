# FAQ

[← Back to the main page](../../README.en.md) · [Guide](guide.md) · [All optimizations](tweaks.md) · [FAQ](faq.md) · [For developers](development.md) · [Українська](../uk/faq.md)

**Why does it need administrator rights?** Changes in HKLM, services, bcdedit, powercfg and the PresentMon counters are impossible without them.

**Do I need to restart?** Some changes work right away, some after a restart. Those are marked, and a restart button appears in the console.

**Can I undo everything?** Almost everything: a single change in Backups, trial changes with one decision after a restart, the system through a restore point. One-off actions (cleanup, disk check) and removing built-in apps, Edge included, can't be rolled back; such items are marked, and the apps can be installed again.

**Windows doesn't start after the optimization. What do I do?** Start in Safe Mode and run `C:\ProgramData\OptimaX\rescue\OptimaX-Rescue.cmd`; step by step in [Emergency rollback](guide.md#emergency-rollback). If Windows starts but crashes, OptimaX offers to roll back the latest batch of changes on its own.

**Why did smart optimization remove a tweak that “should have helped”?** Because on your PC FPS was lower with it than without it, and the difference was larger than the spread of the measurements. You can always apply it by hand in the Expert menu.

**Where does PresentMon come from?** It's an open-source Intel tool (MIT). It comes with the OptimaX installer: the build takes it from the official GameTechDev/PresentMon release and checks Intel's signature. If the file is missing, OptimaX downloads it from the same place after you confirm.

**Why isn't ping measured with ping?** Most game companies don't answer ICMP ping, so OptimaX measures the TCP connection time to the data centres where game servers run.

**Why are some items unavailable on my PC?** OptimaX turns off what doesn't fit your hardware or Windows version (for example, NVIDIA settings without an NVIDIA card, Windows 10 items on Windows 11) or what harms it (Game Bar on AMD X3D). The reason is written under the item.

**Why does SmartScreen say “Unknown publisher”?** The installer isn't signed with a code signing certificate. Click More info → Run anyway, or sign the build with your own certificate ([Code signing](development.md#code-signing)).

**Is the stress test safe?** It loads the graphics card the same way a heavy game does, and the card's own overheating protection always works. You can stop the test any time with Esc. On laptops it's better to test on the charger and on a flat surface.

**On my laptop the GPU test runs on the integrated graphics, not the RTX / Radeon. How do I switch?** The Benchmarks page shows a **Graphics card** row when there is more than one card. The default is “Auto — high performance”: the test asks for the discrete card itself (on NVIDIA Optimus through the driver, for the test process only; on AMD / Intel Arc through the Windows Graphics setting, with your consent and a rollback-journal record). After the run OptimaX checks which card actually rendered (by the OpenGL driver and the Windows “GPU Engine” counters) and shows “Ran on: … (confirmed)”. If another card rendered, the result is marked and not compared with others, and ways to try again appear under it. On battery the discrete card may be held back, so plug in the charger for a fair run.

**Why doesn't my GPU test result look like 3DMark?** It's a different scene and a different API (OpenGL). OptimaX scores are for comparing your PC before and after, not with the tables of other benchmarks.

**What happens to my internet if the ad blocker stops?** Windows switches to the router's DNS as a fallback (except in strict mode), and OptimaX restarts the filter when it starts. Turning the filter off restores your previous DNS servers.

**A site or game stopped working after turning on the ad blocker?** Open Ad blocker → Query log, find the blocked domain and click Allow, or pause the filter for 5 minutes to check.

**How do I protect my phone and TV?** Turn on “Protect the whole home network” and set this PC's IP as the DNS server in the router or in the device's Wi-Fi settings. It works while the PC is on, so set an ordinary DNS server as the router's second DNS.

**Does it work on Windows 10?** Yes, from version 1809. Windows 11-only items are skipped on Windows 10, and the other way round; settings your build doesn't have yet are hidden too. On older Windows 10 builds the installer warns that they aren't tested and lets you choose whether to install.

**My antivirus or SmartScreen complains about OptimaX. Is it a virus?** No. Antiviruses often flag programs built with PyInstaller “just in case”, and OptimaX also changes the registry and services, exactly what antiviruses watch. All the code is open in this repository, and releases are built by GitHub Actions straight from it; file checksums are in `SHA256SUMS.txt` next to the release (`Get-FileHash OptimaX-Setup-<version>.exe` in PowerShell).

**My PC suddenly restarted or showed a blue screen. How do I find out why?** Diagnostics → Why did the PC crash? → Check: OptimaX reads the Windows log and explains what happened, what is usually to blame and what to do, and names the game if one was running. If memory is the suspect, Test memory is right there.

**Once or twice a day everything hangs for a few seconds — picture, video and sound. What is it?** Diagnostics → Why does it freeze? → Catch freezes in the background, and leave it on for a day or two: OptimaX records each freeze and shows what the system was doing at that moment — a driver, the drive, the graphics card or something outside Windows. On Ryzen laptops and PCs AMD fTPM is a frequent culprit, and the card explains how to check it. To name the exact driver, turn on Deep driver recording (WPR) in the same card.

**Is the phone monitor safe?** The page only shows readings — it can't control the PC. It is reachable only from the home network and only through the link with its secret code (New code invalidates the old link), and the firewall rule applies to private networks only and is removed when the monitor is turned off. The page can't be opened over the internet.

**How much does it cost?** Nothing. OptimaX is free software under the GNU AGPL-3.0-or-later: you can use, change and share it, keeping the code open (versions up to 7.2.1 were MIT).

**Found a bug or have an idea?** Settings → Report a problem opens a GitHub issue with the version and system already filled in (no user name or personal paths), or open an [issue](https://github.com/hatogg/OptimaX-by-X44TO/issues/new/choose) yourself. Attach the forum report (Diagnostics → Report for a forum or technician) to a bug report: it has the hardware, Windows version and applied changes, with no personal data.

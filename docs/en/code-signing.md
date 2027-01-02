# Code signing and privacy

[← Back to the main page](../../README.en.md) · [Guide](guide.md) · [All optimizations](tweaks.md) · [FAQ](faq.md) · [For developers](development.md) · [Українська](../uk/code-signing.md)

## Contents

- [Code signing policy](#code-signing-policy)
- [Privacy](#privacy)
- [Antivirus false positives](#antivirus-false-positives)
- [Turning signing on (for the repository owner)](#turning-signing-on-for-the-repository-owner)

## Code signing policy

OptimaX's Windows files (the installer and `OptimaX.exe` itself) are signed with free code signing provided by [SignPath.io](https://signpath.io), certificate by [SignPath Foundation](https://signpath.org). Signed releases start with the first release after SignPath Foundation approves the application; earlier releases are unsigned and have `SHA256SUMS.txt`.

- **What gets signed.** Only files built by GitHub Actions from this repository (`.github/workflows/release.yml`): first `OptimaX.exe`, then the installer, which already contains the signed `OptimaX.exe`. Files built anywhere else are never signed.
- **Every signature is approved by hand** in SignPath, for each release separately.
- **Roles:**
  - committers (may change the code): [X44TO (@hatogg)](https://github.com/hatogg);
  - reviewers (review other people's changes before they are merged): [X44TO (@hatogg)](https://github.com/hatogg);
  - approvers (approve each signing request): [X44TO (@hatogg)](https://github.com/hatogg).
- Other people's changes reach the code only through a reviewed pull request.
- GitHub and SignPath sign-ins use two-factor authentication.

## Privacy

OptimaX collects and sends no personal data. It goes online only for its own features:

| What | Where | When |
| --- | --- | --- |
| Update check | `api.github.com` — this repository's release list | At start and at most once every 6 hours |
| Tool downloads | GitHub (Mesa and DXVK for mining cards, UnhobbleX for older PhysX games, the WinGet archive for Restore winget, PresentMon if it is missing), `download.microsoft.com` (the DirectX 9–11 package), winget, ad-blocking lists | Only when you press the button or turn the feature on |
| Network tests | DNS servers (Cloudflare, Google, Quad9, AdGuard, OpenDNS), `speed.cloudflare.com`, data-centre regions | Only when you run a test |
| Dump analysis | Microsoft symbol server `msdl.microsoft.com` | Only while analysing a dump, if Debugging Tools for Windows is installed |
| Phone monitor | A server on your home network only | Only when you turn it on |
| Anonymous test results | The author's relay (Cloudflare Worker) → the author's Telegram | Only if you agree (asked once after your first test, showing exactly what is sent; off in Settings; asked again if the data sent changes): version, Windows build, CPU/GPU models, RAM size, test type and mode, before/after and after-rollback numbers, error margin and verdict, ids of removed changes and how many were kept or rolled back, game exe, whether it is a laptop and on mains power. No name, paths, serial numbers or install ID |
| “Detected wrong?” (mouse or keyboard) | The same author's relay | Only with your own tick for that report; you see the text first: USB code (VID/PID), the name and brand you entered, how Windows sees the device, OptimaX version. No serial number; the system name of a Bluetooth device is not sent |
| Bug report | A new GitHub issue page in your browser | Only when you press Send yourself: you see the whole text, with the user name and profile paths removed |

OptimaX shows every system change before applying it, records it in a journal and can roll it back (irreversible actions such as cleanup and app removal are marked); the program can be removed from Windows' Apps & features.

## Antivirus false positives

Some machine-learning antivirus engines (for example Microsoft `Wacatac.B!ml` or Deep Instinct) sometimes flag
unsigned programs built with PyInstaller — because the file looks similar, not because of what it does. What OptimaX
does to get fewer of these, without removing any protection:

- **Its own PyInstaller bootloader.** The build compiles `runw.exe` from source instead of using the prebuilt one that
  thousands of other programs share.
- **PowerShell in plain text.** Commands run as `powershell -Command "…"` with the `RemoteSigned` policy, not encoded
  (`-EncodedCommand`) with `Bypass`: the text of every command is visible in the process list and to any antivirus.
  Only an emergency-rollback step whose value has characters `cmd.exe` would parse (quotes, line breaks, non-ASCII)
  stays encoded — that guards against command injection.
- **No code that turns protection off.** The change that disabled Microsoft Defender hasn't been offered since 6.9;
  7.8 also removes the code that applied it. Since 7.9 OptimaX doesn't change antivirus settings at all (it used to cap
  scan CPU usage). Rollback for people who applied these changes earlier stays.
- **No hidden actions:** no self-deletion, Defender exclusions, downloading and running scripts from the internet, or
  WMI subscriptions. Startup only if you turn it on (the "OptimaX" scheduled task). An update runs only after its
  SHA-256 checksum (and signature, when there is one) is verified.

If an antivirus still flags the installer from [Releases](https://github.com/hatogg/OptimaX-by-X44TO/releases), check
its checksum against `SHA256SUMS.txt` and open an [issue](https://github.com/hatogg/OptimaX-by-X44TO/issues). The
repository owner submits such files for review: to Microsoft through
[WDSI](https://www.microsoft.com/en-us/wdsi/filesubmission) as a software developer, to Deep Instinct at
`vt-fps-requests@deepinstinct.com`.

## Turning signing on (for the repository owner)

1. Turn on two-factor authentication in GitHub.
2. Apply to SignPath Foundation for free open-source code signing ([terms](https://signpath.org/terms)) and wait for approval.
3. In SignPath, create the `OptimaX` project, connect GitHub as a trusted build system and add two artifact configurations with the slugs `app` and `installer` — their contents are in [`.signpath/artifact-configurations`](../../.signpath/artifact-configurations). The signing policy is `release-signing` with manual approval.
4. In GitHub → Settings → Secrets and variables → Actions, add the variable `SIGNPATH_ORGANIZATION_ID` and the secret `SIGNPATH_API_TOKEN` (other slugs go into the `SIGNPATH_PROJECT_SLUG` and `SIGNPATH_POLICY_SLUG` variables if they differ).
5. Run a release as usual: the “Code signing (SignPath)” job sends two requests, and each must be approved in SignPath (the job waits up to 3 hours). Without the `SIGNPATH_ORGANIZATION_ID` variable the release goes out unsigned, as before.

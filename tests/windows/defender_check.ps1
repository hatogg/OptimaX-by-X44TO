# OptimaX - does Microsoft Defender block this installer? (CI, throw-away Windows runner, administrator)
# Turns real-time + behaviour + cloud protection ON, updates signatures, scans the installer, installs it,
# runs the installed program and reports every detection by name. ASCII-only (Windows PowerShell 5.1).
param([Parameter(Mandatory = $true)][string]$Setup, [string]$Out = "defender", [string]$Mode = "all")
$ErrorActionPreference = "Continue"
New-Item -ItemType Directory -Force $Out | Out-Null
$Out = (Resolve-Path $Out).Path
$Setup = (Resolve-Path $Setup).Path
$log = New-Object System.Collections.Generic.List[string]
function Say([string]$s) { $log.Add($s); Write-Host $s }

# the runner image ships with Defender switched off and whole drives excluded: undo that
foreach ($k in "HKLM:\SOFTWARE\Policies\Microsoft\Windows Defender", "HKLM:\SOFTWARE\Policies\Microsoft\Windows Defender\Real-Time Protection") {
    if (Test-Path $k) { Remove-ItemProperty $k -Name DisableAntiSpyware, DisableRealtimeMonitoring, DisableBehaviorMonitoring -ErrorAction SilentlyContinue }
}
Set-Service WinDefend -StartupType Automatic -ErrorAction SilentlyContinue
Start-Service WinDefend -ErrorAction SilentlyContinue
$p = Get-MpPreference
foreach ($x in @($p.ExclusionPath)) { if ($x) { Remove-MpPreference -ExclusionPath $x -ErrorAction SilentlyContinue } }
foreach ($x in @($p.ExclusionProcess)) { if ($x) { Remove-MpPreference -ExclusionProcess $x -ErrorAction SilentlyContinue } }
Set-MpPreference -DisableRealtimeMonitoring $false -DisableBehaviorMonitoring $false -DisableIOAVProtection $false `
    -DisableScriptScanning $false -DisableBlockAtFirstSeen $false -MAPSReporting Advanced -SubmitSamplesConsent SendSafeSamples `
    -PUAProtection Enabled
Update-MpSignature -ErrorAction SilentlyContinue
$s = $null
for ($i = 0; $i -lt 24; $i++) {
    Start-Sleep 5
    try { $s = Get-MpComputerStatus -ErrorAction Stop } catch { Start-Service WinDefend -ErrorAction SilentlyContinue; continue }
    if ($s.RealTimeProtectionEnabled -and $s.BehaviorMonitorEnabled) { break }
    try { Set-MpPreference -DisableRealtimeMonitoring $false -DisableBehaviorMonitoring $false -ErrorAction Stop } catch { }
}
Say ("defender: antivirus={0} realtime={1} behavior={2} signatures={3}" -f $s.AntivirusEnabled, $s.RealTimeProtectionEnabled, $s.BehaviorMonitorEnabled, $s.AntivirusSignatureVersion)
$active = $s.RealTimeProtectionEnabled -and $s.BehaviorMonitorEnabled

function Found([string]$step) {
    Start-Sleep 5
    $d = @(Get-MpThreatDetection -ErrorAction SilentlyContinue)
    Say "[$step] detections so far: $($d.Count)"
}
Say "file: $(Split-Path $Setup -Leaf) sha256 $((Get-FileHash $Setup).Hash.ToLower())"
Start-MpScan -ScanType CustomScan -ScanPath $Setup -ErrorAction SilentlyContinue
Found "scan installer"
$i = Start-Process $Setup -ArgumentList "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/LANG=uk" -Wait -PassThru -ErrorAction SilentlyContinue
Say "installer exit: $($i.ExitCode)"
Found "install"
$exe = Join-Path $env:ProgramFiles "OptimaX\OptimaX.exe"
Start-MpScan -ScanType CustomScan -ScanPath (Split-Path $exe) -ErrorAction SilentlyContinue
Found "scan program folder"
$t = Start-Process $exe -ArgumentList "--selftest=`"$Out\selftest.json`"", "--selftest-ui" -Wait -PassThru -ErrorAction SilentlyContinue
Say "self-test exit: $($t.ExitCode)"
Found "self-test"
foreach ($a in @()) {
    Start-Process $exe -ArgumentList $a -ErrorAction SilentlyContinue
    Start-Sleep 45
    Found "run $a"
}
Get-Process OptimaX -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Process $exe -ArgumentList "--ci-apply=`"$Out\apply.txt`"", "--ci-mode=$Mode" -ErrorAction SilentlyContinue
for ($i = 0; $i -lt 80; $i++) {
    Start-Sleep 15
    if (-not (Get-Process OptimaX -ErrorAction SilentlyContinue)) { break }
}
Found "apply plan with the real exe"
Get-Content "$Out\apply.txt" -ErrorAction SilentlyContinue | ForEach-Object { Say "  $_" }
Say "running: $(@(Get-Process OptimaX -ErrorAction SilentlyContinue).Count), exe present: $(Test-Path $exe)"
Get-Process OptimaX -ErrorAction SilentlyContinue | Stop-Process -Force

$names = @{}
Get-MpThreat -ErrorAction SilentlyContinue | ForEach-Object { $names["$($_.ThreatID)"] = $_.ThreatName }
$det = @(Get-MpThreatDetection -ErrorAction SilentlyContinue)
foreach ($x in $det) { Say ("THREAT {3:HH:mm:ss} {0} process={1} resources={2}" -f $names["$($x.ThreatID)"], $x.ProcessName, ($x.Resources -join "; "), $x.InitialDetectionTime) }
Get-WinEvent -FilterHashtable @{ LogName = "Microsoft-Windows-Windows Defender/Operational"; Id = 1006, 1015, 1116, 1117, 1121 } -ErrorAction SilentlyContinue |
    Format-List TimeCreated, Id, Message | Out-File "$Out\events.txt" -Encoding utf8
$log | Set-Content "$Out\defender.md" -Encoding utf8
if (-not $active) { Write-Host "::warning::Defender is not active on this runner - the result proves nothing"; exit 3 }
if ($det.Count) { Write-Host "::error::Microsoft Defender flagged this build"; exit 1 }
exit 0

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$WarningPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$checks = New-Object System.Collections.ArrayList
function Record-Check($name,$state,$detail,$action) {
    [void]$checks.Add([pscustomobject]@{name=$name;state=$state;detail=[string]$detail;action=$action})
}
function Read-Check($name,$action,[scriptblock]$read) {
    try {
        $result = & $read
        if ($null -eq $result -or $null -eq $result.state) { throw 'Missing result' }
        Record-Check $name $result.state $result.detail $action
    } catch {
        $reason = $_.Exception.GetType().Name
        Record-Check $name 'Unknown' "Unavailable ($reason)" $action
    }
}
function Finding($state,$detail) { [pscustomobject]@{state=$state;detail=$detail} }
function Flag($value) {
    if ($null -eq $value) { throw 'Unavailable' }
    if ($value) { Finding 'OK' 'Enabled' } else { Finding 'Review' 'Disabled' }
}
function Read-Recent($log,$ids) {
    try {
        Get-WinEvent -FilterHashtable @{LogName=$log;Id=$ids;StartTime=(Get-Date).AddHours(-24)} -MaxEvents 1001
    } catch {
        if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { throw }
    }
}
$mp = $null
try { $mp = Get-MpComputerStatus } catch {}
Read-Check 'Windows build' 'Check Windows Update and verify that this edition still receives security fixes.' {
    $os = Get-CimInstance Win32_OperatingSystem
    Finding 'Info' "$($os.Caption) / $($os.Version) / build $($os.BuildNumber)"
}
Read-Check 'Antivirus providers' 'Confirm the active provider in Windows Security. A registered provider may be inactive.' {
    $providers = @(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntivirusProduct)
    if ($providers.Count) { Finding 'Info' ($providers.displayName -join ', ') } else { Finding 'Review' 'No provider registered' }
}
Read-Check 'Defender antivirus' 'Check Virus and threat protection. Defender can be passive when another antivirus is installed.' { Flag $mp.AntivirusEnabled }
Read-Check 'Real-time protection' 'Verify real-time protection with your active antivirus provider.' { Flag $mp.RealTimeProtectionEnabled }
Read-Check 'Tamper protection' 'Check Manage settings in Windows Security or ask your IT administrator.' { Flag $mp.IsTamperProtected }
Read-Check 'Defender signatures' 'Update protection definitions and verify the update succeeded.' {
    if ($null -eq $mp.AntivirusSignatureAge) { throw 'Unknown age' }
    $age = $mp.AntivirusSignatureAge
    $state = if ($age -gt 2) {'Review'} else {'OK'}
    Finding $state "$age days old"
}
Read-Check 'Defender scan history' 'Check the last completed scan in Windows Security. Run a quick or full scan if needed.' {
    if (!$mp) { throw 'No Defender' }
    Finding 'Info' ("Quick end: {0} | Full end: {1} | Blank means unavailable" -f $mp.QuickScanEndTime,$mp.FullScanEndTime)
}
Read-Check 'Active Defender threats' 'Open Protection history immediately. Follow the antivirus guidance and contact IT for active threats.' {
    if (!$mp.AntivirusEnabled) { throw 'Inactive' }
    $active = @(Get-MpThreat | Where-Object { $_.IsActive })
    if ($active.Count) { Finding 'Urgent' ("$($active.Count) active: " + ($active.ThreatName -join ', ')) }
    else { Finding 'OK' 'No active threats reported by Defender' }
}
Read-Check 'Defender events, last 24 hours' 'Review Protection history for detection and remediation status. Historical detections may already be resolved.' {
    $events = @(Read-Recent 'Microsoft-Windows-Windows Defender/Operational' @(1116,1117,1118,1119))
    $detect = @($events | Where-Object { $_.Id -eq 1116 }).Count
    $errors = @($events | Where-Object { $_.Id -in 1118,1119 }).Count
    $state = if ($errors) {'Urgent'} elseif ($detect) {'Review'} else {'Info'}
    Finding $state "Detections: $detect | Action errors: $errors | Newest 1,001 events maximum"
}
Read-Check 'Firewall profiles' 'Check Domain, Private and Public profiles in Firewall and network protection. Confirm any managed exceptions with IT.' {
    $profiles = @(Get-NetFirewallProfile -PolicyStore ActiveStore)
    if ($profiles.Count -lt 3) { throw 'Incomplete profiles' }
    $state = if (@($profiles | Where-Object { [string]$_.Enabled -ne 'True' }).Count) {'Review'} else {'OK'}
    Finding $state (($profiles | ForEach-Object { "$($_.Name)=$($_.Enabled)" }) -join ', ')
}
Read-Check 'System disk encryption' 'Check Device encryption or BitLocker. Confirm recovery key backup before changing encryption.' {
    $disk = Get-BitLockerVolume -MountPoint $env:SystemDrive
    if ($null -eq $disk.ProtectionStatus) { throw 'No disk' }
    $state = if ([string]$disk.ProtectionStatus -eq 'On' -and $disk.EncryptionPercentage -eq 100) {'OK'} else {'Review'}
    Finding $state "$($disk.ProtectionStatus), $($disk.EncryptionPercentage)% encrypted"
}
Read-Check 'Secure Boot' 'Verify UEFI support and recovery options with IT before firmware changes.' { Flag (Confirm-SecureBootUEFI) }
Read-Check 'Remote Desktop' 'Disable Remote Desktop if unnecessary. For required access, review allowed accounts and network restrictions.' {
    $deny = Get-ItemPropertyValue 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections
    if ($deny -eq 0) { Finding 'Review' 'Allowed by local setting' } else { Finding 'OK' 'Denied by local setting' }
}
Read-Check 'Update history' 'Check Windows Update for pending security fixes. Installed hotfix dates are only a partial signal.' {
    $last = Get-HotFix | Where-Object { $_.InstalledOn } | Sort-Object InstalledOn -Descending | Select-Object -First 1
    if (!$last) { throw 'Missing history' }
    $age = ((Get-Date) - $last.InstalledOn).Days
    $state = if ($age -gt 45) {'Review'} else {'Info'}
    Finding $state "Latest recorded hotfix $($last.HotFixID), $age days ago"
}
Read-Check 'Sign-in failures, last 24 hours' 'Review Security event 4625 in Event Viewer and compare with expected account activity.' {
    $count = @(Read-Recent 'Security' @(4625)).Count
    $state = if ($count -ge 20) {'Review'} else {'Info'}
    Finding $state "$count recorded failures (capped at 1,001). Audit coverage may vary."
}
Read-Check 'Security log cleared, last 24 hours' 'Confirm any log clearing with the administrator and preserve available evidence.' {
    $count = @(Read-Recent 'Security' @(1102)).Count
    $state = if ($count) {'Review'} else {'Info'}
    Finding $state "$count recorded clear events"
}
Read-Check 'TCP connection snapshot' 'Use Resource Monitor to verify unfamiliar programs. A connection or listening socket alone does not establish malicious activity.' {
    $tcp = @(Get-NetTCPConnection)
    $out = @($tcp | Where-Object { $_.State -eq 'Established' })
    $listen = @($tcp | Where-Object { $_.State -eq 'Listen' })
    $names = @($out | Group-Object OwningProcess | Sort-Object Count -Descending | Select-Object -First 12 | ForEach-Object {
        $proc = Get-Process -Id ([int]$_.Name) -ErrorAction SilentlyContinue
        if ($proc) { "$($proc.ProcessName) ($($_.Count))" }
    })
    Finding 'Info' "Established: $($out.Count) | Listening: $($listen.Count) | Top processes: $($names -join ', ')"
}
Read-Check 'Startup inventory' 'Compare names with approved software in Task Manager. Verify publishers before disabling anything.' {
    $items = @(Get-CimInstance Win32_StartupCommand)
    Finding 'Info' "$($items.Count) entries | $(($items | Select-Object -First 30 -ExpandProperty Name) -join ', ')"
}
ConvertTo-Json -InputObject ($checks.ToArray()) -Compress -Depth 4

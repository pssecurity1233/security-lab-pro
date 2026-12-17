$ErrorActionPreference = 'Stop'
$end = Get-Date
$start = $end.AddHours(-6)
try {
    $log = Get-WinEvent -ListLog Security -ErrorAction Stop
    if (-not $log.IsEnabled) { exit 13 }
    $filter = @{LogName='Security'; Id=4624,4625; StartTime=$start; EndTime=$end}
    $events = @(Get-WinEvent -FilterHashtable $filter -MaxEvents 50001 -ErrorAction Stop)
    if ($events.Count -gt 50000) { exit 2 }
    $result = @(foreach ($event in $events) {
        $slot = [int][Math]::Floor(($event.TimeCreated.ToUniversalTime() - $start.ToUniversalTime()).TotalMinutes / 5)
        $xml = [xml]$event.ToXml()
        $node = $xml.SelectSingleNode("//*[local-name()='Data' and @Name='IpAddress']")
        $ip = if ($null -eq $node) { '' } else { $node.InnerText }
        [PSCustomObject]@{slot=$slot; id=$event.Id; ip=$ip}
    })
    [Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
    ConvertTo-Json -InputObject $result -Compress -Depth 4
} catch {
    if ($_.FullyQualifiedErrorId -like 'NoMatchingEventsFound*') { exit 11 }
    if ($_.Exception -is [UnauthorizedAccessException] -or
        $_.Exception -is [System.Security.SecurityException] -or
        $_.Exception.HResult -eq -2147024891 -or
        $_.CategoryInfo.Category -eq 'PermissionDenied') { exit 10 }
    if ($_.FullyQualifiedErrorId -like 'NoMatchingLogsFound*') { exit 12 }
    exit 14
}

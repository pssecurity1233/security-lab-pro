$ErrorActionPreference = 'Stop'
$end = [DateTime]::UtcNow
$start = $end.AddHours(-6)
$events = @(Get-WinEvent -FilterHashtable @{LogName='Security';Id=4624,4625;StartTime=$start;EndTime=$end} -MaxEvents 50001)
if ($events.Count -gt 50000) { exit 2 }
$result = @(foreach ($event in $events) {
    $slot = [int][Math]::Floor(($event.TimeCreated.ToUniversalTime() - $start).TotalMinutes / 5)
    $xml = [xml]$event.ToXml()
    $ip = $xml.Event.EventData.Data | Where-Object { $_.Name -eq 'IpAddress' } | Select-Object -First 1
    ,@($slot, $event.Id, [string]$ip.'#text')
})
ConvertTo-Json -InputObject @($result) -Compress -Depth 4

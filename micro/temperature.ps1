$ErrorActionPreference = 'Stop'
$state = Join-Path $PSScriptRoot 'state'
$output = Join-Path $state 'cpu.json'
Add-Type -Path (Join-Path $state 'lhm\LibreHardwareMonitorLib.dll')
$computer = New-Object LibreHardwareMonitor.Hardware.Computer
$computer.IsCpuEnabled = $true
try {
    $computer.Open()
    $cpu = @($computer.Hardware | Where-Object HardwareType -eq 'Cpu')
    if ($cpu.Count -ne 1) { throw 'Expected one CPU package' }
    while (!(Test-Path (Join-Path $state 'sensor.stop'))) {
        $cpu[0].Update()
        $sensors = $cpu[0].Sensors | Where-Object SensorType -eq Temperature
        $cores = @($sensors | Where-Object { $_.Name -match '^CPU Core #\d+$' -and $null -ne $_.Value })
        $package = $sensors | Where-Object Name -eq 'CPU Package'
        $margin = @($sensors | Where-Object { $_.Name -like '*Distance to TjMax' -and $null -ne $_.Value })
        if ($cores.Count -ne 12 -or $null -eq $package.Value -or $margin.Count -ne 12) { throw 'CPU telemetry unavailable' }
        $sample = @{
            timestamp = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
            hottest = ($cores | Measure-Object Value -Maximum).Maximum
            package = $package.Value
            margin = ($margin | Measure-Object Value -Minimum).Minimum
        }
        [IO.File]::WriteAllText("$output.new", ($sample | ConvertTo-Json -Compress))
        # A reader can briefly hold the file open without delete sharing.
        # Preserve the sample timestamp and let the guard reject stale readings.
        for ($attempt = 0; $attempt -lt 10; $attempt++) {
            try {
                if ([IO.File]::Exists($output)) { [IO.File]::Replace("$output.new",$output,"$output.bak") }
                else { [IO.File]::Move("$output.new",$output) }
                break
            } catch [IO.IOException] {
                if (($_.Exception.HResult -band 65535) -notin 32,33) { throw }
                Start-Sleep -Milliseconds 80
            }
        }
        Start-Sleep -Seconds 2
    }
} catch {
    [IO.File]::WriteAllText((Join-Path $state 'sensor-error.txt'),$_.Exception.Message)
    exit 1
} finally {
    $computer.Close()
}

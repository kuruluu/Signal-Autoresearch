param([ValidateSet('init','test','start','pause','resume','status','stop','search','sensor','audit')][string]$Action='status',[string]$Query)
$ErrorActionPreference='Stop'
if ($Action -eq 'sensor') {
    $sensorPath = Join-Path $PSScriptRoot 'temperature.ps1'
    Start-Process -FilePath "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe" -WindowStyle Hidden -Verb RunAs -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + $sensorPath + '"'))
    return
}
$runtime = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$scriptPath = Join-Path $PSScriptRoot 'lab.py'
& $runtime $scriptPath $Action $Query
if ($LASTEXITCODE -ne 0) {exit $LASTEXITCODE}
if ($Action -in 'start','resume') {
    $running = Get-CimInstance Win32_Process -Filter "Name='python.exe' OR Name='pythonw.exe'" | Where-Object { $_.CommandLine -like "*$scriptPath*worker*" }
    if (!$running) {
        Start-Process -WindowStyle Hidden -FilePath $runtime -ArgumentList @('-u',('"' + $scriptPath + '"'),'worker') -RedirectStandardOutput "$PSScriptRoot\state\worker.log" -RedirectStandardError "$PSScriptRoot\state\worker.err"
    }
}

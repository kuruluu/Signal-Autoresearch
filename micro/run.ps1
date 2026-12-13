param([ValidateSet('init','test','start','pause','resume','status','stop','search')][string]$Action='status',[string]$Query)
$ErrorActionPreference='Stop'
$runtime = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$scriptPath = Join-Path $PSScriptRoot 'lab.py'
& $runtime $scriptPath $Action $Query
if ($LASTEXITCODE -ne 0) {exit $LASTEXITCODE}
if ($Action -in 'start','resume') {
    $running = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -like "*$scriptPath*worker*" }
    if (!$running) {
        Start-Process -WindowStyle Hidden -FilePath $runtime -ArgumentList @('-u',('"' + $scriptPath + '"'),'worker') -RedirectStandardOutput "$PSScriptRoot\state\worker.log" -RedirectStandardError "$PSScriptRoot\state\worker.err"
    }
}

$ErrorActionPreference='Stop'
$app=Join-Path $env:LOCALAPPDATA 'FischAI\App\FischAI.exe'
if(-not (Test-Path -LiteralPath $app -PathType Leaf)){throw 'Az alkalmazás hiányzik.'}
$shell=New-Object -ComObject WScript.Shell
$link=$shell.CreateShortcut((Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Fisch AI Start.lnk'))
$link.TargetPath=$app
$link.WorkingDirectory=Split-Path $app
$link.IconLocation="$app,0"
$link.Save()

param([string]$PythonExe='')
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$env:PYTHONUTF8='1'
$env:PYTHONIOENCODING='utf-8'
function Invoke-FischBuild([string]$Program,[string[]]$Params) {
    & $Program @Params
    if ($LASTEXITCODE -ne 0) { throw "Sikertelen lépés – $Program" }
}
if ($PythonExe) { Invoke-FischBuild $PythonExe @('-m','venv','.cpu') } else { Invoke-FischBuild py.exe @('-3.12-64','-m','venv','.cpu') }
$py=Join-Path $PWD '.cpu\Scripts\python.exe'
Invoke-FischBuild $py @('-m','pip','install','-r','build-lock.txt')
$env:PYTHONPATH=Join-Path $PWD 'app'
$env:OPENBLAS_NUM_THREADS='1'
Invoke-FischBuild $py @('-m','unittest','discover','-s','app')
Invoke-FischBuild $py @('-m','unittest','discover','-s','tests')
$ver=& $py -c 'from version import VERSION;print(VERSION)'
$opts=@('-m','PyInstaller','--clean','--noconfirm','--onefile','--windowed','--icon','app/icon.ico','--name','FischAI','--collect-all','mss','--hidden-import','pystray._win32','--exclude-module','torch','--exclude-module','ultralytics')
foreach($file in @('models.json','rod_catalog.json','shake_model.npz','shake_prototypes.npz','result_model.npz','reel_hint_model.npz','icon.ico','neural.py','storage.py','torch_worker.py')){$opts+=@('--add-data',"app/$file;.")}
Invoke-FischBuild $py ($opts+@('app/main.py'))
$check=Start-Process -FilePath "$PWD\dist\FischAI.exe" -ArgumentList @('--verify-version',$ver) -PassThru
if (-not $check.WaitForExit(60000)) {$check.Kill();throw 'Az indítási próba lejárt.'}
if ($check.ExitCode -ne 0) {throw 'Hibás CPU-csomag.'}
$ui=Start-Process -FilePath "$PWD\dist\FischAI.exe" -ArgumentList '--ui-test' -PassThru
if (-not $ui.WaitForExit(60000)) {$ui.Kill();throw 'A kezelőfelület-próba lejárt.'}
if ($ui.ExitCode -ne 0) {throw 'Kezelőfelület-próba sikertelen.'}
Invoke-FischBuild $py @('-m','PyInstaller','--noconfirm','--onefile','--console','--name','FischCommunity','--paths','app','--add-data','app/rod_catalog.json;.','--exclude-module','neural','--exclude-module','numpy','community_server.py')
Invoke-FischBuild ISCC.exe @("/DAppVersion=$ver",'offline.iss')

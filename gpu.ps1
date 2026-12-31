$ErrorActionPreference='Stop'
$root=Join-Path $env:LOCALAPPDATA 'FischAI\AITrainer'
$marker=Join-Path $root 'cuda-ready.txt'
Remove-Item -LiteralPath $marker -ErrorAction SilentlyContinue
& py.exe -3.12-64 -m venv $root
if($LASTEXITCODE){throw 'Python 3.12 x64 szükséges a választható GPU-bővítményhez.'}
$py=Join-Path $root 'Scripts\python.exe'
& $py -m pip install numpy==2.2.6
if($LASTEXITCODE){throw 'A NumPy telepítése sikertelen.'}
& $py -m pip install torch==2.9.0 --index-url https://download.pytorch.org/whl/cu128
if($LASTEXITCODE){throw 'A PyTorch telepítése sikertelen.'}
& $py "$PSScriptRoot\gpu-probe.py"
if($LASTEXITCODE){throw 'A GPU nem működik. A CPU marad aktív.'}
Set-Content -LiteralPath $marker -Value 'CUDA próba OK'

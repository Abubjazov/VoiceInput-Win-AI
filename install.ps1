# 1. Install Python requirements
Write-Host "`nStep 1. Attempting to install Python requirements" -ForegroundColor Blue

$apps = Get-Content -Path "$PSScriptRoot\requirements.txt"
$i = 0

foreach ($app in $apps) {
    $percent = ($i / $apps.Count) * 100
    Write-Progress -Activity "Installing dependencies" -Status "Processing $app" -PercentComplete $percent
    
    pip install $app -qq
    $i++
}

Write-Progress -Activity "Installing" -Status "Done!" -Completed

Start-Sleep -Seconds 3

Write-Host "`nStep 2. Attempting to install PyTorch" -ForegroundColor Blue
# 2. Get CUDA version via nvidia-smi and install
$smi = nvidia-smi | Select-String "CUDA Version: (\d+)\.(\d+)"
if (-not $smi) {
    Write-Host "`nNVIDIA-SMI not found. Make sure the drivers are installed and that your GPU supports CUDA" -ForegroundColor Red
    exit
}

$major = [int]$smi.Matches.Groups[1].Value
$minor = [int]$smi.Matches.Groups[2].Value
Write-Host "`nCUDA support detected: $major.$minor" -ForegroundColor Cyan

# Remove dot and get number (e.g., 12.1 -> 121)
$baseVersion = [int]("$major$minor")

for ($verNum = $baseVersion; $verNum -ge 117; $verNum--) {
    $currentStep++
    $ver = "cu$verNum"

    Write-Host "`nTrying version $ver!" -ForegroundColor Green
    pip install torch torchvision torchaudio --index-url "https://download.pytorch.org/whl/$ver" --force-reinstall

    if ($LASTEXITCODE -eq 0) {
        Write-Host "`nSuccessfully installed with version $ver!" -ForegroundColor Green
        break
    } else {
        # Этот текст останется, а сообщения от pip "ERROR: Could not find..." исчезнут
        Write-Host "`nVersion $ver not detected. Trying next version..." -ForegroundColor Yellow
    }
}

# 3. Create desktop shortcut
Write-Host "`nStep 3. Creating desktop shortcut" -ForegroundColor Blue
Start-Sleep -Seconds 3

try {
    & "$PSScriptRoot\mkshortcut.ps1"
    Write-Host "`nDesktop shortcut created successfully!" -ForegroundColor Green
} catch {
    Write-Host "`nFailed to create desktop shortcut: $_" -ForegroundColor Yellow
}

Write-Host "`nInstallation complete!" -ForegroundColor Green

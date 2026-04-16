# Create desktop shortcut for VoiceInput
# PowerShell version of mkshortcut.vbs

# Get script directory
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

# Get desktop path
$desktopPath = [Environment]::GetFolderPath("Desktop")

# Create shortcut
$WshShell = New-Object -ComObject WScript.Shell
$shortcut = $WshShell.CreateShortcut("$desktopPath\VoiceInput.lnk")

$shortcut.TargetPath = "$scriptDir\START.bat"
$shortcut.Arguments = ""
$shortcut.WorkingDirectory = $scriptDir
$shortcut.Description = "VoiceInput - Voice Input Application"
$shortcut.IconLocation = "$scriptDir\voiceicon.ico"
$shortcut.WindowStyle = 7  # Minimized

$shortcut.Save()

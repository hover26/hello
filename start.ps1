# 🍅 番茄钟启动脚本 (PowerShell)
Start-Process -WindowStyle Hidden -FilePath "pythonw" -ArgumentList "$PSScriptRoot\pomodoro.py"
Write-Host "🍅 番茄钟已启动！" -ForegroundColor Green
Start-Sleep 1

' 🍅 番茄钟 - VBS 启动脚本
' 这种方式最可靠，不会出现中文路径或编码问题

Dim shell, scriptPath
Set shell = CreateObject("WScript.Shell")

' 获取当前脚本所在目录
scriptPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
scriptPath = scriptPath & "\pomodoro.py"

' 用 pythonw 后台启动（无控制台窗口）
shell.Run "pythonw """ & scriptPath & """", 0, False

' 如果 pythonw 不可用，尝试 python
' shell.Run "python """ & scriptPath & """", 1, False

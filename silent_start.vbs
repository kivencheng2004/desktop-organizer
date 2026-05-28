Set WshShell = CreateObject("WScript.Shell")
WshShell.Run """" & Replace(WScript.ScriptFullName, WScript.ScriptName, "") & "dist\DeskCleanup.exe""", 0, False
Set WshShell = Nothing

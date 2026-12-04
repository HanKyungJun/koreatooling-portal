Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
sh.CurrentDirectory = base
rc = sh.Run("""powershell.exe"" -NoProfile -NonInteractive -ExecutionPolicy Bypass -Command ""$d = Get-Date -Format 'yyyy-MM-dd'; $hit = Get-ChildItem -LiteralPath '" & base & "\wiki\reports\daily' -Filter ($d + '*.xlsx') -ErrorAction SilentlyContinue; if (-not $hit) { cmd.exe /c '" & base & "\scripts\daily_and_upload.bat' }""", 0, True)
WScript.Quit rc

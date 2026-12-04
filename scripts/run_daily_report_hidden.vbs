Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
sh.CurrentDirectory = base
rc = sh.Run("""cmd.exe"" /c """ & base & "\scripts\daily_and_upload.bat""", 0, True)
WScript.Quit rc

Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

root = fso.GetParentFolderName(WScript.ScriptFullName)
pythonExe = "python"

If fso.FileExists(root & "\.venv\Scripts\python.exe") Then
  pythonExe = """" & root & "\.venv\Scripts\python.exe" & """"
ElseIf fso.FileExists(root & "\..\venv\Scripts\python.exe") Then
  pythonExe = """" & root & "\..\venv\Scripts\python.exe" & """"
End If

If Not fso.FolderExists(root & "\data") Then
  fso.CreateFolder(root & "\data")
End If

command = "cmd /c cd /d """ & root & """ && " & pythonExe & " -m uvicorn app.main:app --host 127.0.0.1 --port 8765 > data\frontend.log 2>&1"
shell.Run command, 0, False
WScript.Sleep 1500
shell.Run "http://127.0.0.1:8765", 1, False

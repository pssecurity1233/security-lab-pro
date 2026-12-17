[Setup]
AppName=Security Lab Pro
AppVersion=4.0.0-rc1
DefaultDirName={localappdata}\Programs\SecurityLabPro
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=SecurityLabPro-4-Setup
Compression=lzma2
[Files]
Source: "dist\SecurityLabPro\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{userprograms}\Security Lab Pro"; Filename: "{app}\SecurityLabPro.exe"; Parameters: "--desktop"

#define MyAppName "Bharat Atelier"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Bharat Atelier"
[Setup]
AppId={{D8DCCF20-5E18-4C49-A83C-BA0F4D01A100}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\Bharat Atelier
DefaultGroupName=Bharat Atelier
OutputDir=dist
OutputBaseFilename=BharatAtelier-Setup-{#MyAppVersion}
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\BharatAtelier.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
[Files]
Source: "dist\BharatAtelier.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "config.example.json"; DestDir: "{app}"; DestName: "config.example.json"; Flags: ignoreversion
[Dirs]
Name: "{app}\invoices"
Name: "{app}\output"
[Icons]
Name: "{group}\Bharat Atelier"; Filename: "{app}\BharatAtelier.exe"
Name: "{autodesktop}\Bharat Atelier"; Filename: "{app}\BharatAtelier.exe"; Tasks: desktopicon
[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"
[Run]
Filename: "{app}\BharatAtelier.exe"; Description: "Launch Bharat Atelier"; Flags: postinstall nowait skipifsilent

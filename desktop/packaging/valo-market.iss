#ifndef MyAppVersion
  #define MyAppVersion "1.1.3"
#endif

[Setup]
AppId={{8E9D57C4-7D1F-49F2-9D6E-4A3F5B9E1023}
AppName=Valo-Market
AppVersion={#MyAppVersion}
AppPublisher=Muhammed Said Çekiç
AppPublisherURL=https://github.com/Said5841/Valo-Market
AppSupportURL=https://github.com/Said5841/Valo-Market/issues
AppUpdatesURL=https://github.com/Said5841/Valo-Market/releases
DefaultDirName={localappdata}\Programs\Valo-Market
DefaultGroupName=Valo-Market
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\dist
OutputBaseFilename=Valo-Market-Setup-Windows-x64
SetupIconFile=..\..\desktop\ui\icon.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=yes
UninstallDisplayIcon={app}\Valo-Market.exe

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\..\dist\Valo-Market-Windows-x64.exe"; DestDir: "{app}"; DestName: "Valo-Market.exe"; Flags: ignoreversion

[Icons]
Name: "{group}\Valo-Market"; Filename: "{app}\Valo-Market.exe"
Name: "{autodesktop}\Valo-Market"; Filename: "{app}\Valo-Market.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Valo-Market.exe"; Description: "{cm:LaunchProgram,Valo-Market}"; Flags: nowait postinstall skipifsilent

[Setup]
AppId=BeyondEditorStudio
AppName=BeyondEditor Studio
AppComments=An open-source workspace for scientific writing, critical review, and manuscript preparation.
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\BeyondEditor Studio
DisableDirPage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\..\LICENSE
OutputDir=..\..\dist
OutputBaseFilename=BeyondEditor-Studio-{#Version}-Windows-x64-Setup
UninstallDisplayIcon={app}\BeyondEditor.exe
Compression=lzma2
SolidCompression=yes

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\..\dist\BeyondEditor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\BeyondEditor Studio"; Filename: "{app}\BeyondEditor.exe"
Name: "{userdesktop}\BeyondEditor Studio"; Filename: "{app}\BeyondEditor.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\BeyondEditor.exe"; Description: "Launch BeyondEditor Studio"; Flags: nowait postinstall skipifsilent

[Code]
function HasRuntime(Root: Integer): Boolean;
var
  V: String;
begin
  Result := RegQueryStringValue(Root, 'Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}', 'pv', V)
            and (V <> '') and (V <> '0.0.0.0');
end;

function InitializeSetup(): Boolean;
var
  Code: Integer;
begin
  Result := HasRuntime(HKLM32) or HasRuntime(HKCU32);
  if not Result then
    if MsgBox('Microsoft Edge WebView2 is required. Open Microsoft’s download page, install the Evergreen Runtime, then restart setup?', mbConfirmation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://developer.microsoft.com/microsoft-edge/webview2/', '', '', SW_SHOW, ewNoWait, Code);
end;

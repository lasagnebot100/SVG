; Installer der Windows-App (Inno Setup 6), aufgerufen von desktop/build.py.
; Installiert nur für den angemeldeten Benutzer, deshalb fragt Windows nicht nach Administratorrechten.
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6B0E6B0C-3C0B-4C86-9B5C-0D5B0C1E7A51}
AppName=plotart
AppVersion={#Version}
AppVerName=plotart {#Version}
AppPublisher=plotart
AppPublisherURL=https://github.com/lasagnebot100/SVG
VersionInfoVersion={#Version}
DefaultDirName={autopf}\plotart
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
DisableDirPage=auto
DisableWelcomePage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=build
OutputBaseFilename=plotart-setup
SetupIconFile=plotart.ico
UninstallDisplayIcon={app}\plotart.exe
UninstallDisplayName=plotart
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4
ChangesAssociations=yes
CloseApplications=force
RestartApplications=no

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"

[Messages]
de.FinishedLabel=[name] ist installiert und bringt alles zum Zeichnen, Animieren und Exportieren mit.%n%nEinzelne Zusätze brauchen eigene Programme, etwa Java für Kotlin oder R für ggplot2. plotart prüft beim ersten Start, was schon da ist, und hilft beim Rest. Später findest du das unter „Einrichtung“.

[Tasks]
Name: "desktopicon"; Description: "Symbol auf dem Desktop anlegen"

[InstallDelete]
; Reste der vorigen Version: gelöschte Module dürfen nicht liegen bleiben
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "build\app\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "LIZENZEN.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "build\webview2.exe"; DestDir: "{tmp}"; Flags: deleteafterinstall; Check: NeedsWebView

[Icons]
Name: "{autoprograms}\plotart"; Filename: "{app}\plotart.exe"; AppUserModelID: "plotart.Studio"
Name: "{autodesktop}\plotart"; Filename: "{app}\plotart.exe"; AppUserModelID: "plotart.Studio"; Tasks: desktopicon

[Registry]
; Projektdateien (.plotart) per Doppelklick öffnen
Root: HKA; Subkey: "Software\Classes\.plotart"; ValueType: string; ValueData: "plotart.Projekt"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\plotart.Projekt"; ValueType: string; ValueData: "plotart-Projekt"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\plotart.Projekt\DefaultIcon"; ValueType: string; ValueData: "{app}\plotart.exe,0"
Root: HKA; Subkey: "Software\Classes\plotart.Projekt\shell\open\command"; ValueType: string; ValueData: """{app}\plotart.exe"" ""%1"""

[Run]
Filename: "{tmp}\webview2.exe"; Parameters: "/silent /install"; StatusMsg: "Microsoft Edge WebView2 wird installiert …"; Check: NeedsWebView
Filename: "{app}\plotart.exe"; Description: "plotart starten"; Flags: nowait postinstall skipifsilent
Filename: "{app}\plotart.exe"; Flags: nowait; Check: IsUpdate

[UninstallDelete]
; nur Dateien des Programms; Skizzen und Exporte unter Dokumente\plotart bleiben immer
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{localappdata}\plotart\webview"
Type: filesandordirs; Name: "{localappdata}\plotart\update"
Type: filesandordirs; Name: "{localappdata}\plotart\pakete"
Type: files; Name: "{localappdata}\plotart\plotart*.log"
Type: files; Name: "{localappdata}\plotart\fenster.txt"

[Code]
const
  WebViewKey = 'Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}';

function NeedsWebView: Boolean;
var
  V: String;
begin
  Result := not ((RegQueryStringValue(HKLM, 'SOFTWARE\WOW6432Node\' + WebViewKey, 'pv', V) and (V <> '') and (V <> '0.0.0.0')) or
                 (RegQueryStringValue(HKCU, 'Software\' + WebViewKey, 'pv', V) and (V <> '') and (V <> '0.0.0.0')));
end;

function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:update|0}') = '1';
end;

{ plotart beendet sich selbst, bevor es ein Update startet; hier nur kurz warten, bis es wirklich weg ist }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  I: Integer;
begin
  I := 0;
  while CheckForMutexes('plotart-app') and (I < 100) do
  begin
    if (I = 0) and not WizardSilent then
      MsgBox('plotart ist noch offen. Bitte schließe das Fenster und klicke dann auf OK.', mbInformation, MB_OK);
    Sleep(200);
    I := I + 1;
  end;
  if CheckForMutexes('plotart-app') then
    Result := 'plotart läuft noch. Bitte schließe es und starte die Installation nochmals.'
  else
    Result := '';
end;

function InitializeUninstall: Boolean;
begin
  Result := not CheckForMutexes('plotart-app');
  if not Result then
    MsgBox('plotart ist noch offen. Bitte schließe zuerst das Fenster.', mbInformation, MB_OK);
end;

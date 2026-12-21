; Inno Setup script (https://jrsoftware.org/isinfo.php)
; 1) Bump APP_VERSION in ui\updater.py (both the app and this installer read it).
; 2) Build the app first with: build.bat release
; 3) Open this file in Inno Setup and press Compile (Ctrl+F9).
; 4) The installer is created in the "installer" folder.
; Keep this file in the project root, next to main.py, fly.ico and dist\.

#define AppVersion ""
#define VerFile FileOpen(SourcePath + "\ui\updater.py")
#sub ExtractVersion
  #define private Line Trim(FileRead(VerFile))
  #define private EqPos Pos("=", Line)
  #if EqPos > 0
    #if Trim(Copy(Line, 1, EqPos - 1)) == "APP_VERSION"
      #define private Val Trim(Copy(Line, EqPos + 1))
      #define private HashPos Pos("#", Val)
      #if HashPos > 0
        #define private Val Trim(Copy(Val, 1, HashPos - 1))
      #endif
      #define public AppVersion StringChange(StringChange(Val, '"', ""), "'", "")
    #endif
  #endif
#endsub
#for {0; !FileEof(VerFile) && AppVersion == ""; 0} ExtractVersion
#expr FileClose(VerFile)

#if AppVersion == ""
  #error Could not read APP_VERSION from ui\updater.py
#endif

[Setup]
AppName=Fly Island
AppVersion={#AppVersion}
AppPublisher=Kislaya
DefaultDirName={autopf}\FlyIsland
DefaultGroupName=Fly Island
OutputDir=installer
OutputBaseFilename=FlyIslandSetup
SetupIconFile=fly.ico
UninstallDisplayIcon={app}\FlyIsland.exe
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Tasks]
Name: "startup"; Description: "Start Fly Island when Windows starts"
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "dist\FlyIsland\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Fly Island"; Filename: "{app}\FlyIsland.exe"
Name: "{userstartup}\Fly Island"; Filename: "{app}\FlyIsland.exe"; Tasks: startup
Name: "{userdesktop}\Fly Island"; Filename: "{app}\FlyIsland.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\FlyIsland.exe"; Description: "Launch Fly Island"; Flags: nowait postinstall

[UninstallRun]
; Close the app before its files are removed
Filename: "{sys}\taskkill.exe"; Parameters: "/F /IM FlyIsland.exe"; Flags: runhidden; RunOnceId: "StopFlyIsland"

[Code]
// Close a running copy before installing or updating, so files aren't locked
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM FlyIsland.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Result := '';
end;

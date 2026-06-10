; ============================================================================
; Automator — Inno Setup script
;
; Build via:  python build_installer.py
; Output:     dist/AutomatorSetup.exe   (single-file installer)
; ============================================================================

#define MyAppName         "Automator"
#define MyAppVersion      "0.5.3"
#define MyAppPublisher    "@Murlee"
#define MyAppURL          "https://mindegame.infinityfreeapp.com"
#define MyAppExeName      "Automator.exe"
#define ProjectRoot       SourcePath + "..\"

[Setup]
; AppId is the unique identifier used to track installs / upgrades.
; Do NOT change this once you've shipped — keep it stable across releases.
AppId={{A7F7B23C-4D8E-4F11-92E7-3B5A1C6D2E8F}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL=mailto:Mohsiniqbalsumra@gmail.com
AppUpdatesURL={#MyAppURL}
VersionInfoVersion={#MyAppVersion}.0

DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
DisableDirPage=no
AllowNoIcons=yes

LicenseFile={#ProjectRoot}installer\LICENSE.txt
OutputDir={#ProjectRoot}dist
OutputBaseFilename=AutomatorSetup

Compression=lzma2
SolidCompression=yes
WizardStyle=modern

PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}
SetupIconFile={#ProjectRoot}icon\1.ico

ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; \
    Description: "{cm:CreateDesktopIcon}"; \
    GroupDescription: "{cm:AdditionalIcons}"; \
    Flags: unchecked
Name: "startupicon"; \
    Description: "Start {#MyAppName} when Windows starts"; \
    GroupDescription: "Additional options:"; \
    Flags: unchecked

[Files]
Source: "{#ProjectRoot}dist\Automator.exe"; \
    DestDir: "{app}"; Flags: ignoreversion
Source: "{#ProjectRoot}installer\LICENSE.txt"; \
    DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; \
    Filename: "{app}\{#MyAppExeName}"; \
    WorkingDir: "{app}"
Name: "{group}\Uninstall {#MyAppName}"; \
    Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; \
    Filename: "{app}\{#MyAppExeName}"; \
    WorkingDir: "{app}"; Tasks: desktopicon
Name: "{userstartup}\{#MyAppName}"; \
    Filename: "{app}\{#MyAppExeName}"; \
    WorkingDir: "{app}"; Tasks: startupicon

[Run]
Filename: "{app}\{#MyAppExeName}"; \
    Description: "{cm:LaunchProgram,{#MyAppName}}"; \
    Flags: nowait postinstall skipifsilent

[UninstallDelete]
; The %APPDATA%\Automator folder is removed conditionally at uninstall time
; via [Code] — the user is asked whether to keep their settings or wipe.

[Code]
// ---------- install ----------------------------------------------------- //
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  // Politely terminate any running Automator before overwriting files.
  Exec(ExpandConstant('{cmd}'), '/C taskkill /F /IM Automator.exe',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Result := True;
end;

// ---------- uninstall --------------------------------------------------- //
function InitializeUninstall(): Boolean;
var
  ResultCode: Integer;
begin
  // Stop any running instance so we can delete the .exe.
  Exec(ExpandConstant('{cmd}'), '/C taskkill /F /IM Automator.exe',
       '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Result := True;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  UserDataPath: String;
begin
  if CurUninstallStep = usPostUninstall then begin
    // 1. Remove the "Launch at Windows startup" registry entry, in case the
    //    user turned that on inside Automator.
    RegDeleteValue(HKEY_CURRENT_USER,
                   'Software\Microsoft\Windows\CurrentVersion\Run',
                   'Automator');

    // 2. Offer to wipe the user's settings + learned data for a 100% clean
    //    uninstall.  Default = Yes so plain users get a tidy machine.
    UserDataPath := ExpandConstant('{userappdata}\Automator');
    if DirExists(UserDataPath) then begin
      // NOTE: Inno's preprocessor treats `#` at the start of a line as a
      // directive, so we keep every `#13#10` (CRLF) on the same line as its
      // preceding string.
      if MsgBox(
           'Also delete your Automator settings and learned data?' + #13#10 + #13#10 +
           'This will remove the folder:' + #13#10 +
           '   ' + UserDataPath + #13#10 + #13#10 +
           'Click YES for a 100% clean removal.' + #13#10 +
           'Click NO to keep your settings (handy if you plan to reinstall).',
           mbConfirmation, MB_YESNO) = IDYES then
      begin
        DelTree(UserDataPath, True, True, True);
      end;
    end;
  end;
end;

; Inno Setup script for GuiaAgent (Windows onedir PyInstaller bundle).
; Build after PyInstaller:
;   uv run --with pyinstaller pyinstaller --noconfirm --clean --distpath dist-exe --workpath build-exe packaging/guiaagent.spec
;   iscc packaging/guiaagent.iss
;
; Signing (future): configure a SignTool in Inno Setup and uncomment SignTool below.

#define MyAppName "GuiaAgent"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "GuiaAgent"
#define MyAppExeName "guiaagent.exe"

[Setup]
AppId={{8C8C4E5D-6A29-4F0F-9D6E-4D1B4D7A8E12}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist-installer
OutputBaseFilename=GuiaAgent-{#MyAppVersion}-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
; SignTool=signtool

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist-exe\guiaagent\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Parameters: "serve"; WorkingDir: "{app}"
Name: "{autoprograms}\{#MyAppName} (Lite)"; Filename: "{app}\{#MyAppExeName}"; Parameters: "serve --lite"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Parameters: "serve"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Parameters: "serve"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

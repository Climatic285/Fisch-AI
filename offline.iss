[Setup]
AppId=FischAIControlCenter
AppName=Fisch AI
AppVersion={#AppVersion}
DefaultDirName={localappdata}\FischAI\App
PrivilegesRequired=lowest
DisableDirPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=dist
OutputBaseFilename=FischAI_Setup_v{#AppVersion}
Compression=lzma2
SolidCompression=yes
SetupIconFile=app\icon.ico
CloseApplications=no
[Languages]
Name: "hu"; MessagesFile: "compiler:Languages\Hungarian.isl"
[Files]
Source: "dist\FischAI.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\FischCommunity.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "KOZOSSEG.md"; DestDir: "{app}"
Source: "UTMUTATO.md"; DestDir: "{app}"
Source: "shortcut.ps1"; DestDir: "{app}"
[Icons]
Name: "{userdesktop}\Fisch AI Start"; Filename: "{app}\FischAI.exe"; WorkingDir: "{app}"
Name: "{userprograms}\Fisch AI helyi szerver"; Filename: "{app}\FischCommunity.exe"; WorkingDir: "{app}"
[Code]
var HadOld: Boolean; Target, Saved: String;
function PrepareToInstall(var NeedsRestart: Boolean): String;
var Code: Integer;
begin
  Result := '';
  ExtractTemporaryFile('FischAI.exe');
  if not Exec(ExpandConstant('{tmp}\FischAI.exe'),'--self-test','',SW_HIDE,ewWaitUntilTerminated,Code) or (Code <> 0) then begin
    Result := 'Az előzetes önellenőrzés sikertelen. A korábbi telepítés változatlan.';
    exit;
  end;
  Target := ExpandConstant('{app}\FischAI.exe');
  Saved := ExpandConstant('{localappdata}\FischAI\FischAI.previous.exe');
  HadOld := FileExists(Target);
  if HadOld then begin
    if not FileCopy(Target, Saved, False) then
      Result := 'A korábbi program mentése nem sikerült.';
  end;
end;
procedure CurStepChanged(CurStep: TSetupStep);
var Code: Integer; Ok: Boolean;
begin
  if CurStep = ssPostInstall then begin
    Ok := Exec(Target,'--self-test','',SW_HIDE,ewWaitUntilTerminated,Code);
    if (not Ok) or (Code <> 0) then begin
      if HadOld then begin
        if not FileCopy(Saved,Target,False) then
          RaiseException('Kézi visszaállítás szükséges innen: ' + Saved);
      end else DeleteFile(Target);
      RaiseException('Az indítási próba sikertelen, az új verzió nem használható.');
    end;
  end;
end;

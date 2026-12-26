; -*- coding: utf-8 -*-
; 生蚝破甲 · Inno Setup 通用安装脚本（安装目录固定为 生蚝破甲.exe，支持无残留静默覆写升级）
; 用法: ISCC.exe 生蚝破甲-v2.3.0-setup.iss
;       或由 publish_release.py 自动传入 /DMyAppVersion=x.y.z /DSrcDir=...

#ifndef MyAppVersion
  #define MyAppVersion "2.3.1"
#endif
#define MyAppName "生蚝破甲"
#define MyAppPublisher "生蚝网络"
#define MyAppInstalledExe "生蚝破甲.exe"
#ifndef SrcDir
  #ifndef SrcExe
    #define SrcDir "D:\生蚝\生蚝破甲4\dist\生蚝破甲-v" + MyAppVersion + "-dir"
  #endif
#endif

[Setup]
AppId={{ShenghaoPoJiaV23-8F2C-4B3D-9E5A-6C7D1B2E3F4A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\生蚝破甲
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
SetupIconFile=D:\生蚝\生蚝破甲4\policy\生蚝破甲.ico
UninstallDisplayIcon={app}\{#MyAppInstalledExe}
ArchitecturesAllowed=x64compatible
Compression=lzma2/max
SolidCompression=yes
PrivilegesRequired=admin
CloseApplications=force
RestartApplications=no
WizardStyle=modern
ShowLanguageDialog=no
DisableDirPage=no
OutputBaseFilename=生蚝破甲-v{#MyAppVersion}-Setup
OutputDir=D:\生蚝\生蚝破甲4\dist

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："; Flags: checkedonce
Name: "startmenu"; Description: "创建开始菜单快捷方式"; GroupDescription: "附加任务："; Flags: checkedonce

[InstallDelete]
Type: files; Name: "{app}\生蚝破甲.exe.old*"
Type: filesandordirs; Name: "{app}\_internal"

[Files]
#ifdef SrcDir
Source: "{#SrcDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs restartreplace
#else
Source: "{#SrcExe}"; DestDir: "{app}"; DestName: "{#MyAppInstalledExe}"; Flags: ignoreversion restartreplace
#endif

[Registry]
; 注册 shenhao-pojia:// 自定义 URL 协议，供网页「上传评分」按钮深链唤起本软件
Root: HKCU; Subkey: "Software\Classes\shenhao-pojia"; ValueType: string; ValueName: ""; ValueData: "URL:生蚝破甲协议"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\shenhao-pojia"; ValueType: string; ValueName: "URL Protocol"; ValueData: ""; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\shenhao-pojia\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\{#MyAppInstalledExe},0"
Root: HKCU; Subkey: "Software\Classes\shenhao-pojia\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\{#MyAppInstalledExe}"" ""%1"""

[Run]
; 去掉 skipifsilent，确保软件内在线静默更新完成后自动拉起新版本
Filename: "{app}\{#MyAppInstalledExe}"; Description: "立即运行 {#MyAppName}"; Flags: nowait postinstall

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
  AppDir, AppDirEsc, OldExe, BackupExe, PsCmd: String;
begin
  Result := '';
  AppDir := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
  AppDirEsc := AppDir;
  StringChangeEx(AppDirEsc, '''', '''''', True);

  // 1) 精确结束安装目录（含子目录）内非 Setup 的旧版进程，并等待最多 10 秒退出；
  //    去掉尾部反斜杠防止与 GetDirectoryName 返回值不匹配，也不再调用会触发杀软
  //    行为拦截（T1562.001）的 Add-MpPreference。
  PsCmd := '-NoProfile -ExecutionPolicy Bypass -Command "' +
    '$d = [IO.Path]::GetFullPath(''' + AppDirEsc + ''').TrimEnd(''\''); ' +
    '$self = $PID; ' +
    'function Get-Targets { @(Get-CimInstance Win32_Process | Where-Object { ' +
      '$_.ProcessId -ne $self -and $_.Name -notlike ''*Setup*'' -and $_.ExecutablePath -and ' +
      '( [string]::Equals(([IO.Path]::GetDirectoryName($_.ExecutablePath)).TrimEnd(''\''), $d, [StringComparison]::OrdinalIgnoreCase) -or ' +
      '  $_.ExecutablePath.StartsWith($d + ''\'', [StringComparison]::OrdinalIgnoreCase) ) ' +
    '}) }; ' +
    '$procs = Get-Targets; ' +
    'foreach ($p in $procs) { try { (Get-Process -Id $p.ProcessId -ErrorAction Stop).CloseMainWindow() | Out-Null } catch {} }; ' +
    'if ($procs.Count -gt 0) { Start-Sleep -Milliseconds 500 }; ' +
    'foreach ($p in (Get-Targets)) { Stop-Process -Id $p.ProcessId -Force -ErrorAction SilentlyContinue }; ' +
    'for ($i = 0; $i -lt 40; $i++) { if ((Get-Targets).Count -eq 0) { break }; Start-Sleep -Milliseconds 250 }' +
    '"';
  Exec('powershell.exe', PsCmd, '', SW_HIDE, ewWaitUntilTerminated, ResultCode);

  // 2) 原生把旧 生蚝破甲.exe 改名为 .old 腾出目标路径（Windows 允许重命名运行中 exe），
  //    彻底绕开覆盖安装时的 MoveFile code 5 冲突。
  OldExe := AppDir + '\{#MyAppInstalledExe}';
  if FileExists(OldExe) then
  begin
    BackupExe := OldExe + '.old';
    if FileExists(BackupExe) then
      DeleteFile(BackupExe);
    if not RenameFile(OldExe, BackupExe) then
      RenameFile(OldExe, OldExe + '.old.' + GetDateTimeString('hhnnss', '', ''));
  end;
end;

procedure SafeCreateLink(const LinkFile, Desc, Target, WorkDir, IconFile: String);
begin
  try
    if FileExists(LinkFile) then
      DeleteFile(LinkFile);
    CreateShellLink(LinkFile, Desc, Target, '', WorkDir, IconFile, 0, SW_SHOWNORMAL);
  except
    // 公共/用户桌面或开始菜单被杀软防篡改或 Windows 受控文件夹访问拦截时静默跳过，不中断安装
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  AppExe, AppDir, UninsExe, GroupDir, CommonLink: String;
begin
  if CurStep <> ssPostInstall then
    Exit;

  AppDir := ExpandConstant('{app}');
  AppExe := ExpandConstant('{app}\{#MyAppInstalledExe}');
  UninsExe := ExpandConstant('{uninstallexe}');

  // 快捷方式改为写入当前用户桌面与用户开始菜单（不再写入 C:\Users\Public\Desktop）
  if WizardIsTaskSelected('desktopicon') then
  begin
    SafeCreateLink(ExpandConstant('{userdesktop}\{#MyAppName}.lnk'), '{#MyAppName}', AppExe, AppDir, AppExe);
    try
      CommonLink := ExpandConstant('{commondesktop}\{#MyAppName}.lnk');
      if FileExists(CommonLink) then
        DeleteFile(CommonLink);
    except
    end;
  end;

  if WizardIsTaskSelected('startmenu') then
  begin
    GroupDir := ExpandConstant('{userprograms}\{#MyAppName}');
    try
      ForceDirectories(GroupDir);
      SafeCreateLink(GroupDir + '\{#MyAppName}.lnk', '{#MyAppName}', AppExe, AppDir, AppExe);
      SafeCreateLink(GroupDir + '\卸载 {#MyAppName}.lnk', '卸载 {#MyAppName}', UninsExe, AppDir, UninsExe);
    except
    end;
  end;
end;

[UninstallRun]
Filename: "{cmd}"; Parameters: "/c taskkill /f /im ""生蚝破甲.exe"" >nul 2>&1"; \
    Flags: runhidden runascurrentuser waituntilterminated; RunOnceId: "KillPoJia"

[UninstallDelete]
Type: files; Name: "{app}\生蚝破甲.exe.old*"
Type: files; Name: "{userdesktop}\{#MyAppName}.lnk"
Type: files; Name: "{commondesktop}\{#MyAppName}.lnk"
Type: filesandordirs; Name: "{userprograms}\{#MyAppName}"

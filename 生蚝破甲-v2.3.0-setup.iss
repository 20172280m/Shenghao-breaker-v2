; -*- coding: utf-8 -*-
; 生蚝破甲 · Inno Setup 通用安装脚本（安装目录固定为 生蚝破甲.exe，支持无残留静默覆写升级）
; 用法: ISCC.exe 生蚝破甲-v2.3.0-setup.iss
;       或由 publish_release.py 自动传入 /DMyAppVersion=x.y.z /DSrcExe=...

#ifndef MyAppVersion
  #define MyAppVersion "2.3.1"
#endif
#define MyAppName "生蚝破甲"
#define MyAppPublisher "生蚝网络"
#define MyAppInstalledExe "生蚝破甲.exe"
#ifndef SrcExe
  #define SrcExe "D:\生蚝\生蚝破甲4\dist\生蚝破甲-v" + MyAppVersion + ".exe"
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
PrivilegesRequired=lowest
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

[Files]
Source: "{#SrcExe}"; DestDir: "{app}"; DestName: "{#MyAppInstalledExe}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppInstalledExe}"; WorkingDir: "{app}"; Tasks: startmenu
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"; Tasks: startmenu
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppInstalledExe}"; WorkingDir: "{app}"; Tasks: desktopicon; IconFilename: "{app}\{#MyAppInstalledExe}"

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
begin
  Result := '';
  Exec(ExpandConstant('{cmd}'),
    '/c taskkill /f /im "生蚝破甲.exe" /im "生蚝破甲-v2.3.0.exe" /im "生蚝破甲-v2.3.1.exe" /im "生蚝破甲-v2.5.0.exe" /im "生蚝破甲-v2.5.1.exe" /im "生蚝破甲-v2.5.2.exe" >nul 2>&1',
    '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
end;

[UninstallRun]
Filename: "{cmd}"; Parameters: "/c taskkill /f /im ""生蚝破甲.exe"" /im ""生蚝破甲-v2.3.0.exe"" /im ""生蚝破甲-v2.3.1.exe"" /im ""生蚝破甲-v2.5.0.exe"" /im ""生蚝破甲-v2.5.1.exe"" /im ""生蚝破甲-v2.5.2.exe"" >nul 2>&1"; \
    Flags: runhidden runascurrentuser waituntilterminated; RunOnceId: "KillPoJia"

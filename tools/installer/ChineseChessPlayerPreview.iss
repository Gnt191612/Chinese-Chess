; 三个自愿安装的预览版分别维护程序、模型、棋局及卸载信息。
#ifndef GameExe
  #error 请设置 GameExe 为 Release x64 游戏程序
#endif
#ifndef Player
  #error 请设置 Player 为 wang、xu 或 zheng
#endif
#if Player == "wang"
  #define Person "王天一"
  #define ProductId "{{DE9F0239-F05C-4D37-B2A4-6C49764F959D}"
  #define FileStem "Wang"
#elif Player == "xu"
  #define Person "许银川"
  #define ProductId "{{658D4518-5C30-43D1-B89A-E628FC38FD25}"
  #define FileStem "Xu"
#elif Player == "zheng"
  #define Person "郑惟桐"
  #define ProductId "{{28E93627-FC4F-43DF-9387-A46E66FC1D72}"
  #define FileStem "Zheng"
#else
  #error 未知棋手
#endif
#define ProductName "中国象棋 · " + Person + "棋风试玩"
#define StyleRoot "..\..\plugins\styles\preview-1"
[Setup]
AppId={#ProductId}
AppName={#ProductName}
AppVersion=0.6.0-preview.1
AppPublisher=Gnt191612
AppPublisherURL=https://github.com/Gnt191612/Chinese-Chess
DefaultDirName={localappdata}\Programs\ChineseChess-Preview-{#FileStem}
DefaultGroupName={#ProductName}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
MinVersion=10.0
OutputDir=..\..\build\player-previews
OutputBaseFilename=Chinese-Chess-{#FileStem}-Preview-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\中国象棋.exe
[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
[Files]
Source: "{#GameExe}"; DestDir: "{app}"; DestName: "中国象棋.exe"; Flags: ignoreversion
Source: "{#StyleRoot}\{#Player}\style.xqpolicy"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#StyleRoot}\README.md"; DestDir: "{app}"; DestName: "棋风试玩说明.md"; Flags: ignoreversion
Source: "..\..\research\wang-tianyi\ccpd-368a47a\CCPD-LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\research\wang-tianyi\ccpd-368a47a\CCPD-README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\{#ProductName}"; Filename: "{app}\中国象棋.exe"; WorkingDir: "{app}"
Name: "{group}\卸载{#Person}棋风试玩"; Filename: "{uninstallexe}"
[Run]
Filename: "{app}\中国象棋.exe"; Description: "开始与{#Person}棋风试玩版对弈"; Flags: nowait postinstall skipifsilent

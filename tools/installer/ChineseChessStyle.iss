; 隔离的棋风实验体验安装器，不覆盖原游戏或个人棋局。
#ifndef GameExe
  #error 请指定当前源码构建的GameExe
#endif
#ifndef StyleRoot
  #define StyleRoot "..\..\research\wang-tianyi\policy-v5"
#endif
#ifndef PackageVersion
  #define PackageVersion "0.5.0"
#endif
[Setup]
AppId={{6F2C6581-A34E-487C-8692-AF5A332CD3A1}
AppName=中国象棋-王天一历史棋风实验
AppVersion={#PackageVersion}
AppPublisher=Gnt191612
DefaultDirName={localappdata}\Programs\ChineseChessStyle
DefaultGroupName=中国象棋-棋风实验
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
MinVersion=10.0
OutputDir=..\..\build\style-installer
OutputBaseFilename=Chinese-Chess-Wang-Style-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
InfoBeforeFile={#StyleRoot}\README.md
[Languages]
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
[Files]
Source: "{#GameExe}"; DestDir: "{app}"; DestName: "中国象棋.exe"; Flags: ignoreversion
Source: "{#StyleRoot}\models\target.xqpolicy"; DestDir: "{app}"; DestName: "style.xqpolicy"; Flags: ignoreversion
Source: "{#StyleRoot}\external.json"; DestDir: "{app}"; DestName: "棋风验证.json"; Flags: ignoreversion
Source: "{#StyleRoot}\README.md"; DestDir: "{app}"; DestName: "棋风实验说明.md"; Flags: ignoreversion
Source: "..\..\research\wang-tianyi\ccpd-368a47a\CCPD-LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\research\wang-tianyi\ccpd-368a47a\CCPD-README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\..\THIRD_PARTY_NOTICES.md"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{group}\王天一历史棋风实验"; Filename: "{app}\中国象棋.exe"; WorkingDir: "{app}"
Name: "{group}\棋风实验说明"; Filename: "{app}\棋风实验说明.md"
Name: "{group}\卸载"; Filename: "{uninstallexe}"
[Run]
Filename: "{app}\中国象棋.exe"; Description: "启动历史棋风实验"; Flags: nowait postinstall skipifsilent

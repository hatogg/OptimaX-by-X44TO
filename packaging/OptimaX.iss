; OptimaX by X44TO — інсталятор (Inno Setup 6.3+ або 7.x)
; Збирається через build_installer.bat; версію та шлях до файлів програми підставляє скрипт збірки.

#ifndef MyAppVersion
  #define MyAppVersion "7.9.0"
#endif
; 7.2: бета (7.2.0-beta.1) — у VersionInfoVersion лише цифри, тож суфікс «-beta.N» відкидаємо
#if Pos("-", MyAppVersion) > 0
  #define MyAppVersionNum Copy(MyAppVersion, 1, Pos("-", MyAppVersion) - 1)
#else
  #define MyAppVersionNum MyAppVersion
#endif
#ifndef AppBuildDir
  #define AppBuildDir "..\dist\OptimaX"
#endif
#define MyAppName "OptimaX"
#define MyAppPublisher "X44TO"
#define MyAppExe "OptimaX.exe"
#define MyAppUserModelID "X44TO.OptimaX"

[Setup]
AppId={{8F3C2A61-4B7E-4D21-9C5A-0E6F1B2D7A44}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppCopyright=© {#MyAppPublisher}
VersionInfoVersion={#MyAppVersionNum}
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=OptimaX by X44TO Setup
VersionInfoProductName={#MyAppName}
DefaultDirName={autopf}\{#MyAppName}
DisableProgramGroupPage=yes
DisableDirPage=auto
DisableReadyPage=no
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; будь-яка 64-бітна Windows 10 або 11; на збірках, старших за 1809, InitializeSetup попереджає (див. [Code])
MinVersion=10.0
OutputDir=..\Output
OutputBaseFilename=OptimaX-Setup-{#MyAppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName=OptimaX by X44TO
WizardStyle=modern
WizardImageFile=wizard-100.bmp,wizard-150.bmp,wizard-200.bmp
WizardSmallImageFile=wizard-small-100.bmp,wizard-small-150.bmp,wizard-small-200.bmp
Compression=lzma2/ultra64
SolidCompression=yes
; поки OptimaX працює, інсталятор попросить його закрити (ці м'ютекси створює сама програма)
AppMutex=OptimaX_X44TO,Global\OptimaX_X44TO
CloseApplications=yes
RestartApplications=no
ShowLanguageDialog=yes
LanguageDetectionMethod=uilanguage
#ifdef UseSign
SignTool=std
SignedUninstaller=yes
#endif

[Languages]
Name: "uk"; MessagesFile: "compiler:Languages\Ukrainian.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "pl"; MessagesFile: "compiler:Languages\Polish.isl"
; китайської й гінді в комплекті Inno Setup немає: вікна майстра — англійською, наші повідомлення — перекладені
Name: "zh"; MessagesFile: "compiler:Default.isl"
Name: "hi"; MessagesFile: "compiler:Default.isl"

[LangOptions]
zh.LanguageName=中文
zh.LanguageID=$0804
hi.LanguageName=हिन्दी
hi.LanguageID=$0439

[CustomMessages]
uk.AutoStart=Запускати OptimaX разом із Windows (згорнутим у трей)
en.AutoStart=Start OptimaX with Windows (minimized to the tray)
uk.StartupGroup=Автозапуск:
en.StartupGroup=Startup:
uk.SettingAutoStart=Налаштування автозапуску…
en.SettingAutoStart=Setting up startup…
uk.RevertAsk=Повернути всі зміни, які зробив OptimaX (оптимізації, служби, DNS тощо), до ваших початкових значень?%n%nЯкщо натиснути «Ні», оптимізації залишаться в системі.
en.RevertAsk=Roll back every change OptimaX made (tweaks, services, DNS, etc.) to your original values?%n%nIf you choose No, the optimizations stay in the system.
uk.DeleteDataAsk=Видалити також налаштування OptimaX, список ігор і журнал змін?
en.DeleteDataAsk=Also delete OptimaX settings, the game list and the change journal?
uk.DeleteDataKeepAsk=У системі лишилися зміни OptimaX, які не відкочено.%n%nВидалити налаштування OptimaX і список ігор?%n%nЖурнал змін і аварійний відкат залишаться в будь-якому разі: без них ці зміни вже не повернути. Файл OptimaX-Rescue.cmd на робочому столі повертає їх і без програми.
en.DeleteDataKeepAsk=Some OptimaX changes are still in the system and have not been rolled back.%n%nDelete OptimaX settings and the game list?%n%nThe change journal and the emergency rollback stay either way: without them these changes could no longer be undone. OptimaX-Rescue.cmd on the desktop rolls them back without the program.
uk.StartingDns=Запуск фільтра реклами…
en.StartingDns=Starting the ad blocker…
uk.AppComment=Оптимізація Windows для ігор, ноутбуків і старих ПК
en.AppComment=Windows optimization for gaming, laptops and old PCs
uk.RescueName=OptimaX — аварійний відкат
en.RescueName=OptimaX — Emergency rollback
uk.RescueComment=Повертає зміни OptimaX без запуску програми, також із безпечного режиму
en.RescueComment=Rolls back OptimaX changes without starting the program, also from Safe Mode
uk.OldWindows=У вас Windows 10 збірки %1, вона старша за версію 1809 (17763).%n%nOptimaX перевіряють на новіших версіях Windows: на цій програма може не запуститися, а частина оптимізацій буде недоступна.%n%nВсе одно встановити?
en.OldWindows=You have Windows 10 build %1, which is older than version 1809 (17763).%n%nOptimaX is tested on newer versions of Windows: on this one the program may not start, and some optimizations won't be available.%n%nInstall anyway?
fr.AutoStart=Démarrer OptimaX avec Windows (réduit dans la zone de notification)
fr.StartupGroup=Démarrage :
fr.SettingAutoStart=Configuration du démarrage…
fr.RevertAsk=Annuler tous les changements d'OptimaX (optimisations, services, DNS, etc.) et rétablir vos valeurs d'origine ?%n%nSi vous choisissez Non, les optimisations restent dans le système.
fr.DeleteDataAsk=Supprimer aussi les réglages d'OptimaX, la liste des jeux et le journal des changements ?
fr.DeleteDataKeepAsk=Certains changements d'OptimaX sont encore présents et n'ont pas été annulés.%n%nSupprimer les réglages d'OptimaX et la liste des jeux ?%n%nLe journal et la restauration d'urgence restent dans tous les cas : sans eux, ces changements ne pourraient plus être annulés. OptimaX-Rescue.cmd sur le bureau les annule sans le programme.
fr.StartingDns=Démarrage du bloqueur de pub…
fr.AppComment=Optimisation de Windows pour le jeu, les portables et les vieux PC
fr.RescueName=OptimaX — Restauration d'urgence
fr.RescueComment=Annule les changements d'OptimaX sans lancer le programme, même en mode sans échec
fr.OldWindows=Vous avez Windows 10 build %1, antérieur à la version 1809 (17763).%n%nOptimaX est testé sur des versions plus récentes : ici le programme peut ne pas démarrer et certaines optimisations ne seront pas disponibles.%n%nInstaller quand même ?
pl.AutoStart=Uruchamiaj OptimaX z Windows (zminimalizowany do zasobnika)
pl.StartupGroup=Autostart:
pl.SettingAutoStart=Konfigurowanie autostartu…
pl.RevertAsk=Cofnąć wszystkie zmiany OptimaX (optymalizacje, usługi, DNS itd.) do Twoich pierwotnych wartości?%n%nJeśli wybierzesz Nie, optymalizacje zostaną w systemie.
pl.DeleteDataAsk=Usunąć także ustawienia OptimaX, listę gier i dziennik zmian?
pl.DeleteDataKeepAsk=W systemie pozostały zmiany OptimaX, których nie cofnięto.%n%nUsunąć ustawienia OptimaX i listę gier?%n%nDziennik zmian i awaryjne cofanie zostaną w każdym przypadku: bez nich tych zmian nie da się już cofnąć. OptimaX-Rescue.cmd na pulpicie cofa je bez programu.
pl.StartingDns=Uruchamianie blokady reklam…
pl.AppComment=Optymalizacja Windows do gier, laptopów i starych PC
pl.RescueName=OptimaX — Awaryjne cofanie
pl.RescueComment=Cofa zmiany OptimaX bez uruchamiania programu, także w trybie awaryjnym
pl.OldWindows=Masz Windows 10 w kompilacji %1, starszej niż wersja 1809 (17763).%n%nOptimaX jest testowany na nowszych wersjach Windows: tutaj program może się nie uruchomić, a część optymalizacji będzie niedostępna.%n%nZainstalować mimo to?
zh.AutoStart=随 Windows 启动 OptimaX（最小化到托盘）
zh.StartupGroup=启动：
zh.SettingAutoStart=正在设置自启动…
zh.RevertAsk=将 OptimaX 做的所有更改（优化、服务、DNS 等）恢复为你原来的值？%n%n选择“否”则优化保留在系统中。
zh.DeleteDataAsk=同时删除 OptimaX 设置、游戏列表和更改日志？
zh.DeleteDataKeepAsk=系统中仍有未撤销的 OptimaX 更改。%n%n删除 OptimaX 设置和游戏列表？%n%n更改日志和紧急回滚无论如何都会保留：没有它们就无法撤销这些更改。桌面上的 OptimaX-Rescue.cmd 无需程序即可撤销。
zh.StartingDns=正在启动广告拦截…
zh.AppComment=面向游戏、笔记本和老电脑的 Windows 优化
zh.RescueName=OptimaX — 紧急回滚
zh.RescueComment=无需启动程序即可撤销 OptimaX 的更改，安全模式下也可用
zh.OldWindows=你的 Windows 10 内部版本为 %1，早于 1809 (17763)。%n%nOptimaX 在更新的 Windows 版本上测试：在此版本上程序可能无法启动，部分优化不可用。%n%n仍要安装吗？
hi.AutoStart=OptimaX को Windows के साथ शुरू करें (ट्रे में छिपा हुआ)
hi.StartupGroup=स्टार्टअप:
hi.SettingAutoStart=स्टार्टअप सेट किया जा रहा है…
hi.RevertAsk=OptimaX के सभी बदलाव (ऑप्टिमाइज़ेशन, सेवाएँ, DNS आदि) आपके मूल मानों पर वापस करें?%n%n“नहीं” चुनने पर ऑप्टिमाइज़ेशन सिस्टम में रहेंगे।
hi.DeleteDataAsk=OptimaX की सेटिंग्स, गेम सूची और बदलाव जर्नल भी हटाएँ?
hi.DeleteDataKeepAsk=सिस्टम में OptimaX के कुछ बदलाव अब भी हैं जो वापस नहीं हुए।%n%nOptimaX की सेटिंग्स और गेम सूची हटाएँ?%n%nबदलाव जर्नल और आपातकालीन रोलबैक हर हाल में रहेंगे: इनके बिना ये बदलाव वापस नहीं हो सकेंगे। डेस्कटॉप पर OptimaX-Rescue.cmd इन्हें प्रोग्राम के बिना वापस करता है।
hi.StartingDns=विज्ञापन ब्लॉकर शुरू हो रहा है…
hi.AppComment=गेमिंग, लैपटॉप और पुराने PC के लिए Windows ऑप्टिमाइज़ेशन
hi.RescueName=OptimaX — आपातकालीन रोलबैक
hi.RescueComment=प्रोग्राम चलाए बिना OptimaX के बदलाव वापस करता है, सेफ़ मोड से भी
hi.OldWindows=आपके पास Windows 10 बिल्ड %1 है, जो संस्करण 1809 (17763) से पुराना है।%n%nOptimaX नए Windows संस्करणों पर जाँचा जाता है: इस पर प्रोग्राम शायद न चले और कुछ ऑप्टिमाइज़ेशन उपलब्ध न हों।%n%nफिर भी इंस्टॉल करें?

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:AutoStart}"; GroupDescription: "{cm:StartupGroup}"; Flags: unchecked

[Files]
Source: "{#AppBuildDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; запускач аварійного відкату: сам сценарій OptimaX переписує після кожної зміни в %ProgramData%\OptimaX\rescue
Source: "OptimaX-Rescue.cmd"; DestDir: "{app}"; Flags: ignoreversion
; 7.4: GNU AGPL-3.0 — ліцензія й ліцензії сторонніх компонентів поруч із програмою
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD_PARTY_NOTICES.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Comment: "{cm:AppComment}"; AppUserModelID: "{#MyAppUserModelID}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Comment: "{cm:AppComment}"; AppUserModelID: "{#MyAppUserModelID}"; Tasks: desktopicon
Name: "{autoprograms}\{cm:RescueName}"; Filename: "{app}\OptimaX-Rescue.cmd"; WorkingDir: "{app}"; IconFilename: "{app}\{#MyAppExe}"; Comment: "{cm:RescueComment}"

[Registry]
; мова, вибрана в інсталяторі, стає мовою програми (поки її не змінять у налаштуваннях OptimaX)
Root: HKCU; Subkey: "Software\X44TO\OptimaX"; ValueType: string; ValueName: "Language"; ValueData: "{language}"; Flags: uninsdeletevalue uninsdeletekeyifempty
Root: HKCU; Subkey: "Software\X44TO"; Flags: uninsdeletekeyifempty

[Run]
; фільтр реклами (якщо був увімкнений) знову стартує з новою версією файлів
Filename: "{sys}\schtasks.exe"; Parameters: "/Run /TN ""OptimaX DNS"""; StatusMsg: "{cm:StartingDns}"; Flags: runhidden waituntilterminated; Check: DnsTaskWasRunning
Filename: "{app}\{#MyAppExe}"; Parameters: "--set-autostart"; Tasks: autostart; StatusMsg: "{cm:SettingAutoStart}"; Flags: runhidden waituntilterminated
; postinstall-запуск Inno робить від імені звичайного користувача через CreateProcess, а OptimaX.exe вимагає прав адміністратора —
; без shellexec це помилка 740 «потрібне підвищення». ShellExecute показує запит UAC і запускає від того самого користувача.
Filename: "{app}\{#MyAppExe}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent shellexec
; тихе оновлення з самої програми (/UPDATE=1): після встановлення запускаємо нову версію
Filename: "{app}\{#MyAppExe}"; Parameters: "--restarted"; Flags: nowait; Check: IsSilentUpdate

[Code]
var
  DnsTaskFound: Boolean;
  PendingChanges: Boolean;  { після --uninstall у журналі лишилися невідкочені зміни (OX-021) }

function IsSilentUpdate: Boolean;
begin
  Result := WizardSilent and (ExpandConstant('{param:UPDATE|0}') = '1');
end;

function InitializeSetup: Boolean;
var
  I: Integer;
  Win: TWindowsVersion;
begin
  { старі збірки Windows 10 не блокуємо, а попереджаємо: інтерфейс (Qt 6) офіційно підтримує 1809+ }
  GetWindowsVersionEx(Win);
  if (Win.Major = 10) and (Win.Build < 17763) and (not WizardSilent) then
    if MsgBox(FmtMessage(CustomMessage('OldWindows'), [IntToStr(Win.Build)]), mbConfirmation,
              MB_YESNO or MB_DEFBUTTON2) <> IDYES then
    begin
      Result := False;
      Exit;
    end;
  { під час оновлення програма сама закривається (повертає зміни режиму гри) — даємо їй до 2 хвилин }
  if ExpandConstant('{param:UPDATE|0}') = '1' then
    for I := 1 to 480 do
    begin
      if not CheckForMutexes('OptimaX_X44TO') then
        Break;
      Sleep(250);
    end;
  Result := True;
end;

{ Фільтр реклами працює від імені SYSTEM з файлу OptimaX.exe — зупиняємо його, щоб файл можна було замінити.
  Поки його немає, Windows користується резервним DNS роутера, тож інтернет не зникає. }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  ResultCode: Integer;
begin
  Result := '';
  DnsTaskFound := Exec(ExpandConstant('{sys}\schtasks.exe'), '/Query /TN "OptimaX DNS"', '', SW_HIDE,
    ewWaitUntilTerminated, ResultCode) and (ResultCode = 0);
  if DnsTaskFound then
  begin
    Exec(ExpandConstant('{sys}\schtasks.exe'), '/End /TN "OptimaX DNS"', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
    Sleep(1500);
  end;
end;

function DnsTaskWasRunning: Boolean;
begin
  Result := DnsTaskFound;
end;

{ Параметр командного рядка деінсталятора (без урахування регістру), напр. /DELETEDATA=1 }
function UninstParam(const Name: String): String;
var
  I: Integer;
  P: String;
begin
  Result := '';
  for I := 1 to ParamCount do
  begin
    P := ParamStr(I);
    if CompareText(Copy(P, 1, Length(Name) + 1), Name + '=') = 0 then
      Result := Copy(P, Length(Name) + 2, MaxInt);
  end;
end;

{ Видалити вміст Dir, крім підпапок Keep1, Keep2 і Keep3 }
procedure DelTreeExcept(const Dir, Keep1, Keep2, Keep3: String);
var
  FindRec: TFindRec;
begin
  if FindFirst(Dir + '\*', FindRec) then
  try
    repeat
      if (FindRec.Name <> '.') and (FindRec.Name <> '..') and
         (CompareText(FindRec.Name, Keep1) <> 0) and (CompareText(FindRec.Name, Keep2) <> 0) and
         (CompareText(FindRec.Name, Keep3) <> 0) then
      begin
        if (FindRec.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
          DelTree(Dir + '\' + FindRec.Name, True, True, True)
        else
          DeleteFile(Dir + '\' + FindRec.Name);
      end;
    until not FindNext(FindRec);
  finally
    FindClose(FindRec);
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
  Args: String;
  DeleteData: Boolean;
begin
  if CurUninstallStep = usUninstall then
  begin
    Args := '--uninstall';
    if (not UninstallSilent) and (MsgBox(CustomMessage('RevertAsk'), mbConfirmation, MB_YESNO) = IDYES) then
      Args := Args + ' --revert-all';
    { прибирає задачі планувальника, повертає режим гри та (за згодою) усі зміни.
      6.14 (OX-021): код 3 — у журналі лишилися невідкочені зміни; не вдалося запустити чи інший код — теж
      вважаємо, що лишилися: журнал краще зберегти зайвий раз, ніж стерти єдиний спосіб повернути зміни }
    if Exec(ExpandConstant('{app}\{#MyAppExe}'), Args, '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      PendingChanges := ResultCode <> 0
    else
      PendingChanges := True;
    { ярлик аварійного відкату в «Пуску» зникне разом із програмою — запускач лишаємо на робочому столі }
    if PendingChanges and (not UninstallSilent) then
      FileCopy(ExpandConstant('{app}\OptimaX-Rescue.cmd'), ExpandConstant('{userdesktop}\OptimaX-Rescue.cmd'), False);
  end;
  if CurUninstallStep = usPostUninstall then
  begin
    if UninstallSilent then
      DeleteData := UninstParam('/DELETEDATA') = '1'  { для перевірки в CI; без параметра дані лишаються, як і раніше }
    else if PendingChanges then
      DeleteData := MsgBox(CustomMessage('DeleteDataKeepAsk'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES
    else
      DeleteData := MsgBox(CustomMessage('DeleteDataAsk'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES;
    if DeleteData then
    begin
      DelTree(ExpandConstant('{userappdata}\OptimaX'), True, True, True);
      { списки й статистика фільтра реклами; журнал (state) і аварійний відкат (rescue) — лише якщо все відкочено;
        sound — модуль, на який ще посилаються неповернуті звукові пристрої }
      if PendingChanges then
        DelTreeExcept(ExpandConstant('{commonappdata}\OptimaX'), 'state', 'rescue', 'sound')
      else
        DelTree(ExpandConstant('{commonappdata}\OptimaX'), True, True, True);
    end;
  end;
end;

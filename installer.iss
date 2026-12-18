; Script para compilar SoulVoz-Setup.exe con Inno Setup 6 (https://jrsoftware.org/isinfo.php)
[Setup]
AppName=Soul Voz
AppVersion=2.0
AppPublisher=Lautaro
DefaultDirName={localappdata}\SoulVoz
DefaultGroupName=Soul Voz
OutputDir=dist
OutputBaseFilename=SoulVoz-Setup
SetupIconFile=soul.ico
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "Crear acceso directo en el Escritorio"; GroupDescription: "Accesos directos:"

[Files]
Source: "dist\SoulVoz\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Soul Voz"; Filename: "{app}\SoulVoz.exe"
Name: "{autodesktop}\Soul Voz"; Filename: "{app}\SoulVoz.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\SoulVoz.exe"; Description: "Ejecutar Soul Voz ahora"; Flags: nowait postinstall skipifsilent

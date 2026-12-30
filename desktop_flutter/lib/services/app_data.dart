import 'dart:io';

/// Resolves (and creates) the per-user application data directory:
/// - Windows: %APPDATA%\SmartChemistryLab
/// - macOS:   ~/Library/Application Support/SmartChemistryLab
/// - Linux:   $XDG_DATA_HOME/smart-chemistry-lab or ~/.local/share/...
Directory appDataDir() {
  final env = Platform.environment;
  Directory dir;
  if (Platform.isWindows) {
    final base = env['APPDATA'] ?? env['LOCALAPPDATA'] ?? env['USERPROFILE'] ?? '.';
    dir = Directory('$base\\SmartChemistryLab');
  } else if (Platform.isMacOS) {
    final home = env['HOME'] ?? '.';
    dir = Directory('$home/Library/Application Support/SmartChemistryLab');
  } else {
    final xdg = env['XDG_DATA_HOME'];
    final home = env['HOME'] ?? '.';
    final base = (xdg != null && xdg.isNotEmpty) ? xdg : '$home/.local/share';
    dir = Directory('$base/smart-chemistry-lab');
  }
  if (!dir.existsSync()) {
    dir.createSync(recursive: true);
  }
  return dir;
}

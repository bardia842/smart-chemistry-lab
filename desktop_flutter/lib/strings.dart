/// Minimal bilingual strings helper (fa default, en secondary) mirroring the
/// React build's t(fa, en) convention.
String tr(bool fa, String faText, String enText) => fa ? faText : enText;

class SectionTitles {
  const SectionTitles(this.fa, this.en);
  final String fa;
  final String en;
  String get(bool fa) => fa ? this.fa : this.en;
}

/// Section order matches the React/Tauri shell navigation exactly.
const List<SectionTitles> kSections = [
  SectionTitles('داشبورد', 'Dashboard'),
  SectionTitles('آزمایشگاه مجازی', 'Virtual Lab'),
  SectionTitles('بانک مواد PubChem', 'Chemical Database'),
  SectionTitles('مواد ذخیره‌شده', 'Saved Chemicals'),
  SectionTitles('نمایشگر مولکولی', 'Molecular Viewer'),
  SectionTitles('دستیار هوشمند', 'AI Assistant'),
  SectionTitles('تاریخچه آزمایش‌ها', 'Experiment History'),
  SectionTitles('گزارش و خروجی', 'Reports & Exports'),
  SectionTitles('تنظیمات', 'Settings'),
];

const int kSettingsIndex = 8;
const int kAssistantIndex = 5;
const int kLabIndex = 1;

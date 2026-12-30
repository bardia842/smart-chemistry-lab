import 'package:flutter_test/flutter_test.dart';
import 'package:smart_chemistry_lab_desktop/app_state.dart';
import 'package:smart_chemistry_lab_desktop/strings.dart';

void main() {
  test('tr() picks the requested language', () {
    expect(tr(true, 'سلام', 'hello'), 'سلام');
    expect(tr(false, 'سلام', 'hello'), 'hello');
  });

  test('section titles cover all nine sections in both languages', () {
    expect(kSections.length, 9);
    for (final s in kSections) {
      expect(s.fa, isNotEmpty);
      expect(s.en, isNotEmpty);
    }
    expect(kSections[kAssistantIndex].en, 'AI Assistant');
    expect(kSections[kSettingsIndex].en, 'Settings');
  });

  test('AiSettings JSON round-trip', () {
    final ai = AiSettings()
      ..mode = 'direct'
      ..url = 'https://example.test/v1/chat/completions'
      ..model = 'gpt-4o-mini'
      ..key = 'sk-test';
    final restored = AiSettings.fromJson(ai.toJson());
    expect(restored.mode, 'direct');
    expect(restored.url, ai.url);
    expect(restored.model, ai.model);
    expect(restored.key, ai.key);
  });
}

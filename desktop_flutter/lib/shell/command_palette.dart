import 'package:fluent_ui/fluent_ui.dart';
import 'package:flutter/services.dart';

import '../strings.dart';

/// One executable entry in the command palette.
class PaletteCommand {
  const PaletteCommand({
    required this.titleFa,
    required this.titleEn,
    required this.hintFa,
    required this.hintEn,
    required this.icon,
    required this.run,
    this.shortcut,
  });

  final String titleFa;
  final String titleEn;
  final String hintFa;
  final String hintEn;
  final IconData icon;
  final VoidCallback run;
  final String? shortcut;

  String title(bool fa) => tr(fa, titleFa, titleEn);
  String hint(bool fa) => tr(fa, hintFa, hintEn);

  bool matches(String query) {
    final q = query.trim().toLowerCase();
    if (q.isEmpty) return true;
    return titleFa.contains(q) ||
        titleEn.toLowerCase().contains(q) ||
        hintFa.contains(q) ||
        hintEn.toLowerCase().contains(q);
  }
}

/// Ctrl+K command palette: fuzzy-filtered, keyboard-first (arrows + Enter,
/// Esc closes). This is a real desktop affordance, not a web search box:
/// every entry executes an application command.
Future<void> showCommandPalette(
  BuildContext context, {
  required bool fa,
  required List<PaletteCommand> commands,
}) {
  return showDialog<void>(
    context: context,
    barrierDismissible: true,
    builder: (context) => _CommandPaletteDialog(fa: fa, commands: commands),
  );
}

class _CommandPaletteDialog extends StatefulWidget {
  const _CommandPaletteDialog({required this.fa, required this.commands});
  final bool fa;
  final List<PaletteCommand> commands;

  @override
  State<_CommandPaletteDialog> createState() => _CommandPaletteDialogState();
}

class _CommandPaletteDialogState extends State<_CommandPaletteDialog> {
  final TextEditingController _controller = TextEditingController();
  final FocusNode _focus = FocusNode();
  int _highlight = 0;

  List<PaletteCommand> get _filtered =>
      widget.commands.where((c) => c.matches(_controller.text)).toList();

  void _runAt(int index) {
    final items = _filtered;
    if (index < 0 || index >= items.length) return;
    Navigator.of(context).pop();
    items[index].run();
  }

  @override
  void dispose() {
    _controller.dispose();
    _focus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = FluentTheme.of(context);
    final fa = widget.fa;
    final items = _filtered;
    final highlight = items.isEmpty ? -1 : _highlight.clamp(0, items.length - 1);

    return ContentDialog(
      constraints: const BoxConstraints(maxWidth: 560, maxHeight: 520),
      content: CallbackShortcuts(
        bindings: {
          const SingleActivator(LogicalKeyboardKey.arrowDown): () {
            if (items.isNotEmpty) {
              setState(() => _highlight = (highlight + 1) % items.length);
            }
          },
          const SingleActivator(LogicalKeyboardKey.arrowUp): () {
            if (items.isNotEmpty) {
              setState(() =>
                  _highlight = (highlight - 1 + items.length) % items.length);
            }
          },
          const SingleActivator(LogicalKeyboardKey.enter): () =>
              _runAt(highlight),
          const SingleActivator(LogicalKeyboardKey.escape): () =>
              Navigator.of(context).pop(),
        },
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextBox(
              controller: _controller,
              focusNode: _focus,
              autofocus: true,
              placeholder: tr(
                  fa, 'دستور یا بخش را جست‌وجو کنید…', 'Search commands and sections…'),
              prefix: const Padding(
                padding: EdgeInsetsDirectional.only(start: 8),
                child: Icon(FluentIcons.search, size: 14),
              ),
              onChanged: (_) => setState(() => _highlight = 0),
              onSubmitted: (_) => _runAt(highlight),
            ),
            const SizedBox(height: 8),
            if (items.isEmpty)
              Padding(
                padding: const EdgeInsets.symmetric(vertical: 18),
                child: Text(
                  tr(fa, 'دستوری یافت نشد.', 'No matching command.'),
                  textAlign: TextAlign.center,
                  style: TextStyle(
                      color: theme.resources.textFillColorSecondary),
                ),
              )
            else
              Flexible(
                child: ListView.builder(
                  shrinkWrap: true,
                  itemCount: items.length,
                  itemBuilder: (context, i) {
                    final cmd = items[i];
                    final selected = i == highlight;
                    return MouseRegion(
                      onEnter: (_) => setState(() => _highlight = i),
                      child: GestureDetector(
                        onTap: () => _runAt(i),
                        child: Container(
                          padding: const EdgeInsets.symmetric(
                              horizontal: 10, vertical: 8),
                          decoration: BoxDecoration(
                            color: selected
                                ? theme.accentColor.withValues(alpha: 0.16)
                                : Colors.transparent,
                            borderRadius: BorderRadius.circular(6),
                          ),
                          child: Row(
                            children: [
                              Icon(cmd.icon, size: 16),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(cmd.title(fa),
                                        style: const TextStyle(
                                            fontWeight: FontWeight.w600)),
                                    Text(
                                      cmd.hint(fa),
                                      style: TextStyle(
                                        fontSize: 11,
                                        color: theme
                                            .resources.textFillColorSecondary,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              if (cmd.shortcut != null)
                                Text(
                                  cmd.shortcut!,
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontFamily: 'Consolas',
                                    color:
                                        theme.resources.textFillColorTertiary,
                                  ),
                                ),
                            ],
                          ),
                        ),
                      ),
                    );
                  },
                ),
              ),
            const SizedBox(height: 6),
            Text(
              tr(fa, '↑↓ انتخاب · Enter اجرا · Esc بستن',
                  '↑↓ select · Enter run · Esc close'),
              style: TextStyle(
                  fontSize: 11, color: theme.resources.textFillColorTertiary),
            ),
          ],
        ),
      ),
    );
  }
}

// ignore_for_file: deprecated_member_use
// Legacy window_manager API is used deliberately (see docs/FLUTTER_DESKTOP_COMPONENTS.md).
import 'package:fluent_ui/fluent_ui.dart';
import 'package:flutter/services.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';
import 'package:window_manager/window_manager.dart';

import '../app_state.dart';
import '../pages/assistant_page.dart';
import '../pages/dashboard_page.dart';
import '../pages/history_page.dart';
import '../pages/lab_page.dart';
import '../pages/materials_page.dart';
import '../pages/molecule_page.dart';
import '../pages/pubchem_page.dart';
import '../pages/reports_page.dart';
import '../pages/settings_page.dart';
import '../services/engine_bridge.dart';
import '../strings.dart';

/// Desktop application shell: borderless Fluent window frame (custom
/// TitleBar + native caption controls), collapsible NavigationPane and
/// keep-alive page bodies (IndexedStack) — no page is rebuilt on revisit.
class AppShell extends StatefulWidget {
  const AppShell({super.key, required this.bridge, required this.appState});
  final EngineBridge bridge;
  final AppState appState;

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  int _selected = 0;
  final Set<int> _visited = {0};
  final TextEditingController _jumpController = TextEditingController();
  final FocusNode _jumpFocus = FocusNode();
  String _engineStatus = '';

  List<PaneItem> get _items {
    final fa = widget.appState.fa;
    IconData iconAt(int i) => switch (i) {
          0 => FluentIcons.home,
          1 => FluentIcons.test_beaker,
          2 => FluentIcons.database,
          3 => LucideIcons.testTubes,
          4 => LucideIcons.atom,
          5 => FluentIcons.chat_bot,
          6 => FluentIcons.history,
          7 => FluentIcons.document,
          _ => FluentIcons.settings,
        };
    return [
      for (var i = 0; i < kSections.length; i++)
        PaneItem(
          key: ValueKey('section-$i'),
          icon: Icon(iconAt(i), size: 18),
          title: Text(kSections[i].get(fa)),
          body: const SizedBox.shrink(),
        ),
    ];
  }

  void _goTo(int index) {
    setState(() {
      _selected = index;
      _visited.add(index);
    });
  }

  List<Widget> _buildPages() {
    final fa = widget.appState.fa;
    final all = <Widget>[
      DashboardPage(bridge: widget.bridge, fa: fa, goTo: _goTo),
      LabPage(bridge: widget.bridge, fa: fa),
      PubChemPage(bridge: widget.bridge, fa: fa),
      MaterialsPage(bridge: widget.bridge, fa: fa),
      MoleculePage(bridge: widget.bridge, fa: fa),
      AssistantPage(
        bridge: widget.bridge,
        fa: fa,
        goToSettings: () => _goTo(kSettingsIndex),
        goToLab: () => _goTo(kLabIndex),
      ),
      HistoryPage(bridge: widget.bridge, fa: fa),
      ReportsPage(bridge: widget.bridge, fa: fa),
      SettingsPage(
        bridge: widget.bridge,
        appState: widget.appState,
        fa: fa,
      ),
    ];
    return [
      for (var i = 0; i < all.length; i++)
        _visited.contains(i)
            ? KeyedSubtree(key: ValueKey('page-$i'), child: all[i])
            : const SizedBox.shrink(),
    ];
  }

  void _jump(String query) {
    final q = query.trim();
    if (q.isEmpty) return;
    for (var i = 0; i < kSections.length; i++) {
      if (kSections[i].fa.contains(q) ||
          kSections[i].en.toLowerCase().contains(q.toLowerCase())) {
        _goTo(i);
        _jumpController.clear();
        return;
      }
    }
    // No match: keep focus in the box (desktop apps ignore dead searches).
    _jumpFocus.requestFocus();
    setState(() {});
  }

  Future<void> _bootEngine() async {
    try {
      await widget.bridge.start();
      final ping = await widget.bridge.call('ping');
      if (!mounted) return;
      setState(() {
        _engineStatus =
            'Engine ${ping['engine'] ?? ''} · v${ping['version'] ?? ''}';
      });
      // Re-apply persisted AI settings to this engine process.
      final ai = widget.appState.ai;
      if (ai.key.isNotEmpty || ai.url.isNotEmpty || ai.model.isNotEmpty) {
        try {
          await widget.bridge.call('settings.applyAi', {
            'ai_mode': ai.mode,
            'ai_url': ai.url,
            'ai_key': ai.key,
            'ai_model': ai.model,
          });
        } catch (_) {
          // Settings page can re-apply manually.
        }
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _engineStatus = tr(widget.appState.fa,
            'موتور در دسترس نیست — جزئیات در تنظیمات', 'Engine unavailable — see Settings');
      });
    }
  }

  @override
  void initState() {
    super.initState();
    _bootEngine();
  }

  @override
  void dispose() {
    _jumpController.dispose();
    _jumpFocus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = FluentTheme.of(context);
    final fa = widget.appState.fa;
    final dark = theme.brightness == Brightness.dark;
    final items = _items;

    return NavigationView(
      titleBar: TitleBar(
        icon: Container(
          width: 24,
          height: 24,
          decoration: BoxDecoration(
            color: theme.accentColor.normal,
            borderRadius: BorderRadius.circular(6),
          ),
          child: const Icon(LucideIcons.flaskConical, size: 14, color: Colors.white),
        ),
        title: const Text(
          'Smart Chemistry Lab',
          style: TextStyle(fontWeight: FontWeight.w600),
        ),
        content: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 320),
          child: Focus(
            focusNode: _jumpFocus,
            onKeyEvent: (node, event) {
              if (event is KeyDownEvent &&
                  event.logicalKey == LogicalKeyboardKey.enter) {
                _jump(_jumpController.text);
                return KeyEventResult.handled;
              }
              return KeyEventResult.ignored;
            },
            child: TextBox(
              controller: _jumpController,
              placeholder: tr(fa, 'پرش به بخش… (Enter)', 'Jump to section… (Enter)'),
              prefix: const Padding(
                padding: EdgeInsetsDirectional.only(start: 8),
                child: Icon(FluentIcons.search, size: 14),
              ),
              decoration: WidgetStatePropertyAll(
                BoxDecoration(
                  color: theme.resources.controlFillColorDefault,
                  borderRadius: BorderRadius.circular(6),
                  border: Border.all(color: theme.resources.controlStrokeColorDefault),
                ),
              ),
            ),
          ),
        ),
        endHeader: Row(
          children: [
            Tooltip(
              message: tr(fa, 'تغییر زبان', 'Switch language'),
              child: Button(
                onPressed: () => widget.appState.setFa(!fa),
                child: Text(fa ? 'EN' : 'fa'),
              ),
            ),
            const SizedBox(width: 4),
            Tooltip(
              message: tr(fa, 'حالت روشن/تیره', 'Toggle theme'),
              child: IconButton(
                icon: Icon(dark ? LucideIcons.sun : LucideIcons.moon, size: 16),
                onPressed: widget.appState.toggleDarkLight,
              ),
            ),
            const SizedBox(width: 8),
          ],
        ),
        captionControls: const _WindowCaptionButtons(),
        onDragStarted: () => windowManager.startDragging(),
      ),
      pane: NavigationPane(
        selected: _selected,
        onChanged: _goTo,
        displayMode: PaneDisplayMode.expanded,
        toggleable: true,
        indicator: const StickyNavigationIndicator(),
        header: Padding(
          padding: const EdgeInsetsDirectional.fromSTEB(14, 10, 14, 6),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                tr(fa, 'آزمایشگاه شیمی هوشمند', 'Intelligent Chemistry Lab'),
                style: TextStyle(
                  fontSize: 12,
                  color: theme.resources.textFillColorSecondary,
                ),
              ),
              if (_engineStatus.isNotEmpty) ...[
                const SizedBox(height: 2),
                Text(
                  _engineStatus,
                  style: TextStyle(
                    fontSize: 11,
                    color: theme.resources.textFillColorTertiary,
                  ),
                ),
              ],
            ],
          ),
        ),
        items: items,
      ),
      paneBodyBuilder: (item, body) {
        final pages = _buildPages();
        return IndexedStack(
          index: _selected.clamp(0, pages.length - 1),
          children: pages,
        );
      },
    );
  }
}

/// Native-style caption controls (minimize / maximize-restore / close)
/// drawn by the app next to the borderless Fluent title bar.
class _WindowCaptionButtons extends StatefulWidget {
  const _WindowCaptionButtons();

  @override
  State<_WindowCaptionButtons> createState() => _WindowCaptionButtonsState();
}

class _WindowCaptionButtonsState extends State<_WindowCaptionButtons>
    with WindowListener {
  bool _maximized = false;

  @override
  void initState() {
    super.initState();
    windowManager.addListener(this);
    _refresh();
  }

  Future<void> _refresh() async {
    final m = await windowManager.isMaximized();
    if (mounted) setState(() => _maximized = m);
  }

  @override
  void onWindowMaximize() => setState(() => _maximized = true);

  @override
  void onWindowUnmaximize() => setState(() => _maximized = false);

  @override
  void onWindowClose() {
    // setPreventClose(true) routes close requests here; destroy for real.
    windowManager.destroy();
  }

  @override
  void dispose() {
    windowManager.removeListener(this);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        IconButton(
          icon: const Icon(FluentIcons.chrome_minimize, size: 14),
          onPressed: () => windowManager.minimize(),
        ),
        IconButton(
          icon: Icon(
            _maximized
                ? FluentIcons.chrome_restore
                : FluentIcons.chrome_full_screen,
            size: 13,
          ),
          onPressed: () async {
            if (_maximized) {
              await windowManager.unmaximize();
            } else {
              await windowManager.maximize();
            }
            _refresh();
          },
        ),
        IconButton(
          icon: const Icon(FluentIcons.chrome_close, size: 14),
          onPressed: () => windowManager.close(),
        ),
      ],
    );
  }
}

import 'dart:async';

import 'package:fluent_ui/fluent_ui.dart';
import 'package:flutter/services.dart';
import 'package:lucide_icons_flutter/lucide_icons.dart';

import '../services/chat_store.dart';
import '../services/engine_bridge.dart';
import '../strings.dart';

final RegExp _actionsBlock = RegExp(r'```scl-actions[\s\S]*?```');

String _stripActions(String md) => md.replaceAll(_actionsBlock, '').trim();

/// AI Assistant — ChatGPT-desktop-style layout:
/// grouped sessions sidebar, centered 768px conversation column, pill
/// composer with + menu and circular send, disclaimer line.
/// Answers stream live from the Python engine (ai.ask with stream=true);
/// exact pH numbers always come from the internal science engine.
class AssistantPage extends StatefulWidget {
  const AssistantPage({
    super.key,
    required this.bridge,
    required this.fa,
    required this.goToSettings,
    required this.goToLab,
  });
  final EngineBridge bridge;
  final bool fa;
  final VoidCallback goToSettings;
  final VoidCallback goToLab;

  @override
  State<AssistantPage> createState() => _AssistantPageState();
}

class _AssistantPageState extends State<AssistantPage> {
  final ChatStore _store = ChatStore();
  final TextEditingController _input = TextEditingController();
  final TextEditingController _search = TextEditingController();
  final ScrollController _scroll = ScrollController();
  final FlyoutController _plusFlyout = FlyoutController();
  StreamSubscription<String>? _sub;
  bool _busy = false;
  bool _stick = true;
  String _liveText = '';
  String _contextLine = '';
  int _runId = 0;

  bool get fa => widget.fa;

  List<String> get _suggestions => [
        tr(fa, 'واکنش HCl و NaOH را با معادله موازنه‌شده توضیح بده',
            'Explain the HCl + NaOH reaction with a balanced equation'),
        tr(fa, 'نقطه هم‌ارزی در تیتراسیون یعنی چه و چطور از نمودار خوانده می‌شود؟',
            'What is the equivalence point and how do I read it from the curve?'),
        tr(fa, 'اگر غلظت اسید دو برابر شود، منحنی تیتراسیون چه تغییری می‌کند؟',
            'How does the curve change if acid concentration doubles?'),
        tr(fa, 'اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم pH چقدر می‌شود؟',
            'If I add 2 mL more base, what will the pH be?'),
      ];

  @override
  void initState() {
    super.initState();
    _store.load();
    _store.addListener(_onStoreChanged);
    _input.addListener(() => setState(() {}));
    _search.addListener(() => setState(() {}));
    _scroll.addListener(() {
      if (!_scroll.hasClients) return;
      _stick = _scroll.position.pixels > _scroll.position.maxScrollExtent - 160;
    });
    _loadContext();
  }

  void _onStoreChanged() {
    if (mounted) setState(() {});
    _scrollToBottom();
  }

  Future<void> _loadContext() async {
    try {
      final r = await widget.bridge.call('lab.state');
      final state = (r['state'] as Map?)?.cast<String, dynamic>() ?? const {};
      final ph = (state['ph'] as num?)?.toDouble();
      final added = (state['added_ml'] as num?)?.toDouble();
      if (!mounted) return;
      setState(() {
        _contextLine =
            '${state['acid_name'] ?? ''} · +${added?.toStringAsFixed(2) ?? '—'} mL · pH ${ph?.toStringAsFixed(3) ?? '—'}';
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _contextLine = tr(fa, 'کانتکست آزمایش در دسترس نیست',
            'Experiment context unavailable');
      });
    }
  }

  void _scrollToBottom() {
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (!_scroll.hasClients || !_stick) return;
      _scroll.animateTo(
        _scroll.position.maxScrollExtent,
        duration: const Duration(milliseconds: 140),
        curve: Curves.easeOut,
      );
    });
  }

  Future<void> _send(String raw) async {
    final text = raw.trim();
    if (text.isEmpty || _busy) return;
    await _store.load();
    var session = _store.activeSession;
    if (session == null) session = _store.newSession();
    final sid = session.id;
    _store.appendMessage(
      sid,
      ChatMessage(
        id: 'm-${DateTime.now().microsecondsSinceEpoch}',
        role: 'user',
        content: text,
        time: DateTime.now(),
      ),
    );
    final myRun = ++_runId;
    setState(() {
      _busy = true;
      _liveText = '';
    });
    _scrollToBottom();

    final stream = widget.bridge.askStream(text, activePage: 'assistant');
    _sub?.cancel();
    _sub = stream.deltas.listen((delta) {
      if (myRun != _runId || !mounted) return;
      setState(() => _liveText += delta);
      _scrollToBottom();
    });
    try {
      final result = await stream.result;
      if (myRun != _runId) return; // user pressed stop
      final md = (result['markdown'] as String?) ??
          (result['raw_text'] as String?) ??
          '';
      final errCode = result['error_code'] as String?;
      _store.appendMessage(
        sid,
        ChatMessage(
          id: 'm-${DateTime.now().microsecondsSinceEpoch}',
          role: 'assistant',
          content: md,
          time: DateTime.now(),
          error: result['ok'] != true,
          errorCode: errCode,
        ),
      );
    } catch (e) {
      if (myRun != _runId) return;
      _store.appendMessage(
        sid,
        ChatMessage(
          id: 'm-${DateTime.now().microsecondsSinceEpoch}',
          role: 'assistant',
          content: '**${tr(fa, 'خطا در ارتباط با دستیار:', 'Assistant connection error:')}** $e',
          time: DateTime.now(),
          error: true,
        ),
      );
    } finally {
      if (myRun == _runId && mounted) {
        setState(() {
          _busy = false;
          _liveText = '';
        });
      }
      _sub?.cancel();
      _scrollToBottom();
    }
  }

  void _stop() {
    _runId++;
    _sub?.cancel();
    if (mounted) {
      setState(() {
        _busy = false;
        _liveText = '';
      });
    }
  }

  Future<void> _copy(String content) async {
    await Clipboard.setData(ClipboardData(text: _stripActions(content)));
    if (!mounted) return;
    displayInfoBar(
      context,
      builder: (context, close) => InfoBar(
        title: Text(tr(fa, 'کپی شد', 'Copied')),
        severity: InfoBarSeverity.success,
        action: IconButton(
          icon: const Icon(FluentIcons.cancel, size: 12),
          onPressed: close,
        ),
      ),
    );
  }

  Future<void> _retry(ChatMessage failed) async {
    final session = _store.activeSession;
    if (session == null) return;
    final msgs = _store.messagesFor(session.id);
    String? question;
    for (var i = 0; i < msgs.length; i++) {
      if (msgs[i].id == failed.id && i > 0) question = msgs[i - 1].content;
    }
    _store.removeMessage(session.id, failed.id);
    if (question != null) await _send(question);
  }

  Future<void> _sessionDialog(ChatSession session) async {
    final renameController = TextEditingController(text: session.title);
    final action = await showDialog<String>(
      context: context,
      builder: (context) => ContentDialog(
        title: Text(tr(fa, 'گزینه‌های گفت‌وگو', 'Conversation options')),
        content: TextBox(
          controller: renameController,
          placeholder: tr(fa, 'نام گفت‌وگو', 'Conversation name'),
          autofocus: true,
        ),
        actions: [
          Button(
            child: Text(tr(fa, 'حذف', 'Delete')),
            onPressed: () => Navigator.pop(context, 'delete'),
          ),
          Button(
            child: Text(tr(fa, 'انصراف', 'Cancel')),
            onPressed: () => Navigator.pop(context),
          ),
          FilledButton(
            child: Text(tr(fa, 'ذخیره نام', 'Save name')),
            onPressed: () => Navigator.pop(context, 'rename'),
          ),
        ],
      ),
    );
    if (action == 'rename') {
      _store.rename(session.id, renameController.text.trim());
    } else if (action == 'delete') {
      _store.deleteSession(session.id);
      try {
        await widget.bridge.call('ai.deleteSession', {'session_id': session.id});
      } catch (_) {}
    }
    renameController.dispose();
  }

  String _groupOf(ChatSession s) {
    final now = DateTime.now();
    final day = DateTime(now.year, now.month, now.day);
    final createdDay = DateTime(s.createdAt.year, s.createdAt.month, s.createdAt.day);
    final diff = day.difference(createdDay).inDays;
    if (diff <= 0) return 'today';
    if (diff == 1) return 'yesterday';
    if (diff <= 7) return 'week';
    return 'older';
  }

  Widget _sessionSidebar(FluentThemeData theme) {
    final query = _search.text.trim();
    final visible = _store.sessions
        .where((s) => query.isEmpty || s.title.contains(query))
        .toList();
    const groupOrder = ['today', 'yesterday', 'week', 'older'];
    String groupLabel(String g) => switch (g) {
          'today' => tr(fa, 'امروز', 'Today'),
          'yesterday' => tr(fa, 'دیروز', 'Yesterday'),
          'week' => tr(fa, '۷ روز گذشته', 'Previous 7 days'),
          _ => tr(fa, 'قدیمی‌تر', 'Older'),
        };

    return Container(
      width: 288,
      decoration: BoxDecoration(
        color: theme.resources.layerFillColorDefault,
        border: BorderDirectional(
          end: BorderSide(color: theme.resources.dividerStrokeColorDefault),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(12, 12, 12, 8),
            child: FilledButton(
              onPressed: () => _store.newSession(),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(FluentIcons.add, size: 14),
                  const SizedBox(width: 8),
                  Text(tr(fa, 'گفت‌وگوی جدید', 'New chat')),
                ],
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12),
            child: TextBox(
              controller: _search,
              placeholder: tr(fa, 'جست‌وجوی گفت‌وگوها', 'Search chats'),
              prefix: const Padding(
                padding: EdgeInsetsDirectional.only(start: 8),
                child: Icon(FluentIcons.search, size: 14),
              ),
            ),
          ),
          const SizedBox(height: 8),
          Expanded(
            child: visible.isEmpty
                ? Center(
                    child: Text(
                      tr(fa, 'گفت‌وگویی نیست', 'No conversations'),
                      style: TextStyle(color: theme.resources.textFillColorTertiary),
                    ),
                  )
                : ListView(
                    padding: const EdgeInsets.symmetric(horizontal: 8),
                    children: [
                      for (final g in groupOrder)
                        ...[
                          if (visible.any((s) => _groupOf(s) == g))
                            Padding(
                              padding: const EdgeInsets.fromLTRB(8, 10, 8, 4),
                              child: Text(
                                groupLabel(g),
                                style: TextStyle(
                                  fontSize: 12,
                                  fontWeight: FontWeight.w600,
                                  color: theme.resources.textFillColorTertiary,
                                ),
                              ),
                            ),
                          for (final s in visible.where((s) => _groupOf(s) == g))
                            _sessionTile(theme, s),
                        ],
                    ],
                  ),
          ),
          Padding(
            padding: const EdgeInsets.all(12),
            child: Text(
              tr(fa, 'کانتکست آزمایش فعلی به‌صورت خودکار برای دستیار ارسال می‌شود.',
                  'The current experiment context is sent automatically.'),
              style: TextStyle(
                fontSize: 11.5,
                color: theme.resources.textFillColorTertiary,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _sessionTile(FluentThemeData theme, ChatSession s) {
    final active = _store.activeSessionId == s.id;
    final count = _store.messagesFor(s.id).length;
    return Padding(
      padding: const EdgeInsets.only(bottom: 2),
      child: Row(
        children: [
          Expanded(
            child: GestureDetector(
              onTap: () => _store.select(s.id),
              child: Container(
                padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                decoration: BoxDecoration(
                  color: active
                      ? theme.resources.subtleFillColorSecondary
                      : Colors.transparent,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      s.title.isEmpty
                          ? tr(fa, 'گفت‌وگوی جدید', 'New chat')
                          : s.title,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 13.5,
                        color: active
                            ? theme.resources.textFillColorPrimary
                            : theme.resources.textFillColorSecondary,
                        fontWeight: active ? FontWeight.w600 : FontWeight.normal,
                      ),
                    ),
                    Text(
                      '$count ${tr(fa, 'پیام', 'messages')}',
                      style: TextStyle(
                        fontSize: 11,
                        color: theme.resources.textFillColorTertiary,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
          IconButton(
            icon: const Icon(FluentIcons.more, size: 15),
            onPressed: () => _sessionDialog(s),
          ),
        ],
      ),
    );
  }

  Widget _assistantAvatar(FluentThemeData theme) {
    return Container(
      width: 28,
      height: 28,
      decoration: BoxDecoration(
        color: theme.resources.controlFillColorDefault,
        shape: BoxShape.circle,
        border: Border.all(color: theme.resources.controlStrokeColorDefault),
      ),
      child: Icon(
        FluentIcons.chat_bot,
        size: 15,
        color: theme.resources.textFillColorSecondary,
      ),
    );
  }

  Widget _messageRow(FluentThemeData theme, ChatMessage m) {
    if (m.role == 'user') {
      return Align(
        alignment: AlignmentDirectional.centerEnd,
        child: Container(
          constraints: const BoxConstraints(maxWidth: 560),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
          decoration: BoxDecoration(
            color: theme.resources.cardBackgroundFillColorDefault,
            border: Border.all(color: theme.resources.controlStrokeColorDefault),
            borderRadius: BorderRadius.circular(18),
          ),
          child: Text(
            m.content,
            style: const TextStyle(height: 1.5),
          ),
        ),
      );
    }
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _assistantAvatar(theme),
        const SizedBox(width: 10),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                _stripActions(m.content),
                style: const TextStyle(height: 1.6, fontSize: 14.5),
              ),
              if (m.errorCode == 'RATE_LIMITED')
                Padding(
                  padding: const EdgeInsets.only(top: 6),
                  child: Text(
                    tr(fa, 'سقف پیام مهمان پر شده؛ چند دقیقه دیگر تلاش کنید.',
                        'Guest limit reached; try again in a few minutes.'),
                    style: TextStyle(color: theme.resources.systemFillColorCritical),
                  ),
                ),
              Row(
                children: [
                  IconButton(
                    icon: const Icon(FluentIcons.copy, size: 14),
                    onPressed: () => _copy(m.content),
                  ),
                  if (m.error)
                    Row(
                      children: [
                        const SizedBox(width: 4),
                        IconButton(
                          icon: const Icon(FluentIcons.refresh, size: 14),
                          onPressed: () => _retry(m),
                        ),
                        const SizedBox(width: 6),
                        Text(
                          tr(fa, 'تلاش دوباره', 'Retry'),
                          style: TextStyle(
                            fontSize: 12,
                            color: theme.resources.textFillColorSecondary,
                          ),
                        ),
                      ],
                    ),
                ],
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _streamingRow(FluentThemeData theme) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _assistantAvatar(theme),
        const SizedBox(width: 10),
        Expanded(
          child: _liveText.trim().isEmpty
              ? Row(
                  children: [
                    const ProgressRing(strokeWidth: 2),
                    const SizedBox(width: 10),
                    Text(
                      tr(fa, 'در حال تهیه پاسخ…', 'Preparing response…'),
                      style: TextStyle(color: theme.resources.textFillColorSecondary),
                    ),
                  ],
                )
              : Text(
                  _stripActions(_liveText),
                  style: const TextStyle(height: 1.6, fontSize: 14.5),
                ),
        ),
      ],
    );
  }

  Widget _emptyState(FluentThemeData theme) {
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 560),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              tr(fa, 'امروز چه آزمایشی انجام می‌دهیم؟',
                  'What experiment are we running today?'),
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w600),
            ),
            const SizedBox(height: 10),
            Text(
              tr(fa,
                  'دستیار با توجه به اسید، باز، حجم و pH فعلی آزمایش پاسخ می‌دهد؛ اعداد دقیق همیشه از موتور شیمی داخلی می‌آیند.',
                  'The assistant answers using the current acid, base, volume and pH; exact numbers always come from the internal chemistry engine.'),
              textAlign: TextAlign.center,
              style: TextStyle(color: theme.resources.textFillColorSecondary),
            ),
            const SizedBox(height: 18),
            Wrap(
              alignment: WrapAlignment.center,
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final s in _suggestions)
                  ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 480),
                    child: Button(
                      onPressed: () => _send(s),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(LucideIcons.flaskConical, size: 14),
                          const SizedBox(width: 6),
                          Flexible(
                            child: Text(
                              s,
                              maxLines: 2,
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }

  @override
  void dispose() {
    _sub?.cancel();
    _store.removeListener(_onStoreChanged);
    _input.dispose();
    _search.dispose();
    _scroll.dispose();
    _plusFlyout.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = FluentTheme.of(context);
    final active = _store.activeSession;
    final msgs = active == null ? const <ChatMessage>[] : _store.messagesFor(active.id);
    final hasText = _input.text.trim().isNotEmpty;

    return Row(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        _sessionSidebar(theme),
        Expanded(
          child: Column(
            children: [
              Padding(
                padding: const EdgeInsetsDirectional.fromSTEB(16, 10, 8, 10),
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            active?.title.isNotEmpty == true
                                ? active!.title
                                : tr(fa, 'گفت‌وگو', 'Conversation'),
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          Text(
                            _contextLine,
                            style: TextStyle(
                              fontSize: 12,
                              color: theme.resources.textFillColorSecondary,
                            ),
                          ),
                        ],
                      ),
                    ),
                    Tooltip(
                      message: tr(fa, 'به‌روزرسانی کانتکست', 'Refresh context'),
                      child: IconButton(
                        icon: const Icon(FluentIcons.refresh, size: 15),
                        onPressed: _loadContext,
                      ),
                    ),
                    Tooltip(
                      message: tr(fa, 'باز کردن آزمایشگاه مجازی', 'Open Virtual Lab'),
                      child: IconButton(
                        icon: const Icon(FluentIcons.test_beaker, size: 15),
                        onPressed: widget.goToLab,
                      ),
                    ),
                    Tooltip(
                      message: tr(fa, 'تنظیمات مدل هوش مصنوعی', 'AI model settings'),
                      child: IconButton(
                        icon: const Icon(FluentIcons.settings, size: 15),
                        onPressed: widget.goToSettings,
                      ),
                    ),
                  ],
                ),
              ),
              Divider(
                style: DividerThemeData(
                  decoration: BoxDecoration(
                    border: Border(
                      bottom: BorderSide(
                        color: theme.resources.dividerStrokeColorDefault,
                      ),
                    ),
                  ),
                ),
              ),
              Expanded(
                child: !_store.ready
                    ? const Center(child: ProgressRing())
                    : msgs.isEmpty && !_busy
                    ? _emptyState(theme)
                    : ListView.builder(
                        controller: _scroll,
                        padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 16),
                        itemCount: msgs.length + (_busy ? 1 : 0),
                        itemBuilder: (context, i) {
                          if (i < msgs.length) {
                            return Padding(
                              padding: const EdgeInsets.only(bottom: 22),
                              child: Center(
                                child: ConstrainedBox(
                                  constraints: const BoxConstraints(maxWidth: 768),
                                  child: _messageRow(theme, msgs[i]),
                                ),
                              ),
                            );
                          }
                          return Padding(
                            padding: const EdgeInsets.only(bottom: 22),
                            child: Center(
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 768),
                                child: _streamingRow(theme),
                              ),
                            ),
                          );
                        },
                      ),
              ),
              // Composer (ChatGPT-style pill card, message-column width).
              Center(
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 768),
                  child: Padding(
                    padding: const EdgeInsetsDirectional.fromSTEB(16, 6, 16, 4),
                    child: Container(
                      decoration: BoxDecoration(
                        color: theme.resources.cardBackgroundFillColorDefault,
                        borderRadius: BorderRadius.circular(24),
                        border: Border.all(
                          color: theme.resources.controlStrokeColorDefault,
                        ),
                        boxShadow: [
                          BoxShadow(
                            color: Colors.black.withValues(alpha: 0.08),
                            blurRadius: 18,
                            offset: const Offset(0, 6),
                          ),
                        ],
                      ),
                      padding: const EdgeInsetsDirectional.fromSTEB(10, 6, 10, 8),
                      child: Column(
                        children: [
                          Focus(
                            onKeyEvent: (node, event) {
                              if (event is KeyDownEvent &&
                                  event.logicalKey == LogicalKeyboardKey.enter &&
                                  !HardwareKeyboard.instance.isShiftPressed) {
                                if (hasText && !_busy) {
                                  final text = _input.text;
                                  _input.clear();
                                  _send(text);
                                }
                                return KeyEventResult.handled;
                              }
                              return KeyEventResult.ignored;
                            },
                            child: TextBox(
                              controller: _input,
                              placeholder: fa
                                  ? 'سؤال شیمی خود را بنویسید…'
                                  : 'Ask a chemistry question…',
                              maxLines: 6,
                              decoration: const WidgetStatePropertyAll(
                                BoxDecoration(
                                  color: Color(0x00000000),
                                  border: Border.fromBorderSide(BorderSide.none),
                                ),
                              ),
                            ),
                          ),
                          Row(
                            children: [
                              FlyoutTarget(
                                controller: _plusFlyout,
                                child: Tooltip(
                                  message: tr(fa, 'پرسش‌های آماده', 'Quick prompts'),
                                  child: IconButton(
                                    icon: const Icon(FluentIcons.add, size: 17),
                                    onPressed: () => _plusFlyout.showFlyout<MenuFlyout>(
                                      builder: (context) => MenuFlyout(
                                        items: [
                                          for (final prompt in [
                                            tr(
                                              fa,
                                              'تحلیل منحنی فعلی آزمایش',
                                              'Analyze current experiment curve',
                                            ),
                                            tr(fa, 'چرا pH این مقدار است؟',
                                                'Why is the pH this value?'),
                                            tr(
                                              fa,
                                              'اگر ۲ میلی‌لیتر باز بیشتر اضافه کنم؟',
                                              'If I add 2 mL more base?',
                                            ),
                                          ])
                                            MenuFlyoutItem(
                                              text: Text(prompt),
                                              leading: const Icon(
                                                LucideIcons.flaskConical,
                                                size: 15,
                                              ),
                                              onPressed: () => _send(prompt),
                                            ),
                                        ],
                                      ),
                                    ),
                                  ),
                                ),
                              ),
                              const Spacer(),
                              if (_busy)
                                Tooltip(
                                  message: tr(fa, 'توقف', 'Stop'),
                                  child: GestureDetector(
                                    onTap: _stop,
                                    child: Container(
                                      width: 34,
                                      height: 34,
                                      decoration: BoxDecoration(
                                        color: theme.accentColor.normal,
                                        shape: BoxShape.circle,
                                      ),
                                      child: const Icon(
                                        LucideIcons.square,
                                        size: 13,
                                        color: Colors.white,
                                      ),
                                    ),
                                  ),
                                )
                              else
                                Tooltip(
                                  message: tr(fa, 'ارسال', 'Send'),
                                  child: GestureDetector(
                                    onTap: hasText
                                        ? () {
                                            final text = _input.text;
                                            _input.clear();
                                            _send(text);
                                          }
                                        : null,
                                    child: Container(
                                      width: 34,
                                      height: 34,
                                      decoration: BoxDecoration(
                                        color: hasText
                                            ? theme.accentColor.normal
                                            : theme.resources
                                                .controlFillColorDisabled,
                                        shape: BoxShape.circle,
                                      ),
                                      child: Icon(
                                        LucideIcons.arrowUp,
                                        size: 17,
                                        color: hasText
                                            ? Colors.white
                                            : theme.resources
                                                .textFillColorDisabled,
                                      ),
                                    ),
                                  ),
                                ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
              Padding(
                padding: const EdgeInsetsDirectional.fromSTEB(16, 2, 16, 10),
                child: Text(
                  tr(
                    fa,
                    'Smart Chemistry Lab ممکن است اشتباه کند؛ اعداد دقیق pH همیشه از موتور علمی داخلی می‌آیند.',
                    'Smart Chemistry Lab can make mistakes; exact pH values always come from the internal science engine.',
                  ),
                  textAlign: TextAlign.center,
                  style: TextStyle(
                    fontSize: 11,
                    color: theme.resources.textFillColorTertiary,
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

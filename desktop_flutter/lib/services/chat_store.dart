import 'dart:convert';
import 'dart:io';

import 'package:fluent_ui/fluent_ui.dart';

import 'app_data.dart';

class ChatSession {
  ChatSession({required this.id, required this.title, required this.createdAt});
  final String id;
  String title;
  final DateTime createdAt;

  Map<String, dynamic> toJson() => {
        'id': id,
        'title': title,
        'createdAt': createdAt.toIso8601String(),
      };

  factory ChatSession.fromJson(Map<String, dynamic> j) => ChatSession(
        id: j['id'] as String,
        title: (j['title'] as String?) ?? '',
        createdAt: DateTime.tryParse((j['createdAt'] as String?) ?? '') ??
            DateTime.now(),
      );
}

class ChatMessage {
  ChatMessage({
    required this.id,
    required this.role,
    required this.content,
    required this.time,
    this.error = false,
    this.errorCode,
  });
  final String id;
  final String role; // 'user' | 'assistant'
  final String content;
  final DateTime time;
  bool error;
  String? errorCode;

  Map<String, dynamic> toJson() => {
        'id': id,
        'role': role,
        'content': content,
        'time': time.toIso8601String(),
        'error': error,
        'errorCode': errorCode,
      };

  factory ChatMessage.fromJson(Map<String, dynamic> j) => ChatMessage(
        id: j['id'] as String,
        role: (j['role'] as String?) ?? 'assistant',
        content: (j['content'] as String?) ?? '',
        time: DateTime.tryParse((j['time'] as String?) ?? '') ?? DateTime.now(),
        error: j['error'] as bool? ?? false,
        errorCode: j['errorCode'] as String?,
      );
}

/// Chat sessions/messages persisted as JSON in the app-data directory
/// (mirrors the React build's localStorage chats semantically).
class ChatStore extends ChangeNotifier {
  List<ChatSession> sessions = [];
  final Map<String, List<ChatMessage>> messages = {};
  String? activeSessionId;
  bool _loaded = false;
  bool ready = false;

  ChatSession? get activeSession {
    for (final s in sessions) {
      if (s.id == activeSessionId) return s;
    }
    return sessions.isEmpty ? null : sessions.first;
  }

  List<ChatMessage> messagesFor(String sessionId) =>
      messages[sessionId] ?? const [];

  File get _file => File('${appDataDir().path}/assistant_chats.json');

  Future<void> load() async => loadSync();

  /// Synchronous read: the store file is a small JSON document, and a
  /// sync load makes the assistant ready on the first frame (also keeps
  /// widget/golden tests deterministic under the fake-async clock).
  void loadSync() {
    if (_loaded) return;
    _loaded = true;
    try {
      if (_file.existsSync()) {
        final j = jsonDecode(_file.readAsStringSync()) as Map<String, dynamic>;
        final list = (j['sessions'] as List?) ?? const [];
        sessions = [
          for (final e in list)
            if (e is Map<String, dynamic>) ChatSession.fromJson(e),
        ];
        sessions.sort((a, b) => b.createdAt.compareTo(a.createdAt));
        final msgs = j['messages'];
        if (msgs is Map<String, dynamic>) {
          msgs.forEach((sid, v) {
            if (v is List) {
              messages[sid] = [
                for (final e in v)
                  if (e is Map<String, dynamic>) ChatMessage.fromJson(e),
              ];
            }
          });
        }
        final active = j['activeSessionId'] as String?;
        if (active != null && sessions.any((s) => s.id == active)) {
          activeSessionId = active;
        }
      }
    } catch (_) {
      // Corrupt store must never block the assistant page.
    }
    activeSessionId ??= sessions.isEmpty ? null : sessions.first.id;
    ready = true;
    notifyListeners();
  }

  Future<void> save() async {
    try {
      await _file.writeAsString(jsonEncode({
        'sessions': [for (final s in sessions) s.toJson()],
        'messages': {
          for (final e in messages.entries) e.key: [for (final m in e.value) m.toJson()],
        },
        'activeSessionId': activeSessionId,
      }));
    } catch (_) {
      // Best-effort persistence.
    }
  }

  ChatSession newSession() {
    final s = ChatSession(
      id: 's-${DateTime.now().microsecondsSinceEpoch}',
      title: '',
      createdAt: DateTime.now(),
    );
    sessions.insert(0, s);
    messages[s.id] = [];
    activeSessionId = s.id;
    notifyListeners();
    save();
    return s;
  }

  void select(String id) {
    activeSessionId = id;
    notifyListeners();
    save();
  }

  void rename(String id, String title) {
    for (final s in sessions) {
      if (s.id == id) s.title = title;
    }
    notifyListeners();
    save();
  }

  void deleteSession(String id) {
    sessions.removeWhere((s) => s.id == id);
    messages.remove(id);
    if (activeSessionId == id) {
      activeSessionId = sessions.isEmpty ? null : sessions.first.id;
    }
    notifyListeners();
    save();
  }

  void appendMessage(String sessionId, ChatMessage message) {
    messages.putIfAbsent(sessionId, () => []).add(message);
    final session = sessions.where((s) => s.id == sessionId).firstOrNull;
    if (session != null && session.title.isEmpty && message.role == 'user') {
      final text = message.content.trim();
      session.title = text.length > 42 ? '${text.substring(0, 42)}…' : text;
    }
    notifyListeners();
    save();
  }

  void removeMessage(String sessionId, String messageId) {
    messages[sessionId]?.removeWhere((m) => m.id == messageId);
    notifyListeners();
    save();
  }
}

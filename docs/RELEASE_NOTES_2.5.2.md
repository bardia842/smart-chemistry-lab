# Smart Chemistry Lab v2.5.2 — Release Notes

2.5.2 is the desktop-experience release: it merges the 2.5.0 agent upgrade
and the 2.5.1 bug sweep into one stable build, and makes the app feel and
behave like a real desktop program instead of a web page in a window.

## Desktop shell

- **Collapsible sidebar** — shrink to an icon rail (button or `Ctrl+B`);
  your choice is remembered.
- **Status bar** — always-visible engine version, live lab pH and added
  volume, current section.
- **Keyboard-first** — `Ctrl+K` command palette (↑/↓ + Enter), `Ctrl+1…9`
  jump between sections, `Ctrl+,` opens Settings.
- **Right-click menu** on assistant messages: copy message, or copy without
  internal action blocks.

## Speed & stability

- Lab, Molecule Viewer and AI Assistant now **keep their state** when you
  switch sections — no more rebuilding the 3D scene or losing your chat
  scroll position on every navigation, and hidden 3D views stop rendering.
- Engine startup no longer loads the HTTP stack until it's actually needed.
- Heavy sections pre-load during idle time, so first visits are instant.

## Design cleanup (Unslop pass)

- Removed decorative gradients/glows from molecule cards, property strips
  and toggles — flat, native-looking surfaces in both light and dark mode.
  (The pH color scale and lab grid texture stay: they carry information.)

## Carried over from 2.5.0 / 2.5.1

- AI agent tools: pH prediction, titrant addition, experiment setup,
  report export, page navigation cards — all answers' exact pH values come
  from the internal science engine.
- No more duplicate history entries; light theme fixed; chat tables and
  code blocks tidy; streaming answers with live actions.

## Upgrade notes

- No database migration: existing experiments, history and AI settings are
  preserved as-is.

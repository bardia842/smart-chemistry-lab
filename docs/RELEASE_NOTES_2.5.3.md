# Smart Chemistry Lab v2.5.3 — scroll fixes

- Assistant: chat panel now fills the available height and the composer stays
  pinned at the bottom; only the message list scrolls internally.
- Fixed a global scroll lock: after visiting the assistant once, other pages
  could no longer scroll (kept-alive page matched the chat lock rule).
- Removed forced minimum heights (620px/420px) that overflowed short windows
  and hid the composer below the fold.
- Session titles in the conversation list now clip with an ellipsis inside
  the row instead of running to the edge.
- Sidebar navigation list can shrink/scroll on short windows; internal
  scrollers no longer chain wheel scrolling to the page.

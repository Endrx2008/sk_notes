# sk_notes

Notes and knowledge base for [Skorpion OS](https://github.com/Endrx2008/skorpion_os): a folder of Markdown files on your computer,
linked notes, graph, canvas, database views, community plugins, and **SKAI**, the local AI
of Skorpion OS, all offline. *Italiano: [README.it.md](README.it.md).*

- **Your files, your computer.** A vault is a normal folder of `.md` files. No account, no
  telemetry. The network is used only for the local SKAI service and for what you ask: Git sync, and the community directories of plugins, themes and templates. sk_notes for Android also asks GitHub, at start, whether a newer release exists (one anonymous request to the public API), and downloads spell-check dictionaries only when you choose a language.
- **Familiar.** If you used another Markdown knowledge-base app, panels, menus and shortcuts
  are where you expect them; an existing vault opens as it is, and a wizard offers to import
  its settings (read-only: the original files are never changed).
- **Light.** Python 3 + Qt; search answers in under 100 ms on 10,000 notes.

sk_notes is not affiliated with Obsidian or Dynalist Inc. License: see [below](#license).

## Features

| Area | What you get |
|---|---|
| Vault | open/create/switch vaults, file explorer with sorting, drag & drop, several files at once (Ctrl/Shift+click: rename one after the other, move, delete), rename (links are updated automatically), system trash or `.trash`, a trash of the vault (menu of the settings wheel: what was deleted in the last three months, put back or deleted for good; older files go by themselves), file recovery and version history |
| Editor | Live Preview and Source mode, Reading view, syntax highlighting, tasks, tables, code blocks, math (KaTeX), callouts, footnotes, highlights, comments, multiple cursors, folding, find & replace in the note (magnifier at the top of the note, Ctrl+F / Ctrl+H; count of matches, flags *Whole word* and *Match case*), slash commands, text colour (kept as `<span style="color:…">` in the Markdown, read by any app) |
| Links | `[[wikilinks]]` with autocomplete, aliases, heading and block links, embeds of notes, sections, images, audio, video and PDF, backlinks and unlinked mentions, outgoing links, page preview |
| Reminders | a line flagged with a date and a time (`- [ ] study chapter 3 (@2026-11-28 15:00)`, the Obsidian *Reminder* form) calls you at that time (a desktop notification while sk_notes is open; on Android a phone notification also with the app closed); the clock button sets one, *To do* on Home (with the views) lists them all (late, today, later), ticking the task ends it |
| Search | full-text index with `file:`, `path:`, `tag:`, `line:()`, `section:()`, `task-todo:`, `[property:value]`, `OR`, `-`, regex…; the Search tab (magnifier) has the flag *Whole word*; the file list in the main area (Android's list view) searches the file names |
| Home | an empty tab is Home, as in sk_notes for Android: the logo with the name of the open vault, recent notes in one row, create (note, with a calendar button for today's note; canvas, and a smaller bar for a note from a template), view (graph, database of the vault, which is only a view and makes no file; the file list is always in the left sidebar); every tile is a command with a shortcut (Settings → Hotkeys) shown on the tile (note Ctrl+N, canvas Ctrl+C when there is nothing to copy); arrows and Enter work on Home. The left ribbon hides while only Home is on screen. The "+" of the tabs shows two bubbles (note, canvas) to click, or press and pull towards one |
| Panes | the "new pane on the right" button in every pane's header (or Ctrl+Alt+D) adds a pane at the right edge, all the same width, with the last note used that is not on screen (or Home). Panes move like windows inside the window, never pulled out: drag a tab by its name and let go on the half of a pane where it should go (left, right, top, bottom), in its middle to join its tabs, on a tab bar to sit among those tabs; drag the empty part of a tab bar to move the whole pane; Escape cancels. A file of the list dropped on an edge of a pane opens beside. Closing the last note of a pane closes the pane and the others share its room |
| Navigation | quick switcher, command palette, nested tags, outline, bookmarks, tabs, split panes, saved layouts, pop-out windows |
| Graph | global and local graph, filters, color groups, forces; the dots stay where they were when the graph opens again; right click (on a phone a long press) chooses dots and shows a pencil: colour and size for all of them (both remembered; a theme never changes a colour the user picked), or move their notes to the trash; a long press (right click) on an empty spot makes a new note or canvas there; canvases are squares with an arrow to each note put on them (setting *Canvases*, on by default); optional: notes moved by themselves into folders like a tree under their mother notes (Settings → Files and links) |
| Canvas | `.canvas` files (open JSON Canvas format): cards, notes, media, groups, connections (colour, label, direction, remove all arrows of a card), rename by the title, picture of the whole board (JPG), drawings by hand with text and shapes (circle, square/rectangle, triangle, heart) moved, stretched and turned with the fingers like the stickers of a phone's stories (a card that is an SVG file of the vault, drawn again with a double tap); the six card colours are fixed values, the same in every theme |
| Properties | typed property editor and **Bases** (`.base`): table, cards, list and board views with filters and formulas |
| Organisation | templates, daily notes, unique notes, note composer (merge/extract), word count |
| Export & import | PDF export; import from Markdown folders, Evernote, Notion, Bear/TextBundle, Logseq, Roam, Google Keep, HTML, CSV |
| Sync & publish (optional) | sync with **GitHub, GitLab or any Git server** with a name and a token: commit, pull and push by themselves, merges without conflict markers (the other version is kept beside the note); the same vault opens in sk_notes for Android, Obsidian with its Git plugin, Foam or Tolaria. Git by hand and Syncthing status; static website generated locally |
| Encryption (optional) | a whole vault as one encrypted file (`.skvault`, AES-256-GCM, password + recovery code), made new or from an existing vault and back; locks by itself after the time chosen; the same file opens in sk_notes for Android |
| Plugins & themes | native sk_notes API with explicit permissions, and a compatibility layer for community plugins ([compatibility table](docs/compatibility.md)); the public directories of community plugins, themes and note templates browsed and installed in one click; the Anna.g_3 theme included |
| SKAI | questions about the open note or the whole vault (local embedding index), summaries, tag and link suggestions, proofreading and rewriting: streamed, cancellable, and never applied without your confirmation (diff first). On the PC, SKAI's scorpion lives in a small house on the graph: it walks to the notes SKAI reads (with a beam), edits, creates or links, and sleeps when there is nothing to do; in SKAI_ Memory it shows what every SKAI app does with the memory |
| Languages | English, Italiano, Español, Français, Deutsch, Português, Русский, 简体中文, 日本語 |

## SKAI_ Memory

The package also installs SKAI's shared Markdown memory (`/var/lib/skai/SKAI_ Memory`, see `skai_memory/README.md`): every SKAI app and plugin identifies itself through the `skai_memory` library, keeps its own notes under `plugins/<app>/` and can read all the others. Every person's account is put in the group `skai`, the ones there at install time and every account created later (`skai-memory-users`, run at boot and whenever an account is created), so the SKAI apps of every user can write; a new group counts from the next login. `skai-memory check` in a terminal says whether this user's apps can write and, if not, what to do.

On the PC, sk_notes opens SKAI_ Memory as a window on the memory, not as a notebook: the graph in the middle, the files on the left and SKAI on the right, who reads and changes the memory when asked in plain words (each change is shown first; no sudo password). No Home, no tools for taking notes, no panes or windows, no settings: the look of the interface is the same in every vault of the computer. Git only uploads the memory; the version history stays.

## Android

<p align="center">
  <img src="docs/screenshots/en/1_home.png" width="19%" alt="Home">
  <img src="docs/screenshots/en/2_note.png" width="19%" alt="A note with things to do, a table and links">
  <img src="docs/screenshots/en/3_graph.png" width="19%" alt="The graph, coloured by folder">
  <img src="docs/screenshots/en/4_canvas.png" width="19%" alt="A canvas">
  <img src="docs/screenshots/en/5_reminders.png" width="19%" alt="Things to do, with reminders">
</p>

`android/` holds sk_notes for Android 8.0 or newer: the same workspace as on the PC in an APK, with
Git sync and encrypted vaults that open on both, a spell checker whose languages are downloaded only
when chosen, and a notice when a newer release is on GitHub. Phones and tablets have the same layout
(the phone's). Reminders ring as phone notifications; home-screen widgets: things to do, one note
(a shopping list…), the graph. Build, signing, tests and what a phone
does its own way: [android/README.md](android/README.md).

```sh
npm ci && sh android/build.sh   # → android/dist/sk_notes-1.6.0.apk
```

## Install

### Skorpion OS / Debian

```sh
sudo apt install ./sk-notes_1.6.0_all.deb      # package built by tools/build_deb.sh
sk-notes
```

### Android

From the [F-Droid repository of Skorpion OS](https://endrx2008.github.io/skorpion_os-repo/) (the page has the QR code): in F-Droid,
Settings → Repositories → **+**, add this address, then look for `sk_notes`:

```
https://endrx2008.github.io/skorpion_os-repo/repo?fingerprint=5B6D946D0ED29DE698F3C7FE6555FDE3E43C8963C0BC2592013255E9284DE410
```

Or download the APK from the [latest release](https://github.com/Endrx2008/sk_notes/releases/latest).
It is the same file, so either way the next updates install over it.

### From source

```sh
sh install-deps-apt.sh          # Python 3, PyQt6, Qt WebEngine, PyYAML, NumPy
npm ci && npm run build         # builds sk_notes/web/dist (Node.js needed only to build)
python3 main.py                 # or: python3 main.py --vault ~/Notes
```

### Arch / Skorpion OS Mantis

```sh
sh tools/build_tarball.sh       # dist/sk_notes-1.6.0.tar.gz + dist/PKGBUILD (with checksum)
cd dist && makepkg -si
```

### Building the packages

`sh tools/build_deb.sh` builds `dist/sk-notes_<version>_all.deb`; `sh tools/build_tarball.sh`
builds the Arch source tarball and PKGBUILD. Both include the built web front-end, so end users
never need Node.js.

## Updates

On the PC sk_notes comes as a package (.deb or Arch, see above). A copy that comes with Skorpion OS may
not be the latest version: the updates reach Skorpion OS with its next version, and you can also install
the newest package from the [latest release](https://github.com/Endrx2008/sk_notes/releases/latest)
yourself at any time. The Android app updates itself: at every start it checks whether a newer release
is on GitHub and offers to install it.

## Links (`sknotes://`)

The packages register sk_notes for `sknotes://` links, e.g. from a launcher or a script:

| Link | Does |
|---|---|
| `sknotes://open?vault=Notes&file=Projects/Plan` | opens a note (`path=/abs/file.md` also works; `newpane=true` opens a tab) |
| `sknotes://new?vault=Notes&name=Idea&content=…` | creates a note; with `file=…&append=true` (or `prepend`, `overwrite`) adds to an existing one; `silent=true` does not open it |
| `sknotes://search?vault=Notes&query=tag:%23todo` | opens the search pane |
| `sknotes://graph?vault=Notes` | opens the graph (the graph widget on Android) |
| `sknotes://reminders?vault=Notes` | opens the list of things to do (reminders) |

If the vault is already open, the running window takes the link. Other actions are passed to
community plugins that register a handler for them.

## SKAI (local AI)

sk_notes connects to the SKAI engine (Colibrì) exactly like the other SK apps: the host comes from
`~/.config/skorpion-suite/settings.json` (`host`; if missing, `http://localhost:11434`). The models are chosen only in SKAI
Manager (entry `skai_apps.sk_notes`: on/off, chat model, embedding model; automatic means
*the installed model with the most parameters*, and the embedding model can be turned off).
sk_notes has no model setting of its own, only an on/off switch (Settings → SKAI), and reads
the choice again on every use, so a change in SKAI Manager applies without a restart. When
SKAI is turned off there, SKAI features do not run and sk_notes shows the "AI unavailable"
message. Questions about the whole vault use the embedding model if there is one (e.g.
`all-minilm`, `nomic-embed-text`), otherwise keyword search. At start-up sk_notes registers
itself in SKAI Manager (the packages also install `/usr/share/skorpion-suite/apps.d/sk_notes.json`). Without the engine, or without a model, sk_notes works normally: the status bar says "AI
unavailable" and the SKAI panel shows the same message as every SKAI tool ("AI features are disabled…").

## Keyboard

Default shortcuts follow the conventions of Markdown note apps (Ctrl+P command palette,
Ctrl+O quick switcher, Ctrl+N new note, Ctrl+E reading view, Ctrl+Shift+F search, Ctrl+G graph,
Ctrl+, settings …). Every command can be rebound in Settings → Hotkeys. No default shortcut
uses the Super key or Alt+F1/Alt+F9, so they never clash with i3 or Hyprland on Skorpion OS.

## Files

| Path | Content |
|---|---|
| `<vault>/.sk_notes/` | settings (`app.json`, `appearance.json`, `hotkeys.json`, `workspace.json` …), plugins, themes, snippets, caches (`cache.db`, `history.db`, `embeddings.db`, safe to delete) |
| `~/.config/sk_notes/settings.json` | known vaults, window size, language |
| `~/.cache/sk_notes/sk_notes.log` | log |

## Development

- `python3 -m unittest discover tests`: core tests (parser, index, search, rename, history, importers, i18n, permissions)
- `npm test`: JavaScript unit tests (Node.js shims for plugins, metadata cache, Bases labels)
- `cd android && npm test`: Android backend against the Python one, encrypted vaults, Git sync against a real Git server
- `python3 qa/smoke.py`: UI smoke test under Xvfb (keyboard-driven, Chrome DevTools Protocol)
- `python3 qa/plugin_compat.py <dir> [ids]`: community plugin compatibility ([results](docs/compatibility.md))
- `python3 qa/plugin_flows.py`: main flows of Templater, Calendar, Tasks and Dataview
- `python3 qa/security.py`: a hostile plugin tries to get around the permission system
- `python3 qa/plugin_safety.py`: plugins that never finish loading or crash the app (safe mode)
- `python3 qa/startup_time.py`: start-up time; `SK_NOTES_DEBUG=1` adds debug lines to the log
- Architecture: [docs/architecture.md](docs/architecture.md); native plugin API: [docs/api.md](docs/api.md); contributing and translations: [CONTRIBUTING.md](CONTRIBUTING.md)

## License

GPL-3.0-or-later, see [LICENSE](LICENSE) (third-party components: [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)). © 2026 Enrico Miot (EndrX), founder and maintainer of Skorpion OS.

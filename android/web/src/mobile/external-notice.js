// sk_notes for Android – "changed by another app" said once, when a note is opened.
// Copyright (C) 2026 Enrico Miot
// SPDX-License-Identifier: GPL-3.0-or-later
//
// On a PC the editor warns while a note is open and another program changes it. On the phone
// that warning came up again and again while writing (sync, other apps touching the folder).
// Here the phone says it once, when a note is opened, and only if another app changed the
// file after sk_notes last had it open. While a note is open, changes from outside are taken
// in silently when nothing is unsaved; with unsaved text the user's text stays (the other
// version is kept in the version history by the backend, as on a PC).
//
// The modification time sk_notes last saw for each note is kept per vault in localStorage.

import { TextFileView } from '@desktop/views/base.js';
import { Vault } from '@desktop/model/vault.js';
import { t } from '@desktop/core/i18n.js';
import { onBackend } from './api.js';

const KEY = 'skn-seen-mtimes:';
const SLACK = 2; // ms: the backend compares mtimes with the same margin

let app = null;
let cache = null;
let cacheKey = '';

function store() {
  const key = KEY + (app?.info?.vault?.path || '');
  if (cache && cacheKey === key) return cache;
  cacheKey = key;
  try { cache = JSON.parse(localStorage.getItem(key) || '{}') || {}; } catch { cache = {}; }
  return cache;
}

let saveTimer = 0;
function persist() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(() => { try { localStorage.setItem(cacheKey, JSON.stringify(cache)); } catch { /* full: next time */ } }, 300);
}

function remember(path, mtime) {
  if (!path || typeof mtime !== 'number') return;
  const s = store();
  if (s[path] === mtime) return;
  s[path] = mtime;
  persist();
}

/** The modification time the page knows now (a new look at the vault gives new file objects). */
function mtimeOf(file) {
  return (app?.vault?.getFileByPath?.(file.path) || file).stat?.mtime;
}

function openIn(path) {
  let open = false;
  app?.workspace?.iterateAllLeaves((l) => { if (l.view instanceof TextFileView && l.view.file?.path === path) open = true; });
  return open;
}

export function installExternalNotice(theApp) {
  app = theApp;

  // writes made by sk_notes (the editor, plugins, SKAI, templates): not "another app"
  onBackend('modify', (d) => {
    const path = d?.file?.path;
    if (!path) return;
    // an outside change to a note that is open is "while open": no warning at the next opening either
    if ((!d.external && path in store()) || openIn(path)) remember(path, d.file.mtime);
  });
  // the phone sees outside changes when it looks at the vault again (app back in front, sync,
  // pull to refresh): what changed in notes that are open happened "while open"
  onBackend('refresh', () => {
    setTimeout(() => { // after the page took the new file list
      app.workspace?.iterateAllLeaves((l) => {
        const v = l.view;
        if (v instanceof TextFileView && v.file) remember(v.file.path, mtimeOf(v.file));
      });
    }, 0);
  });
  onBackend('create', (d) => { if (d?.file?.path && !d.file.folder && !d.external) remember(d.file.path, d.file.mtime); });
  onBackend('rename', (d) => {
    const s = store();
    if (!d?.oldPath || !(d.oldPath in s)) return;
    const newPath = d.file?.path;
    if (newPath) s[newPath] = s[d.oldPath];
    delete s[d.oldPath];
    persist();
  });
  onBackend('delete', (d) => {
    const s = store();
    const path = d?.file?.path;
    if (!path) return;
    let changed = false;
    for (const p of Object.keys(s)) if (p === path || p.startsWith(path + '/')) { delete s[p]; changed = true; }
    if (changed) persist();
  });

  // a save that finds the file changed outside keeps the user's text without a warning
  const modify = Vault.prototype.modify;
  Vault.prototype.modify = function modifyQuietly(file, data, options) {
    if (options?.fromView instanceof TextFileView && options.onConflict) options = { ...options, onConflict: null };
    return modify.call(this, file, data, options);
  };

  const onLoadFile = TextFileView.prototype.onLoadFile;
  TextFileView.prototype.onLoadFile = async function onLoadAndCompare(file) {
    const seen = store()[file?.path];
    await onLoadFile.call(this, file);
    if (this.file !== file || this.readOnlyReason === 'read-failed') return;
    const now = typeof this._mtime === 'number' ? this._mtime : file.stat?.mtime;
    if (typeof seen === 'number' && typeof now === 'number' && Math.abs(now - seen) > SLACK) {
      app.notice(t('mobile.notice.changed-since-closed', { name: file.basename }), 8000);
    }
    remember(file.path, now);
  };

  const onUnloadFile = TextFileView.prototype.onUnloadFile;
  TextFileView.prototype.onUnloadFile = async function onUnloadAndRemember(file) {
    await onUnloadFile.call(this, file);
    if (file) remember(file.path, mtimeOf(file));
  };

  // changed while open: no warning; take the new text if nothing is unsaved, else keep the user's
  const onExternalModify = TextFileView.prototype.onExternalModify;
  TextFileView.prototype.onExternalModify = async function onExternalQuietly(file, how = {}) {
    if (file !== this.file) return;
    if (how.internal) { await onExternalModify.call(this, file, how); return; }
    try {
      const text = await this.app.vault.read(file);
      if (this.file !== file) return;
      const current = this.getViewData();
      if (text === current) { this.lastSavedData = current; return; }
      if (text === this.lastSavedData) return;
      if (current === this.lastSavedData) {
        this.data = text;
        this.setViewData(text, false);
        this.lastSavedData = this.getViewData();
        const reason = this.app.vault.getReadOnlyReason?.(file) || null;
        if (reason !== this.readOnlyReason) { this.readOnlyReason = reason; this.onReadOnlyChange(); }
      }
    } finally {
      remember(file.path, mtimeOf(file));
    }
  };
}

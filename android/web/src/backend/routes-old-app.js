// sk_notes for Android – the move from the first sk_notes app (org.skorpion.sknotes).
// Copyright (C) 2026 Enrico Miot
// SPDX-License-Identifier: GPL-3.0-or-later
//
// The signing key of that app was lost, so since 1.6.0 sk_notes is another app for Android
// (org.skorpion.sknotes2), installed beside the old one. The settings of a vault are in its
// folder (.sk_notes): finding the vaults again brings back files and settings together.
//   - vaults in the device storage: looked for, and listed here as they are (nothing is copied);
//   - vaults in the old app's own folder: copied up to Android 10. From Android 11 no app may
//     read that folder; the page explains how to take them out with the old app itself.
// Nothing of the old app is ever changed or deleted here.

import { native } from './native.js';
import { route } from './router.js';
import { roots, saveSettings, state } from './state.js';
import { ApiError } from './util.js';
import { isBlobPath } from './vault-crypt.js';

export const OLD_PACKAGE = 'org.skorpion.sknotes';
const MAX_DEPTH = 6;
const MAX_FOLDERS = 6000;
const SKIP = new Set(['Android', 'DCIM', 'node_modules', 'lost+found']);

const list = (path) => { try { return native.sync('fs.list', { path }); } catch { return null; } };
const installed = () => { try { return !!native.sync('sys.hasApp', { packages: [OLD_PACKAGE] }); } catch { return false; } };
const sdk = () => { try { return Number(native.sync('app.device', {})?.sdk) || 0; } catch { return 0; } };

/** When a vault was last used: its newest settings file. */
function lastUse(folder) {
  return (list(`${folder}/.sk_notes`) || []).reduce((max, e) => Math.max(max, e.mtime || 0), 0);
}

/** The vaults of sk_notes below some folders: [{path, ts}]. A vault inside a vault is not looked for. */
export async function findVaults(tops) {
  const found = [];
  let level = tops.filter(Boolean);
  let seen = 0;
  for (let depth = 0; depth <= MAX_DEPTH && level.length && seen < MAX_FOLDERS; depth++) {
    const next = [];
    for (const dir of level) {
      if (++seen > MAX_FOLDERS) break;
      if (seen % 40 === 0) await new Promise((r) => { setTimeout(r, 0); }); // the page stays alive
      const rows = list(dir);
      if (!rows) continue;
      if (rows.some((e) => e.type === 'dir' && e.name === '.sk_notes')) { found.push({ path: dir, ts: lastUse(dir) }); continue; }
      for (const e of rows) {
        if (e.type === 'dir') { if (!e.name.startsWith('.') && !SKIP.has(e.name)) next.push(`${dir}/${e.name}`); } else if (isBlobPath(e.name)) found.push({ path: `${dir}/${e.name}`, ts: e.mtime || 0 });
      }
    }
    level = next;
  }
  return found;
}

/** Copies what the old app kept in its own folder (Android 10 and older); a vault is copied once. */
function copyFromOldApp(rt) {
  const from = `${rt.shared}/Android/data/${OLD_PACKAGE}/files/vaults`;
  const done = state.settings.oldApp.copied || {};
  const out = [];
  for (const e of list(from) || []) {
    const source = `${from}/${e.name}`;
    if (e.name.startsWith('.') || (e.type !== 'dir' && !isBlobPath(e.name))) continue;
    if (done[source] && native.sync('fs.exists', { path: done[source] })) continue;
    const dot = e.type === 'dir' ? -1 : e.name.lastIndexOf('.');
    const [stem, ext] = dot === -1 ? [e.name, ''] : [e.name.slice(0, dot), e.name.slice(dot)];
    let target = `${rt.appVaults}/${e.name}`;
    for (let n = 2; native.sync('fs.exists', { path: target }); n++) target = `${rt.appVaults}/${stem} ${n}${ext}`;
    const part = `${rt.appVaults}/.copying`; // a copy cut short is never taken for the vault
    native.sync('fs.delete', { path: part, recursive: true });
    native.sync('fs.copy', { from: source, to: part });
    native.sync('fs.rename', { from: part, to: target });
    done[source] = target;
    state.settings.oldApp = { ...state.settings.oldApp, copied: done };
    saveSettings();
    out.push({ path: target, ts: e.type === 'dir' ? lastUse(target) : e.mtime || 0 });
  }
  return out;
}

export function registerOldApp() {
  const own = (fn) => (p, ctx) => { if (ctx.plugin) throw new ApiError('permission-denied'); return fn(p); };

  route('oldapp.status', own(() => ({
    installed: installed(),
    connected: !!state.settings.oldApp.connected,
    readable: sdk() < 30, // may its own folder be read?
  })));

  /** Lists every vault found; with no vault open, the one used last is the one to open. */
  route('oldapp.connect', own(async () => {
    if (!(await native.async('perm.requestStorage', {}))) throw new ApiError('permission-denied');
    state.roots = null;
    const rt = roots();
    const copied = sdk() < 30 ? copyFromOldApp(rt) : [];
    const all = [...copied, ...(await findVaults([rt.shared, ...(rt.volumes || [])]))];
    for (const v of all) if (!state.settings.vaults[v.path]) state.settings.vaults[v.path] = { ts: v.ts };
    const last = [...all].sort((a, b) => isBlobPath(a.path) - isBlobPath(b.path) || b.ts - a.ts)[0]; // one without a password first
    const opens = !state.service && !state.locked && !!last;
    if (opens) state.settings.lastVault = last.path;
    state.settings.oldApp = { ...state.settings.oldApp, connected: true };
    saveSettings();
    return { vaults: all.map((v) => v.path), copied: copied.length, opens };
  }));

  /** Android's own question "uninstall this app?", for the old app only. */
  route('oldapp.remove', own(() => !!native.sync('sys.removeOldApp', {})));
}

// The move from the first sk_notes app: its vaults are found with their settings, copied where
// Android allows it, and nothing of the old app is touched.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { setNative } from '../src/backend/native.js';
import { handle, issueToken } from '../src/backend/router.js';
import { OLD_PACKAGE, registerOldApp } from '../src/backend/routes-old-app.js';
import { loadSettings, state } from '../src/backend/state.js';
import { createNative } from './mock-native.mjs';

function phone(sdk, { granted = true } = {}) {
  const base = fs.mkdtempSync(join(os.tmpdir(), 'skn-old-'));
  const dirs = { private: join(base, 'private'), appVaults: join(base, 'new'), shared: join(base, 'shared') };
  for (const d of Object.values(dirs)) fs.mkdirSync(d);
  const native = createNative();
  Object.assign(native.methods, {
    'fs.roots': () => ({ ...dirs, volumes: [] }),
    'app.device': () => ({ sdk }),
    'sys.hasApp': (p) => p.packages.includes(OLD_PACKAGE),
    'perm.requestStorage': () => granted,
  });
  setNative(native);
  Object.assign(state, { roots: null, service: null, locked: null });
  loadSettings();
  registerOldApp();
  const vault = (at, when) => {
    fs.mkdirSync(join(at, '.sk_notes'), { recursive: true });
    fs.writeFileSync(join(at, '.sk_notes', 'app.json'), '{"cssTheme":"Anna.g_3"}');
    fs.writeFileSync(join(at, 'Note.md'), '# Note\n');
    fs.utimesSync(join(at, '.sk_notes', 'app.json'), when, when);
  };
  return { ...dirs, vault, old: join(dirs.shared, 'Android', 'data', OLD_PACKAGE, 'files', 'vaults'), end: () => fs.rmSync(base, { recursive: true }) };
}

test('Android 11+: vaults of the device storage are listed, the one used last opens', async () => {
  const p = phone(34);
  try {
    p.vault(join(p.shared, 'Documents', 'School'), 1000);
    p.vault(join(p.shared, 'Documents', 'Sub', 'Work'), 2000);
    p.vault(join(p.old, 'Inside'), 3000); // there, but Android would not show it
    fs.mkdirSync(join(p.shared, 'Pictures', 'notes'), { recursive: true });
    fs.writeFileSync(join(p.shared, 'Documents', 'Secret.skvault'), 'x');
    const r = await handle('oldapp.connect', {});
    assert.deepEqual(r.vaults.map((v) => v.split('/').pop()).sort(), ['School', 'Secret.skvault', 'Work']);
    assert.equal(r.opens, true);
    assert.equal(r.copied, 0);
    loadSettings(); // written to the file
    assert.equal(state.settings.lastVault, join(p.shared, 'Documents', 'Sub', 'Work'));
    assert.equal(Object.keys(state.settings.vaults).length, 3);
    assert.deepEqual(await handle('oldapp.status', {}), { installed: true, connected: true, readable: false });
  } finally { p.end(); }
});

test('Android 10: vaults inside the old app are copied once, whole, and left there', async () => {
  const p = phone(29);
  try {
    p.vault(join(p.old, 'Inside'), 3000);
    fs.mkdirSync(join(p.appVaults, 'Inside')); // the name is taken
    const r = await handle('oldapp.connect', {});
    assert.equal(r.copied, 1);
    assert.equal(fs.readFileSync(join(p.appVaults, 'Inside 2', '.sk_notes', 'app.json'), 'utf8'), '{"cssTheme":"Anna.g_3"}');
    assert.ok(fs.existsSync(join(p.old, 'Inside', 'Note.md')));
    assert.equal((await handle('oldapp.connect', {})).copied, 0);
    assert.deepEqual(fs.readdirSync(p.appVaults).sort(), ['Inside', 'Inside 2']);
  } finally { p.end(); }
});

test('refused access and community plugins change nothing', async () => {
  const p = phone(34, { granted: false });
  try {
    await assert.rejects(async () => handle('oldapp.connect', {}), (e) => e.code === 'permission-denied');
    await assert.rejects(async () => handle('oldapp.remove', {}, issueToken('x')), (e) => e.code === 'permission-denied');
    assert.deepEqual(fs.readdirSync(p.private), []); // no settings written
  } finally { p.end(); }
});

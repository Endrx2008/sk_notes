// The settings for SKAI written by an older version, whose keys had other names.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { setNative } from '../src/backend/native.js';
import { config } from '../src/backend/engine.js';
import { loadSettings, saveSettings, state } from '../src/backend/state.js';
import { createNative } from './mock-native.mjs';

test('the address and the model of an older version are kept', () => {
  const dir = fs.mkdtempSync(join(tmpdir(), 'skn-'));
  const file = join(dir, 'settings.json');
  setNative(createNative());
  state.roots = { private: dir };
  const load = (data) => { fs.writeFileSync(file, JSON.stringify(data)); loadSettings(); return config(); };
  assert.deepEqual(load({ oldHost: '192.168.1.20', oldModel: 'big' }), { host: 'http://192.168.1.20:11434', model: 'big' });
  saveSettings();
  assert.deepEqual(Object.keys(JSON.parse(fs.readFileSync(file, 'utf8'))).filter((k) => /Host|Model/.test(k)), ['skaiHost', 'skaiModel']);
  assert.deepEqual(load({ skaiHost: '', skaiModel: '', oldHost: '192.168.1.20' }), { host: '', model: '' });
  assert.deepEqual(load({}), { host: '', model: '' });
  fs.rmSync(dir, { recursive: true });
});

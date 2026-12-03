// Notes hidden from the graph the Linux way (".name.md"): the vault lists them, hidden folders stay out.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';
import { setNative } from '../src/backend/native.js';
import { VaultService } from '../src/backend/service.js';
import { isHiddenNote } from '../src/backend/util.js';
import { isHiddenNote as pageIsHiddenNote } from '../../../sk_notes/web/src/features/graph-hide.js';
import { createNative } from './mock-native.mjs';

test('".name.md" notes are listed, other hidden names and hidden folders are not', async () => {
  setNative(createNative());
  const root = fs.mkdtempSync(join(os.tmpdir(), 'skn-hidden-'));
  for (const rel of ['a.md', '.secret.md', 'f/.inner.md', '.hidden/.x.md', '.conf', '.md', 'f/.notes.txt']) {
    fs.mkdirSync(join(root, rel, '..'), { recursive: true });
    fs.writeFileSync(join(root, rel), 'x');
  }
  fs.mkdirSync(join(root, '.dir.md'));
  try {
    const s = new VaultService(root, () => {});
    await s.open();
    const paths = (await s.vault.scan()).map((e) => e.path).sort();
    assert.deepEqual(paths, ['.secret.md', 'a.md', 'f', 'f/.inner.md']);
  } finally {
    fs.rmSync(root, { recursive: true, force: true });
  }
});

test('backend and page agree on what a hidden note is', () => {
  for (const [p, want] of [['f/.inner.md', true], ['.A.MD', true], ['.hidden/.x.md', false], ['a.md', false], ['.md', false], ['.x.canvas', false]]) {
    assert.equal(isHiddenNote(p), want, p);
    assert.equal(pageIsHiddenNote(p), want, p);
  }
});

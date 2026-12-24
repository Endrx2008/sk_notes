// The checklist button and the find panel's choice of a match, on the editor's state alone (no page).
import test from 'node:test';
import assert from 'node:assert/strict';
import { EditorSelection, EditorState } from '@codemirror/state';
import { SearchQuery } from '@codemirror/search';

globalThis.window = globalThis;

const { commands } = await import('../src/editor/editor.js');
const { matchFrom } = await import('../src/editor/find-panel.js');

/** Runs a command on a text where "|" marks the caret (two of them: a selection); same marks back. */
function run(command, marked) {
  const at = [marked.indexOf('|'), marked.lastIndexOf('|')];
  const doc = marked.replaceAll('|', '');
  const selection = at[0] === at[1] ? EditorSelection.single(at[0]) : EditorSelection.single(at[0], at[1] - 1);
  const view = { state: EditorState.create({ doc, selection }), dispatch(spec) { this.state = this.state.update(spec).state; } };
  command(view);
  const { from, to, empty } = view.state.selection.main;
  const out = view.state.doc.toString();
  return empty ? `${out.slice(0, from)}|${out.slice(from)}` : `${out.slice(0, from)}|${out.slice(from, to)}|${out.slice(to)}`;
}

test('checklist: the caret stays after the box, ready to type', () => {
  const f = commands.toggleChecklist;
  assert.equal(run(f, '|'), '- [ ] |');
  assert.equal(run(f, '|milk'), '- [ ] |milk');
  assert.equal(run(f, 'mi|lk'), '- [ ] mi|lk');
  assert.equal(run(f, 'milk|'), '- [ ] milk|');
  assert.equal(run(f, '- milk|'), '- [ ] milk|');
  assert.equal(run(f, '  milk|'), '  - [ ] milk|');
  assert.equal(run(f, '1. milk|'), '1. [ ] milk|');
});

test('checklist: a second press ticks the box, a third clears it', () => {
  assert.equal(run(commands.toggleChecklist, '- [ ] milk|'), '- [x] milk|');
  assert.equal(run(commands.toggleChecklist, '- [x] milk|'), '- [ ] milk|');
});

test('checklist: several lines, blank ones left alone, ticked ones kept', () => {
  assert.equal(run(commands.toggleChecklist, '|milk\n\n- [x] eggs\nbread|'), '|- [ ] milk\n\n- [x] eggs\n- [ ] bread|');
  assert.equal(run(commands.toggleChecklist, '|- [ ] a\n\n- [ ] b|'), '|- [x] a\n\n- [x] b|');
});

test('bullet and numbered lists: the caret stays after the marker', () => {
  assert.equal(run(commands.toggleBullet, '|'), '- |');
  assert.equal(run(commands.toggleBullet, '- milk|'), 'milk|');
  assert.equal(run(commands.toggleNumbered, 'milk|'), '1. milk|');
});

test('find: the match at the caret is kept, the end of the note goes on from the top', () => {
  const state = EditorState.create({ doc: 'art party art' });
  const q = new SearchQuery({ search: 'art', literal: true });
  assert.equal(matchFrom(state, q, 0).from, 0);
  assert.equal(matchFrom(state, q, 1).from, 5);
  assert.equal(matchFrom(state, q, 11).from, 0);
  assert.equal(matchFrom(state, new SearchQuery({ search: 'art', literal: true, wholeWord: true }), 1).from, 10);
  assert.equal(matchFrom(state, new SearchQuery({ search: 'zzz', literal: true }), 3), null);
});

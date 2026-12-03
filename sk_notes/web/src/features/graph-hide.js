/**
 * Notes hidden from the graph, the Linux way: a note whose name starts with a dot
 * (".name.md") is listed with the others but never drawn in the graph, linked or not.
 * Hidden folders stay hidden everywhere, so a note inside one is not a hidden note.
 */
import { errorText, t } from '../core/i18n.js';

/** A ".name.md" note outside hidden folders (TFile or vault path). */
export function isHiddenNote(file) {
  const path = typeof file === 'string' ? file : file?.path;
  if (!path) return false;
  const parts = path.replace(/^\/+|\/+$/g, '').split('/');
  const name = parts.pop();
  return name.length > 4 && name.startsWith('.') && /\.md$/i.test(name) && !parts.some((x) => x.startsWith('.'));
}

/** Only notes can be hidden or shown again (the dot is added to / taken from their name). */
export const canHideFromGraph = (file) => file?.extension === 'md' && !!file.path && !file.path.split('/').slice(0, -1).some((x) => x.startsWith('.'));

/** Hide (dot in front of the name) or show again (dots taken away). Returns how many were renamed. */
export async function setHiddenFromGraph(app, files, hide) {
  let done = 0;
  for (const file of files) {
    if (!canHideFromGraph(file) || isHiddenNote(file) === hide) continue;
    const name = hide ? '.' + file.name : file.name.replace(/^\.+/, '');
    if (name.length <= 3) continue; // ".md" alone is not a name
    const folder = file.parent && file.parent.path !== '/' ? file.parent.path + '/' : '';
    const target = folder + name;
    if (app.vault.getAbstractFileByPath(target)) { app.notice(t('graph.hide-taken', { name })); continue; }
    try { await app.fileManager.renameFile(file, target); done += 1; } catch (e) { app.notice(`${file.name}: ${errorText(e)}`); }
  }
  return done;
}

/** "Hide from graph" / "Show in graph" in a note's menu (file list, tab header, "…"). */
export function addGraphHideItem(app, menu, file) {
  if (!canHideFromGraph(file)) return;
  const hidden = isHiddenNote(file);
  menu.addItem((i) => i.setTitle(t(hidden ? 'graph.show-note' : 'graph.hide-note')).setIcon(hidden ? 'eye' : 'eye-off').setSection('action')
    .onClick(() => setHiddenFromGraph(app, [file], !hidden)));
}

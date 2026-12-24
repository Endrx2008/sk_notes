// sk_notes for Android – the old sk_notes is still installed: an apology, its vaults, its removal.
// Copyright (C) 2026 Enrico Miot
// SPDX-License-Identifier: GPL-3.0-or-later
//
// Shown at every start of the app while the old one is there (why: backend/routes-old-app.js).

import { call } from './api.js';
import { errorText, t } from '@desktop/core/i18n.js';
import { Modal, Notice, confirmDialog } from '@desktop/ui/kit.js';

const LATER = 'skn-old-app-later'; // until the app is closed: opening another vault does not ask again

class OldAppModal extends Modal {
  constructor(app, status) {
    super(app);
    this.status = status;
  }

  onOpen() {
    const el = this.contentEl;
    this.modalEl.addClass('mod-old-app');
    this.setTitle(t('mobile.old.title'));
    el.createEl('p', { text: t('mobile.old.sorry') });
    el.createEl('p', { text: t('mobile.old.why') });

    el.createEl('h4', { text: '1. ' + t('mobile.old.connect-title') });
    el.createEl('p', { text: t('mobile.old.connect-text') });
    this.resultEl = el.createEl('p', { cls: 'old-app-result', text: this.status.connected ? t('mobile.old.connected') : '' });
    const connect = el.createEl('button', { cls: this.status.connected ? '' : 'mod-cta', text: t('mobile.old.connect') });
    connect.addEventListener('click', () => this.connect(connect));

    if (!this.status.readable) {
      el.createEl('h4', { text: '2. ' + t('mobile.old.memory-title') });
      el.createEl('p', { text: t('mobile.old.memory-text', { place: t('mobile.place-app') }) });
      const steps = el.createEl('ol');
      const names = { settings: t('settings.general'), encrypt: t('mobile.crypt.encrypt'), connect: t('mobile.old.connect'), remove: t('mobile.crypt.remove-original') };
      for (const k of ['mobile.old.memory-1', 'mobile.old.memory-2', 'mobile.old.memory-3']) steps.createEl('li', { text: t(k, names) });
      el.createEl('p', { text: t('mobile.old.memory-sync', { sync: t('mobile.sync.title') }) });
    }

    el.createEl('h4', { text: (this.status.readable ? '2. ' : '3. ') + t('mobile.old.remove-title') });
    el.createEl('p', { text: t('mobile.old.remove-text') });
    const row = el.createDiv('modal-button-container');
    row.createEl('button', { text: t('mobile.old.later') }).addEventListener('click', () => this.close());
    row.createEl('button', { cls: 'mod-warning', text: t('mobile.old.remove') }).addEventListener('click', () => this.remove());

    // removed (here or from Android's settings): nothing left to say
    this.timer = setInterval(async () => {
      const s = await call('oldapp.status').catch(() => null);
      if (!s || s.installed) return;
      this.close();
      new Notice(t('mobile.old.gone'), 6000);
    }, 1500);
  }

  async connect(button) {
    button.disabled = true;
    this.resultEl.setText(t('mobile.old.connecting'));
    try {
      const r = await call('oldapp.connect');
      const names = r.vaults.map((p) => p.slice(p.lastIndexOf('/') + 1).replace(/\.skvault$/i, '')).join(', ');
      this.resultEl.setText(r.vaults.length ? t('mobile.old.found', { n: r.vaults.length, names }) : t('mobile.old.none'));
      if (r.opens) { setTimeout(() => { location.hash = ''; location.reload(); }, 1200); return; } // opens the vault used last
    } catch (e) { this.resultEl.setText(e?.code === 'permission-denied' ? t('mobile.storage-denied') : errorText(e)); }
    button.disabled = false;
  }

  async remove() {
    const ok = await confirmDialog(this.app, { title: t('mobile.old.remove'), message: t('mobile.old.remove-confirm'), confirm: t('mobile.old.remove'), warning: true });
    if (ok) call('oldapp.remove').catch((e) => new Notice(errorText(e), 7000));
  }

  onClose() {
    clearInterval(this.timer);
    try { sessionStorage.setItem(LATER, '1'); } catch { /* asked again */ }
  }
}

export async function checkOldApp(app = null) {
  try { if (sessionStorage.getItem(LATER)) return; } catch { /* no storage */ }
  const status = await call('oldapp.status').catch(() => null);
  if (status?.installed) new OldAppModal(app, status).open();
}

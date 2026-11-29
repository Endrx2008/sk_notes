# skai_memory — la memoria Markdown condivisa di SKAI

Un solo vault, `/var/lib/skai/SKAI_ Memory`, letto da SKAI e da ogni app o plugin che ne fa parte. *English: [README.md](README.md).*

```
SKAI_ Memory/
  SKAI.md                      hub → ogni app
  apps/<app>.md                un hub per app → le sue sotto-chat
  apps/<app>/chats/<chat>.md   le sotto-chat dell'app (con link ad altre app, file, URL)
  system.md user.md web.md     link a file di sistema, file dell'utente, pagine web
```

## Come usarla (le stesse chiamate ovunque)

Python (script, `.oxt` di LibreOffice; solo libreria standard): `from skai_memory import Memory`
JavaScript (`.xpi`, Node): `import { Memory } from './skai_memory.js'`

```python
m = Memory("sk_mail")
m.search("meeting with Anna")                   # le note migliori + le note a cui rimandano; caricate solo quando servono
m.remember("inbox", "Anna moved it", links=["[[plugins/sk_office]]", "https://…", "/etc/os-release"])
m.graph(); m.links("plugins/sk_mail.md"); m.read("SKAI.md")
```
CLI: `skai-memory search <words> [--app NAME] | graph | read <note.md> | remember <app> <chat> <text>`.
Nel codice experiment di un `.xpi` passa `ioUtilsFs(IOUtils, spawn)` come `fs`.

## Protezione
I file appartengono a root con permessi 0644: tutti leggono, nessun altro scrive. Le modifiche passano da `skai-memory-write`:
* `--skai` (SKAI e le sue app): sudoers permette al gruppo `skai` di eseguire esattamente questo comando senza password.
  Un'app modifica solo le proprie note; SKAI stessa (chiamante `skai`, la chat di sk_notes in cui l'utente chiede
  di modificare la memoria) può modificare ogni nota.
* `--manual` (editor di sk_notes): sudo chiede la password; l'app prima chiede il consenso dell'utente.
Rifiuta percorsi fuori dal vault, `..`, collegamenti simbolici, file che non sono `.md` e note oltre 256 KB, e registra le operazioni in `.audit.log`.

Installazione: la fa il pacchetto sk-notes; dai sorgenti `sudo sh install.sh`. Entrambi mettono nel gruppo `skai` l'account di ogni persona (UID_MIN–UID_MAX, con una vera shell di login) tramite `skai-memory-users`, subito e ogni volta che viene creato un account (`skai-memory-users.path` controlla `/etc/passwd`; `skai-memory-users.service` viene eseguito anche all'avvio, prima della schermata di login). `skai-memory check` dice se le app di questo utente possono scrivere e cosa fare se non possono.
In sk_notes basta aprire `/var/lib/skai/SKAI_ Memory` come vault: viene mostrato in sola lettura con una barra "Sblocca modifica".

Test: `python3 -m unittest discover -s tests`.

## Per le app con una chat
`skai_memory_bridge.py` è il codice di raccordo già pronto: `open_memory(app)`, `recall_text(mem, question)` (un blocco per il
prompt) e `remember_turn(mem, app, question, answer)`, oppure `around_turn(app, request, ask)` per le app che hanno una
funzione `ask(request)`. Le app Python lo copiano accanto a `skai_memory.py`; i componenti aggiuntivi usano `skai_memory.js`.

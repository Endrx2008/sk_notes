# sk_notes per Android

Lo spazio di lavoro dell'app desktop (`../sk_notes/web/src`, invariato) impacchettato come APK, per telefoni
e tablet con Android 8.0 o successivo. *English: [README.md](README.md).*

- **Pagina**: lo spazio di lavoro del desktop più `web/src/mobile/` (pannelli laterali, barra in basso, barra
  di modifica, tocco per il grafo e il canvas, esplorazione delle cartelle, impostazioni di SKAI e dei plugin
  per il telefono).
- **Backend**: `web/src/backend/`: ciò che il backend Python fa sul desktop, in JavaScript dentro la pagina
  (vault, indice, ricerca, cronologia, plugin e relativi permessi, importatori).
- **Lato nativo**: `app/java/`: una piccola parte in Java senza librerie. `Bridge` è `SkNative` della pagina
  (file, rete, finestre di dialogo, altre app); `MainActivity` contiene la WebView e le fornisce i file
  dell'app e quelli del vault; `VaultProvider` passa singoli file ad altre app.

SKAI gira su un PC della stessa rete con Skorpion OS, che la condivide (SKAI Manager → REMOTE PC): l'indirizzo si imposta
in Impostazioni → SKAI. I vault sono normali cartelle, nella memoria dell'app o (con il permesso Android
"accesso a tutti i file") in qualsiasi punto della memoria del dispositivo, dove le app di sincronizzazione
possono raggiungerli.

## Note che le altre app leggono bene

Un vault è una cartella di semplici file Markdown, letti così come sono da Obsidian, Foam, Tolaria e da
qualsiasi editor Markdown: UTF-8, front matter YAML per proprietà e tag, `[[wikilinks]]` per nome di file.

- **Titolo come intestazione** (Impostazioni → File e link, attivo di base qui): una nuova nota inizia con
  `# Name`. Foam e Tolaria ricavano il titolo di una nota da quella prima intestazione e non dal nome del file;
  rinominando la nota l'intestazione viene aggiornata finché contiene ancora il vecchio nome.
- **Link Markdown** (stessa pagina, disattivati di base): `[Name](../Folder/Name.md)`, relativi alla nota che
  contiene il link, per le app e i siti che non seguono i wikilink.

## Temi sul telefono

- I colori dell'interfaccia del telefono sono variabili che un tema può impostare (`--mobile-new-color`,
  `--mobile-view-color`, `--mobile-view-tile-color`, `--mobile-mark-color`, `--mobile-mark-text`,
  `--mobile-bar-background`, `--mobile-tile-icon-color`, e per il grafo `--graph-node`,
  `--graph-node-focused`, `--graph-text`, `--graph-line`): vedi "themes" in `web/styles/90-mobile.css`
  e `web/themes/Anna.g_3/theme.css`, il tema incluso nell'app.
- I temi della community impostano le variabili dell'app per cui sono stati scritti. Finché ne è in uso uno
  (`body.has-css-theme`) i colori `--sk-*` seguono quelle variabili, quindi la barra in basso, la Home e
  il logo prendono il tema; l'intestazione resta al suo posto, qualunque stile le applichi il tema.

## Comandi sul telefono

Non esiste un elenco di tutti i comandi: ogni cosa che l'app fa ha un pulsante o una voce di menu. Digitando
`/` in una nota si ottengono gli inserimenti che non hanno un pulsante (`SLASH` in `web/src/mobile/mobile.js`).
"Comandi dei plugin" (menu della rotella, barra sopra la tastiera) esiste solo finché un plugin della community
ha dei comandi. La Home non è una scheda, e le frecce indietro/avanti non ci passano.

## Vault cifrati

Un vault può essere creato cifrato, oppure un vault esistente può essere cifrato in seguito (Impostazioni →
Generale); un vault cifrato può tornare a essere una normale cartella. Mai le singole note. Il vault è un unico
file `<Name>.skvault` nella cartella scelta dall'utente. Codice: `web/src/backend/vault-crypt.js` (formato,
chiavi), `vault-lock.js` (blocco automatico), `web/src/mobile/crypt-ui.js` (schermate).

- Blocchi AES-256-GCM con una chiave casuale del vault. L'intestazione contiene quella chiave due volte: cifrata
  con la password (PBKDF2-HMAC-SHA256, 600 000 iterazioni) e con un codice di recupero (24 caratteri, mostrato
  una sola volta quando il vault viene cifrato; serve a impostare una nuova password quando la vecchia è stata
  dimenticata; con la password se ne può creare uno nuovo). Cambiare la password riscrive solo l'intestazione.
- Un segmento per ogni salvataggio: solo ciò che è cambiato viene aggiunto in fondo al file; il file viene
  riscritto per intero quando le versioni vecchie occupano più spazio del vault. Ogni blocco è autenticato
  insieme al suo segmento e alla sua posizione: i blocchi scambiati, spostati o mancanti vengono rifiutati; un
  salvataggio interrotto (app terminata) lascia un ultimo blocco incompleto, che viene rilevato e riparato.
- Finché è aperto, le note stanno nella memoria privata dell'app (`files/encrypted/<id>/`). Il vault
  si blocca da solo quando l'app è rimasta in secondo piano per il tempo scelto (subito, da 1 a 60 minuti, mai);
  uscire per scegliere un file, condividere o stampare non conta. Da bloccato: salvato, cartella privata
  svuotata, chiave dimenticata. Dopo un nuovo avvio dell'app la password viene sempre chiesta.
- Cifrare un vault esistente confronta ogni nota del nuovo file con la cartella prima che la cartella leggibile
  (e la cronologia, l'indice di ricerca e i dati di sincronizzazione che l'app teneva per essa) venga eliminata.
  `.git` e `.trash` restano fuori dal file.
- Un file sostituito dalla copia di un altro dispositivo (da un'app di sincronizzazione) non viene mai
  sovrascritto: un vault aperto tiene l'altra copia accanto a sé, e le note non salvate di questo dispositivo
  tornano come copie di conflitto.
- I file nel primo formato cifrato (un unico flusso di blocchi, senza segmenti) si aprono e vengono riscritti
  nella forma attuale.
- Nessuna sincronizzazione Git per un vault cifrato (le sue note sarebbero leggibili sul sito).

## Altre cose che il telefono fa in modo diverso

- Elenco dei file: una pressione lunga avvia la selezione di più righe (`web/src/mobile/multiselect.js`):
  le righe scelte si possono rinominare una per volta, con una finestra di dialogo dopo l'altra, oppure
  eliminare tutte insieme.
- Grafo: una pressione lunga su un punto lo sceglie e mostra una matita: un colore e una dimensione per quella
  nota (entrambi ricordati, `graph-colors.json` / `graph-sizes.json`; un tema non cambia mai un colore scelto
  dall'utente); una pressione lunga su più punti li seleziona tutti (un anello attorno a ciascuno) e la matita
  li modifica tutti. Un tocco sul grafo vuoto, o il tasto indietro, termina la selezione. Una pressione lunga su
  un punto vuoto crea lì una nuova nota o un canvas.
- Indietro: chiude ciò che sta in primo piano, poi torna indietro nella scheda, poi alla Home; solo un indietro
  dalla Home esce dall'app. Tra il grafo e l'elenco dei file, conta come passo indietro solo quello aperto per ultimo.
- Elenco dei file: una pressione lunga seguita da uno scorrimento del dito sceglie tutte le note comprese; la
  barra con rinomina ed elimina appare in alto sullo schermo, sopra l'elenco anche quando questo è un pannello
  laterale.
- Canvas: una pressione lunga su una freccia apre il suo menu (colore, direzione, etichetta, elimina); il menu
  di una scheda può rimuovere tutte le sue frecce; un tocco sul titolo della lavagna la rinomina; a un sito
  scritto senza `https://` questo prefisso viene aggiunto; "Salva un'immagine" disegna l'intera lavagna in un JPG nel vault
  (`views/canvas-image.js`). "Salva come immagine" del grafo fa lo stesso con un PNG.

## Vault creati con Obsidian (o Logseq)

Una cartella creata con un'altra app si apre così com'è ("Apri una cartella come vault"). La prima volta le
impostazioni della sua cartella `.obsidian` vengono usate subito (`web/src/backend/migrate.js`, `adopt`):
cartella degli allegati, dove vanno le nuove note, formato dei link, note giornaliere, template, tema e snippet
CSS, segnalibri, grafo; le nuove note non hanno l'intestazione `# Name` (quell'app mostra il nome del file come
titolo). Vengono copiate in `.sk_notes`: `.obsidian` viene solo letta, mai scritta. I plugin della community
sono codice, quindi non vengono presi da soli: un avviso propone di esaminarli. La prima modifica di un file in
una sessione segnala che il vault appartiene anche a quell'app (`web/src/mobile/foreign.js`): *Continua*,
oppure *Non mostrare più* per quel vault.

## Impostazioni diverse da quelle del PC

- La pagina "Funzioni principali" non ha la sezione "Sincronizzazione e pubblicazione": niente sito statico (e nessun
  comando per crearlo), e la sincronizzazione ha una pagina propria, subito dopo.
- Aspetto (`web/src/mobile/appearance.js`): i caratteri si scelgono da un elenco di quelli presenti sul
  telefono, e ce n'è un terzo, il carattere dell'interfaccia (`interfaceFont` in `.sk_notes/app.json`;
  `interfaceFontFamily` di Obsidian viene ripreso). Il tema di base (scuro/chiaro) viene proposto solo quando il
  tema della community in uso ha entrambi gli aspetti.
- Nessun database (`.base`) in assoluto: l'app li esclude da ogni elenco (elenco dei file, ricerca, apertura
  rapida, grafo, Home) e non ne scrive, rinomina o copia mai uno (`backend/vault.js`, `isTableFile`). Restano
  nella cartella intatti, e le app di sincronizzazione e Git li trasportano così come sono. Incorporati in una
  nota sono un semplice titolo; un blocco `base` resta codice.
- La schermata iniziale spiega che cos'è un vault e che cos'è Markdown (aperta al primo avvio, a un tocco di
  distanza dopo); la pagina dei plugin della community dice una sola volta che cos'è un plugin.
- Parole più semplici in `web/locales/*.json` (sostituiscono le stringhe del PC): un breve significato tra
  parentesi dopo canvas, backlink, incorporamento, callout e tag; "Cerca un'azione" per la palette dei comandi;
  in italiano, "modello" per template.

## Correttore ortografico

Impostazioni → Editor → Controllo ortografico: disattivato, il correttore della tastiera del telefono, oppure il
correttore di sk_notes (`web/src/mobile/spell/`, `web/src/backend/routes-spell.js`). Del correttore di sk_notes
nell'APK c'è solo il codice di collegamento (`dist/spell-worker.js`, circa 57 KB): il motore (Hunspell compilato
per WebAssembly, npm `hunspell-wasm` 0.3.0) viene scaricato con la prima lingua e installato solo se ha lo
SHA-256 scritto in `routes-spell.js`; i dizionari (90 lingue, con la licenza mostrata per ciascuna) provengono
da un commit fisso di [wooorm/dictionaries](https://github.com/wooorm/dictionaries).
Si trovano nella memoria privata dell'app, non nel vault. Il correttore gira in un worker: sottolineatura
ondulata, suggerimenti al tocco, dizionario personale, correzione automatica facoltativa (solo correzioni quasi
certe; un Backspace subito dopo restituisce la parola digitata). Codice, link, tag, formule e frontmatter
vengono saltati.

## Aggiornamenti

A ogni avvio l'app chiede all'API pubblica di GitHub l'ultima release di questo repository
(`web/src/backend/routes-update.js`, una richiesta anonima). Se è più recente, compare una sola volta un avviso
con un pulsante **Aggiorna**; se viene ignorato non ricompare, ma un pulsante arancione "Aggiorna a …" resta in
fondo alle impostazioni. Entrambi aprono nel browser l'APK della release, che lo scarica e lo passa al programma
di installazione di Android.

## Una nuova app dalla 1.6.0

La chiave che firmava l'app fino alla 1.5.2 è andata persa, e Android aggiorna un'app solo con la stessa
chiave. Dalla 1.6.0 sk_notes è un'altra app per Android (`org.skorpion.sknotes2`, `APP_ID` in `build.sh`; il
pacchetto Java mantiene il suo nome), installata accanto alla vecchia (`org.skorpion.sknotes`). Finché la
vecchia c'è, una pagina a ogni avvio (`web/src/mobile/old-app.js`, `web/src/backend/routes-old-app.js`) si
scusa, trova i vault nella memoria del dispositivo (le loro impostazioni sono nella cartella, `.sk_notes`) e
propone di rimuovere la vecchia app. I vault nella cartella della vecchia app vengono copiati fino ad Android
10; da Android 11 nessuna app può leggerli, quindi la pagina spiega come portarli fuori come vault cifrato.
Nulla della vecchia app viene modificato; ciò che teneva per sé (lingua, indirizzo di SKAI, password di Git,
cronologia, permessi dei plugin) non si può leggere e va impostato di nuovo.

## Sincronizzazione con GitHub, GitLab o un altro server Git

Impostazioni → Sincronizzazione (proposta anche una volta nella Home). L'utente indica un sito, un nome e una
password o un token di accesso e sceglie un repository (o lascia che l'app ne crei uno privato); da quel momento
l'app esegue da sola commit, fetch, merge e push: all'avvio, poco dopo l'ultima modifica, a intervalli regolari,
quando torna in primo piano. Il repository è un normale repository: il PC usa le stesse note con Git, con il
plugin Git di Obsidian, con Foam o con Tolaria.

- GitHub accetta solo token di accesso (non la password dell'account): la schermata apre la pagina che ne crea
  uno. GitLab accetta un token, oppure la password di un account senza accesso in due passaggi.
- Codice: `web/src/backend/git-sync.js` (un ciclo, le regole di unione), `git-adapters.js` (file e rete per
  isomorphic-git, la libreria Git), `routes-sync.js` (configurazione, cosa viene conservato),
  `web/src/mobile/sync.js` (schermate e tempi).
- Le unioni non lasciano mai marcatori di conflitto e non perdono mai testo: righe diverse di una nota vengono
  unite; le stesse righe modificate due volte mantengono il testo del server e salvano quello di questo
  dispositivo come `Name (conflict <date>).md`; se uno elimina e l'altro modifica, il file viene mantenuto.
- I dati di Git sono nella memoria privata dell'app (non in una cartella `.git` dentro il vault); la password o
  il token è in `files/secrets`, cifrato con una chiave dell'Android Keystore (`Secrets.java`). Nessuno dei due
  è raggiungibile dai plugin della community, e il token viene aggiunto solo alle richieste verso quel
  repository.
- Non sincronizzati: `.trash/`, la disposizione di questo dispositivo (`.sk_notes/workspace-mobile.json`), i
  file sopra i 50 MB. Viene scritto un `.gitignore` quando il vault non ne ha uno.

## Tablet

Un tablet ha la disposizione del telefono (pannelli laterali, barra in basso, una nota alla volta, finestre di
dialogo come fogli): `body.is-phone` è impostato su ogni dispositivo, `body.is-tablet` aggiunge solo dimensioni
sulle finestre larghe (`web/src/mobile/device.js`). Leggere una nota usa tutta la larghezza su entrambi.

## Promemoria e widget

- Un promemoria è una riga che termina con `(@YYYY-MM-DD HH:MM)` (codice condiviso: `features/reminders.js`).
  La pagina passa al lato nativo ogni promemoria del vault aperto (`mobile.reminders` → `Reminders.java`), che li
  conserva per vault in `files/reminders.json` e imposta un allarme esatto per ciascuno (`USE_EXACT_ALARM`;
  reimpostato da `ReminderReceiver` dopo un riavvio, un aggiornamento o una modifica dell'orologio). L'allarme
  pubblica una notifica (canale "Promemoria"; Android 13+ chiede il permesso la prima volta che si imposta un
  promemoria); un tocco apre la nota alla riga (`sknotes://open?path=…&line=…`).
- Widget della schermata Home (`Widgets.java`): **Da fare** (tutti i promemoria, quelli in ritardo in rosso, un
  tocco apre la nota; `TodoWidget`, `TodoWidgetService`), **Nota** (una nota scelta quando si inserisce il
  widget, `NoteWidgetConfig`; il suo testo viene letto dal file del vault, quindi segue le modifiche fatte
  ovunque), **Grafo** (un'immagine che la pagina crea quando il grafo smette di muoversi, al massimo ogni 30 s;
  un tocco apre il grafo, `sknotes://graph`).
- I vault cifrati sono esclusi da notifiche e widget: le loro note non escono mai dall'app. Finché un vault del
  genere è aperto, i suoi promemoria si vedono comunque dentro l'app.
- Non ancora provato su un dispositivo reale (questa VM non ha un emulatore): vedi "Test" più avanti.

## Compilazione

    npm ci                 # una volta, nella radice del repository
    sh android/build.sh    # → android/dist/sk_notes-<version>.apk

Servono node, un JDK (17+), `zip` e l'Android SDK (build-tools e una piattaforma; `ANDROID_HOME`, di base
`~/android-sdk`). Niente Gradle. La versione è quella in `android/package.json`.

La prima compilazione crea la chiave di firma `~/.config/sk_notes-android/release.jks` (la password è in
`release.jks.pass` accanto). **Conserva entrambi**: Android installa un aggiornamento solo se è firmato con la
stessa chiave. Usa `SKN_KEYSTORE` / `SKN_KEYSTORE_PASS` per una chiave conservata altrove.

Installazione su un dispositivo con il debug USB: `adb install -r android/dist/sk_notes-<version>.apk`.

## Test

    cd android && npm test                 # parser e servizio del vault confrontati con quelli Python; sincronizzazione Git
                                           # con un vero server Git (git http-backend) e un vero Git
    node web/tests/harness/server.mjs --data /tmp/skn-bench    # la pagina in un browser desktop,
                                                               # con un sostituto del lato nativo

`web/tests/harness/shot.py` pilota quella pagina in Qt WebEngine con le dimensioni di un telefono o di un tablet.

## Note sul lato nativo

- La pagina si trova all'indirizzo `https://appassets.androidplatform.net/app/` (un nome riservato alle pagine
  contenute dentro le app; per essa non viene chiesto nulla alla rete) e i file del vault sotto `/vault/`. Ogni
  altro indirizzo viene rifiutato, a meno che un plugin attivo abbia il permesso `network`.
- Le schede web di un canvas mostrano il sito dentro la scheda: il backend indica l'host del sito
  (`net.allowFrame`) e solo i frame possono caricarlo. La pagina della scheda viene scaricata dal lato nativo, in
  modo che `X-Frame-Options` / `frame-ancestors` non lascino la scheda vuota.
- PDF: la WebView non ha un visualizzatore PDF; `/pdf/<path>` fornisce le pagine come immagini disegnate con
  `PdfRenderer` di Android (`web/src/mobile/pdf.js` le mostra nella vista PDF, negli incorporamenti e nelle
  schede del canvas).
- Ogni caricamento della pagina riceve una nuova chiave per `SkNative`, consegnata una sola volta al backend
  prima che parta qualunque plugin: i plugin della community non possono chiamare direttamente il lato nativo.
- Lingue: `web/locales/*.json` contengono le stringhe che esistono solo su Android; ogni lingua deve avere ogni
  chiave di `en.json` (altrimenti la compilazione si ferma). Come sul desktop, le traduzioni sono contrassegnate
  come "da rivedere".

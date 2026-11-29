# Template della community

I template che l'app sk_notes per Android propone quando si sceglie un template ("Modelli della community").
L'app contiene una copia di questa cartella e, quando questo repository è pubblico, legge quella aggiornata da
`https://raw.githubusercontent.com/Endrx2008/sk_notes/main/community/templates/`. *English: [README.md](README.md).*

Per aggiungerne uno: metti la nota in `<language>/<id>.md` e aggiungi una voce a `index.json`
(`id` deve essere univoco: `<id>-<language>`; `lang` è uno tra en, it, es, fr, de, pt, ru, zh-CN, ja).
I template possono usare `{{title}}`, `{{date}}`, `{{time}}` e `{{date:FORMAT}}`.

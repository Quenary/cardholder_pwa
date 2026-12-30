# Rapporto: cosa aggiunge questo fork a Cardholder PWA 1.20.0

## Funzioni

- **Persone**: filtro senza password in alto a destra; le carte senza persona sono di tutti.
- **Negozi vicini**: carte dei negozi entro il raggio scelto (anche scritto a mano) (OpenStreetMap), qualsiasi filiale, ricerca parziale del nome.
- **Loghi e colori** dal nome della tessera; catene italiane riconosciute, loghi sostituibili; coda se la quota logo.dev finisce.
- **Preferiti** in alto, su una riga che scorre; **tema** automatico, chiaro o scuro; dopo il salvataggio la carta si chiude.
- La ricerca della posizione riprova da sola e, se non riesce, lo dice e offre «Riprova».
- **Logo da un link**: immagine o sito, scaricato dal server (solo indirizzi pubblici).
- **Mappa**: si chiede un'area più larga del raggio e la si riusa finché ci si resta dentro (al massimo 2 ore, solo in memoria). Nessuno storico delle posizioni.
- **Lingue**: le nuove voci sono tradotte in tutte le 8 lingue dell'app.
- **Preferiti**: si possono espandere; il cuore c'è anche sui negozi vicini; in Impostazioni si sceglie se lasciarli anche nelle altre sezioni (predefinito sì).
- **Scheda del codice**: si chiude trascinandola verso il basso; toccando il codice si apre a tutto schermo; ogni carta ricorda se era invertita.
- **Note**, esportazione CSV/JSON, grafica in bianco e nero, scheda del codice adattata allo schermo.
- **Importazione** da Catima, Stocard, PDF di Klarna, Fidme, Voucher Vault, CSV/JSON.
- Nella scheda: **Scatta** apre la fotocamera, **Scegli le foto** la galleria.
- Se una foto non si legge, dopo pochi secondi l'app chiede di rifarla (limite di tempo sul riconoscimento del testo).
- **Carta da foto**: codice (QR, PDF417, Aztec, a barre) e nome del negozio con OCR locale, fino a 4 foto.
- **Carte in blocco**: fotocamera interna o scelta di più foto, una carta per foto.
- **Fotocamera in home**: apre subito la fotocamera per aggiungere una carta. Le carte in blocco stanno nel menu e nelle Impostazioni.
- **Carte doppie** (Impostazioni): stesso codice = stessa carta, si sceglie quale tenere (i dati mancanti passano su quella); stesso nome con codici diversi = carte diverse, con proposta di numerarle.
- **Foto delle carte**: conservate 30 giorni (da mai a per sempre, con «Elimina le foto»), senza dati EXIF; un tocco sulla miniatura le ingrandisce, per confrontare i dati letti.
- **Accesso** opzionale con Cloudflare Access verso un unico account condiviso.

## Verifiche

- Backend: 244 test, ruff e mypy. Frontend: build, lint e 303 test.
  Il test `qr-code.component` fallisce a volte e passa al rilancio.
- Prove in un browser con immagini e video generati: in blocco, fotocamera interna, spegnimento della camera.
- **Non provato**: fotocamera di un telefono vero, loghi stilizzati dal vivo, file veri di Stocard o Klarna.

## Limiti noti

- Il PDF di Klarna non contiene i nomi dei negozi: le carte entrano numerate.
- Se logo.dev è configurato, fino a tre parole lette sulla tessera vengono cercate lì.
- Nessun logo di terzi è incluso: i loghi arrivano da logo.dev, da un link o da un file.

## Configurazione

Tutte le chiavi stanno in variabili d'ambiente (vedi `.env.example`); nessuna è nel repository.

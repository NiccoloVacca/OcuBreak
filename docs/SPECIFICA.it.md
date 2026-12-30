# Specifica funzionale – OcuBreak (v0.1, bozza)

Questo documento descrive il comportamento atteso dell'applicazione. È la fonte di verità per l'implementazione e per i test. Versione inglese: [SPECIFICATION.md](SPECIFICATION.md). Le decisioni aperte sono elencate nella sezione 10.

## 1. Obiettivo

Un'applicazione desktop che ricorda e impone pause durante l'uso del computer, con due livelli:

- **Pausa obbligatoria**: blocca lo schermo con un overlay a schermo intero su tutti i monitor.
- **Pausa consigliata**: breve pausa (default 20 secondi ogni 20 minuti) con notifica, eventualmente bloccante.

Piattaforme: **Windows 10 e 11**, e **Linux con X11**. macOS in una fase successiva.

## 2. Stack tecnologico

- Python 3.11+, senza dipendenze Python esterne
- **Tkinter** (incluso in Python) per widget, menu impostazioni, popup di notifica e overlay di blocco
- **ctypes** per leggere l'inattività dall'estensione XScreenSaver di libX11 (nessuna libreria aggiuntiva)
- Configurazione in **TOML**, letta con `tomllib`. La scrittura usa un serializzatore minimale interno
- Test con **pytest**; la logica dei timer è separata dalla UI e testata senza schermo

Processi:
- **Processo persistente**: timer, widget, menu e impostazioni. È l'unico sempre in memoria.
- **Overlay di blocco**: processo separato, avviato solo durante la pausa e terminato alla fine.
- **Popup di notifica**: piccole finestre Tk, senza bordi, in basso a destra.

## 2.1 Piattaforme

Piattaforme supportate: **Windows 10 e 11**, e **Linux con X11**. Il supporto a macOS arriverà in una fase successiva.

La logica dei timer, la configurazione e l'interfaccia sono indipendenti dal sistema operativo. Le parti specifiche si trovano in `src/ocubreak/platforms/`:

| Funzione | Windows | Linux (X11) |
|---|---|---|
| Tempo di inattività | `GetLastInputInfo` via ctypes | estensione XScreenSaver via ctypes (libXss), se disponibile; altrimenti il conteggio non si ferma |
| Monitor | `EnumDisplayMonitors`, in pixel fisici (supporto DPI attivato all'avvio) | Xinerama, una finestra per schermo |
| File di configurazione | `%APPDATA%\ocubreak\config.toml` | `~/.config/ocubreak/config.toml` |
| Avvio automatico | script VBScript nella cartella Esplora Avvio dell'utente, che esegue `OcuBreak.exe` oppure `pythonw.exe -m ocubreak` | file `.desktop` in `~/.config/autostart/` |
| Riapertura | voce "OcuBreak" nel menu Start; un secondo avvio contatta la copia attiva via 127.0.0.1 | un secondo avvio contatta la copia attiva via 127.0.0.1 |
| Icona | `OcuBreak.ico` nell'eseguibile; PNG nella finestra | PNG nella finestra e nel file `.desktop` |
| Cattura dell'input durante la pausa | finestre a schermo intero in primo piano, una per monitor | cattura di tastiera e puntatore X11 |

Su Windows, Ctrl+Alt+Canc è gestito dal sistema e un'app normale non può bloccarlo. Il tasto Windows può ancora aprire il menu Start. Il blocco copre tutti gli schermi e cattura l'input per le finestre di OcuBreak. Il tasto d'emergenza resta sempre disponibile.

## 3. Impostazioni

Il menu impostazioni è una finestra con schede (tab). Ogni scheda raggruppa campi correlati.

### 3.1 Scheda "Pausa obbligatoria"

| Campo | Tipo | Default | Note |
|---|---|---|---|
| Preset | menu a tendina | 5 min every 60 | Opzioni: 15 min every 120, 5 min every 60, 5 min every 45, 10 min every 90, Custom |
| Durata ciclo (minuti) | numero | 60 | Attivo solo in "Personalizzato" |
| Durata pausa (minuti) | numero | 5 | Attivo solo in "Personalizzato" |
| Preavviso (minuti) | numero, da 1 a 10 | 2 | Anticipo con cui compare la notifica di preavviso |

### 3.2 Scheda "Pausa consigliata"

| Campo | Tipo | Default | Note |
|---|---|---|---|
| Attiva | interruttore | Sì | Se spenta, nessuna notifica consigliata |
| Intervallo (minuti) | numero | 20 | Personalizzabile |
| Durata pausa (secondi) | numero | 20 | Personalizzabile |

### 3.3 Scheda "Aspetto blocco"

| Campo | Tipo | Default |
|---|---|---|
| Colore testo del timer | selettore colore | bianco |
| Colore sfondo | selettore colore | nero |
| Adattamento | menu (riempi, adatta, affianca) | riempi |
| Messaggio personalizzato | testo | "Fissa un punto distante per almeno 20 secondi" (solo per pausa consigliata) |

### 3.4 Scheda "Scorciatoie"

| Campo | Default |
|---|---|
| Tasto di uscita d'emergenza dal blocco | Ctrl+Alt+Shift+Q (configurabile) |

### 3.5 Scheda "Avanzate"

| Campo | Tipo | Default |
|---|---|---|
| Rileva inattività | interruttore | Sì |
| Lingua | menu a tendina: English, Italiano | English |
| Soglia di inattività (minuti) | numero, attivo solo con "Rileva inattività" | 5 |
| Avvia OcuBreak all'accesso alla sessione | interruttore | Sì (su Windows e Linux) |
| Mostra il widget quando OcuBreak parte | interruttore | Sì |

Se "Rileva inattività" è disattivato, il conteggio non si ferma mai per inattività: utile per chi segue un corso ma vuole comunque le pause.

## 4. Interfaccia sempre disponibile

### 4.1 Menu

Accessibile dal pulsante ☰ del widget e dal clic destro. Voci con testo esteso, in quest'ordine:

1. Stato: "Attivo" oppure "Disattivato"
2. Prossima pausa obbligatoria tra: mm:ss
3. Prossima pausa consigliata tra: mm:ss
4. ---
5. Avvia pausa obbligatoria ora
6. Avvia pausa consigliata ora
7. Salta la prossima pausa (disponibile solo se il margine di rinvio basta)
7b. Richiedimelo tra… (disponibile solo se il margine di rinvio è sufficiente)
8. ---
9. Spegni / Riattiva
10. Impostazioni…
11. Nascondi widget
12. Esci

### 4.2 Widget timer

- Finestra piccola, senza bordi, sempre in primo piano, trascinabile.
- Due righe, in stile timer del telefono: "Obbligatoria  01:23:45" e "Consigliata  00:12:08".
- Si ferma visivamente durante le pause e mostra "In pausa".
- Pulsante ☰ visibile per il menu.
- Il widget si nasconde dal menu ("Nascondi widget").

### 4.3 Stato "Spento"

Con il pulsante "Spegni" tutti i timer si fermano e nessuna notifica o blocco viene mostrato. Il widget mostra "Disattivato". "Riattiva" riparte dal ciclo azzerato.

### 4.4 Riapertura senza comandi

- Su Windows il punto di accesso è la voce "OcuBreak" nel menu Start. Su Linux si avvia con il comando `ocubreak` da terminale. Un lanciatore nel menu applicazioni è previsto per una versione successiva.
- Se l'app è già in esecuzione, avviarla di nuovo non crea una seconda copia: la copia attiva mostra di nuovo il widget. Il meccanismo è una connessione locale su 127.0.0.1, con la porta scritta in un file accanto alla configurazione.
- Non esistono ancora comandi da terminale per avviare o fermare i timer. Sono previsti per una versione successiva.

## 5. Logica dei timer

### 5.1 Definizioni

- `T_M`: tempo residuo alla prossima pausa obbligatoria.
- `T_A`: tempo residuo alla prossima pausa consigliata.
- `P`: preavviso (minuti) prima della pausa obbligatoria.
- `D`: durata della pausa obbligatoria.
- `d = T_M` nel momento in cui `T_A` raggiunge zero.

### 5.2 Conteggio attivo

- I timer scorrono solo quando l'utente è attivo.
- Se "Rileva inattività" è attivo e non c'è input da mouse o tastiera per la soglia (default 5 minuti), i timer si fermano senza azzerarsi. Riprendono al primo input. Con "Rileva inattività" disattivato, i timer non si fermano mai per inattività.
- Durante una pausa (obbligatoria o consigliata) entrambi i timer sono congelati, come specificato sotto.

### 5.3 Pausa obbligatoria

- Parte quando `T_M` raggiunge zero, oppure quando l'utente la avvia manualmente o la conferma con "Blocca ora".
- Durata: `D`. Durante la pausa lo schermo è coperto dall'overlay, con countdown.
- Alla fine della pausa: **entrambi i timer si azzerano** (`T_M = M`, `T_A = intervallo consigliata`).
- Se è aperta una notifica di preavviso o consigliata, viene chiusa quando la pausa obbligatoria inizia.

### 5.4 Pausa consigliata

- Parte quando `T_A` raggiunge zero, salvo i casi di conflitto descritti in 5.5.
- Durata: durata configurata, default 20 secondi. Overlay con messaggio "Fissa un punto distante per almeno 20 secondi".
- Alla fine della pausa: **si azzera solo `T_A`**. `T_M` riprende a scorrere da dove era.
- Avvio manuale: stessa durata e stessa regola di azzeramento.

### 5.5 Conflitto tra pausa consigliata e obbligatoria

Quando `T_A` raggiunge zero si valuta `d`:

| Caso | Comportamento |
|---|---|
| `d ≤ 20 s` | Nessun preavviso e nessuna notifica consigliata. La pausa obbligatoria parte subito dopo. |
| `20 s < d ≤ P` | Compare una volta, quando il timer obbligatorio raggiunge `P`, una **notifica di preavviso** poco invasiva: "Pausa obbligatoria tra X minuti", con i pulsanti **Blocca ora**, **Aspetta**, **Richiedimelo tra…**, **Salta la prossima pausa**. Nessuna notifica consigliata in questo intervallo. |
| `d > P` | Compare la **notifica consigliata**, più visibile ma di dimensioni contenute, con i pulsanti **Blocca ora** (avvia la pausa consigliata da 20 s), **Salta la prossima pausa** (se il margine basta) e **Ignora**. |

Il preavviso dipende solo dal timer obbligatorio: scatta quando `T_M` arriva a `P`, una sola volta per ciclo, e si riarma dopo un rinvio. Il valore `P` è quello impostato nelle Impostazioni; la soglia dei 20 secondi è fissa.

- **Blocca ora** nel preavviso: avvia subito la pausa obbligatoria. Al termine, entrambi i timer si azzerano.
- **Aspetta**: chiude la notifica. Nessun effetto sui timer. La pausa obbligatoria partirà alla scadenza di `T_M`.

### 5.6 Salta la prossima pausa

- Disponibile nel preavviso, nella notifica consigliata e nel menu.
- Effetto: **entrambi i timer si azzerano** (`T_M = M`, `T_A = intervallo`). Nessuna pausa viene eseguita.
- Ritardo prodotto: `M − T_M`, cioè la differenza tra la nuova pausa e quella attesa.
- Il salto è consentito solo se la nuova pausa, a `tempo_continuo + M`, rispetta il tetto di 5.10.

### 5.7 Avvio manuale

- "Avvia pausa obbligatoria ora": come 5.3, con i timer azzerati alla fine.
- "Avvia pausa consigliata ora": come 5.4, si azzera solo `T_A` alla fine.
- In entrambi i casi, durante la pausa i timer sono congelati.

### 5.8 Uscita anticipata dalla pausa

- Lo sblocco avviene con il tasto d'emergenza configurato nelle Scorciatoie. Default: Ctrl+Alt+Shift+Q.
- Su X11 non esiste un equivalente standard di Ctrl+Alt+Canc. Ctrl+Alt+Backspace spesso è disattivato, quindi non è il default.
- Uscendo anticipatamente, la pausa conta come **completata**: i timer si azzerano come a fine pausa normale. Chi deve tornare al lavoro non viene penalizzato.
- Il sistema non deve mai diventare irraggiungibile: il blocco va sempre gestito in un processo che può essere terminato dal terminale (per esempio via SSH o TTY).

### 5.9 Rinvio

- "Richiedimelo tra x" sposta la pausa obbligatoria di `x` minuti attivi senza azzerare i timer. Vedi 5.10.
- "Salta la prossima pausa" invece riazzera i timer, come in 5.6.
- Il rinvio è consentito, ma non deve mai bloccare l'applicazione.

### 5.10 Tetto di lavoro continuo e margine di rinvio

- **Tetto**: il lavoro continuo non può superare `1,5 × M`. Si misura come tempo attivo dall'ultima pausa obbligatoria completata. I salti non azzerano questo conteggio.
- **Margine di rinvio**: `1,5 × M − tempo_continuo − T_M`. È quanto l'utente può ancora spostare la pausa. Non esiste un pool separato. Si ricarica a ogni pausa obbligatoria completata. Nel widget si mostra come "Rinvii rimasti: X min".
- **Richiedimelo tra x**: `x` va da 1 minuto al minimo tra `M/2` e il margine di rinvio. Sposta `T_M` di `+x`. La notifica di preavviso riappare quando `T_M` torna a `P`, cioè dopo `x` minuti attivi.
- **Salto**: consentito solo se `tempo_continuo + M ≤ 1,5 × M`, cioè se `tempo_continuo ≤ M/2`.
- Il rinvio è disponibile solo nel preavviso e nel menu. Nella notifica consigliata non compare.

## 6. Overlay di blocco

- Finestra a schermo intero su **tutti i monitor** contemporaneamente, sempre in primo piano.
- Impedisce l'uso del computer: intercetta mouse e tastiera (grab), ignora Alt+F4 e Esc.
- Mostra il countdown, il tipo di pausa e il messaggio configurato.
- Sfondo: colore scelto con il selettore colore, con anteprima. Non sono previsti sfondi immagine o video.
- Messaggio: testo personalizzato della pausa consigliata, fino a 140 caratteri. Se vuoto, si usa il messaggio standard.
- Consigli per gli occhi: durante ogni pausa compare un consiglio scelto a caso tra sei, mai lo stesso due volte di seguito. Cinque hanno una breve animazione GIF trasparente.
- Alla fine del countdown l'overlay si chiude e i timer seguono le regole della sezione 5.

## 7. Avvio e persistenza

- Avvio automatico all'accesso: su Windows con uno script in Esplora Avvio, su Linux con un file `.desktop` in `~/.config/autostart/`.
- Se "Mostra il widget quando OcuBreak parte" è disattivato, all'avvio la finestra resta ridotta a icona nella barra delle applicazioni.
- Dopo un riavvio il ciclo riparte da zero. Lo stato dei timer non viene salvato. Scelta che semplifica il codice.
- Configurazione in `~/.config/ocubreak/config.toml`.

## 8. Requisiti non funzionali

- Consumo di CPU trascurabile a riposo: nessun ciclo di polling più frequente di un secondo.
- L'overlay deve restare visibile anche se il computer è sotto carico.
- Tutto il codice di logica dei timer deve essere coperto da test automatici, con tempo simulato.

## 9. Fuori scope per la versione 0.1

- macOS (versione successiva)
- Wayland (non supportato)
- Statistiche di utilizzo
- Sincronizzazione tra più computer

## 10. Decisioni prese

1. Nessun pool separato. Il limite è il tetto di lavoro continuo a 1,5 × M. Salti e "Richiedimelo tra" consumano lo stesso margine.
1b. "Richiedimelo tra x": x da 1 a min(M/2, margine di rinvio).
2. Tasto d'emergenza di default: Ctrl+Alt+Shift+Q, configurabile.
3. Pausa obbligatoria interrotta: conta come completata.
4. Dopo un riavvio, il ciclo riparte da zero.
5. La notifica consigliata include anche "Salta la prossima pausa".

Restano da verificare sul campo: il consumo di memoria del processo persistente e il comportamento del grab di tastiera su diversi window manager.

## Suoni

Con `[sounds] enabled = true` (predefinito) l'app riproduce:

- una bolla morbida quando compare una notifica (preavviso o pausa consigliata);
- un conto alla rovescia da sveglia di 5 secondi, una volta sola, quando la pausa obbligatoria è a 5 secondi;
- un'onda quando inizia la pausa obbligatoria;
- un soffio leggero quando inizia la pausa consigliata.

I suoni sono file WAV generati da `packaging/make_sounds.py` (solo libreria standard) e inclusi nel pacchetto. Su Windows vengono riprodotti con `winsound`; su Linux con `paplay`, `pw-play` o `aplay`, se installato. Senza un lettore il suono è saltato senza errori. La voce che annuncia "pausa iniziata" non è inclusa.

## Guida al primo avvio

Alla prima apertura compare una finestra con nove pagine: benvenuto, widget, menu, pausa consigliata, pausa obbligatoria, rinvii e salti, uscita dalla pausa, impostazioni e suoni. Si chiude con Fine o con la X. Viene mostrata una sola volta: il flag `[interface] tutorial_done` resta salvato nel file di configurazione, e salvare le impostazioni non la riattiva.

## Controllo aggiornamenti

Con `[advanced] check_updates = true` (predefinito), all'avvio OcuBreak chiede a GitHub l'ultima release pubblicata e confronta il numero di versione. Se ce n'è una più recente, lo segnala una volta con una finestra e una voce in fondo al menu ☰, che apre la pagina della release. Non scarica né installa nulla. Non invia altri dati oltre alla richiesta. La modifica vale dal prossimo avvio.

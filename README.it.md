<p align="center">
  <img src="docs/banner.svg" alt="OcuBreak" width="720">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-0E3B43?logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/piattaforma-Windows%20%7C%20Linux%20X11-1B5E66">
  <img src="https://img.shields.io/badge/licenza-GPL--3.0-5EEAD4">
  <a href="https://ko-fi.com/niccolovacca"><img src="https://img.shields.io/badge/Ko--fi-sostieni-FF5E5B?logo=kofi&logoColor=white"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Italiano</b>
</p>

# OcuBreak

**Pause regolari al computer, imposte quando servono.**

Ore davanti allo schermo affaticano occhi, collo e postura, e un semplice avviso è facile da ignorare. OcuBreak mostra il conto alla rovescia alla prossima pausa e, quando arriva il momento, copre tutti i monitor con una schermata di pausa a schermo intero, così la pausa avviene davvero. Puoi sempre terminarla in anticipo con un tasto d'emergenza.

<p align="center">
  <img src="docs/images/widget.png" alt="Widget di OcuBreak con i conti alla rovescia" width="300">
</p>

<p align="center">
  <img src="docs/images/break-overlay-demo.gif" alt="Schermata della pausa obbligatoria con l'animazione del consiglio per gli occhi" width="640">
</p>

<p align="center">
  <img src="docs/images/heads-up-notice-demo.gif" alt="Preavviso prima della pausa obbligatoria" width="640"><br>
  <img src="docs/images/advisory-notice-demo.gif" alt="Notifica della pausa consigliata" width="640">
</p>

## Download

**[⬇ Scarica OcuBreak per Windows](https://github.com/niccolovacca/ocubreak/releases/latest/download/OcuBreak-windows.zip)**: l'ultima versione, senza bisogno di Python. Estrai lo zip ed esegui `OcuBreak.exe` dentro la cartella.

Windows può mostrare un avviso di SmartScreen perché il file non è ancora firmato: clicca **Ulteriori informazioni**, poi **Esegui comunque**. Su Linux, vedi [Installazione](#installazione).

> [!NOTE]
> Se il tuo antivirus segnala `OcuBreak.exe`, si tratta quasi certamente di un falso positivo. I file sono generati automaticamente dal codice sorgente pubblico da GitHub Actions, e i sistemi di analisi euristica spesso segnalano i programmi non firmati impacchettati con PyInstaller. Alcuni motori potrebbero continuare a segnalarlo finché la build non sarà firmata. Per verificare il download da te, confronta il suo SHA-256 con il file `OcuBreak-windows.zip.sha256` allegato alla release.

## Funzionalità

- **Pausa obbligatoria**: una schermata a tutto schermo su ogni monitor, con il conto alla rovescia.
- **Pausa consigliata**: una breve pausa ogni 20 minuti per default, con una notifica e un consiglio per riposare gli occhi, alcuni con una breve animazione.
- **Preavviso**: un avviso prima della pausa obbligatoria, con la possibilità di rinviarla o saltarla entro limiti sicuri.
- **Widget sempre visibile**: il tempo che manca a ogni pausa, con un menu.
- **Preset**: dalla regola polacca e tedesca (5 minuti ogni 60) a un programma personalizzato.
- **Lingue**: inglese (predefinito) e italiano, da cambiare in qualsiasi momento.
- **Rilevamento dell'inattività**: i timer si fermano quando smetti di usare tastiera e mouse, e puoi disattivarlo.
- **Suoni**: una bolla morbida per i preavvisi, un conto alla rovescia da sveglia 5 secondi prima della pausa obbligatoria e suoni delicati all'inizio delle pause. Si possono disattivare.
- **Avviso di aggiornamento**: all'avvio, OcuBreak controlla su GitHub se esiste una versione più recente e te lo segnala, senza scaricare nulla. Si può disattivare in Avanzate.
- **Guida al primo avvio**: un breve giro tra widget, menu, pause e impostazioni, mostrato una sola volta.
- **Nessuna dipendenza**: usa solo la libreria standard di Python.

> [!NOTE]
> **Stato: prima versione.** Le piattaforme supportate sono **Windows 10/11** e **Linux con X11**. Il supporto a macOS arriverà in seguito. Le funzioni sono implementate ma vanno ancora provate: segnala ciò che non funziona.

## Installazione

### Windows

Scarica `OcuBreak-windows.zip` dalla pagina [Releases](https://github.com/niccolovacca/ocubreak/releases), estrailo ed esegui `OcuBreak.exe` dentro la cartella. Tieni insieme tutta la cartella: il programma ha bisogno dei file accanto a sé. Windows potrebbe mostrare un avviso di SmartScreen, perché il file non è firmato: clicca su **Ulteriori informazioni**, poi su **Esegui comunque**.

Per l'eseguibile non serve installare Python.

### Linux e da sorgente

Ti servono Python 3.11 o superiore e Tkinter. Su Debian o Ubuntu:

```bash
sudo apt install python3 python3-venv python3-tk libxss1
```

Su Fedora servono `python3-tkinter` e `libXScrnSaver`. Su Arch servono `tk` e `libxss`. Wayland non è supportato: usa una sessione X11.

Poi:

```bash
git clone https://github.com/niccolovacca/ocubreak.git
cd ocubreak
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
ocubreak
```

Su Windows da sorgente, usa `py -3.12 -m venv .venv` e `.\.venv\Scripts\Activate.ps1`, poi `pip install -e .` e `ocubreak`.

## Primo avvio

1. Avvia OcuBreak. Il widget mostra il tempo che manca alle pause obbligatoria e consigliata.
2. Usa il pulsante ☰, o il clic destro sul widget, per avviare subito una pausa, saltare la prossima o aprire le impostazioni.
3. Scegli la lingua con i pulsanti **English / Italiano** sotto i timer.

Su Windows OcuBreak è anche nel menu Start. Riaprirlo mentre è in esecuzione riporta in primo piano il widget.

## Esempio

Con il preset predefinito, OcuBreak ti lascia lavorare per 60 minuti. Due minuti prima della pausa obbligatoria compare un preavviso con il tempo che manca, e puoi rinviarla entro i limiti descritti più sotto. Quando la pausa inizia, ogni monitor mostra il conto alla rovescia, un breve esercizio come "Metti a fuoco il dito" con la sua animazione, e il suggerimento per il tasto d'emergenza. Dopo cinque minuti lo schermo torna normale e i timer ripartono.

Per cambiare il programma e il messaggio della pausa consigliata, usa questo in `config.toml`:

```toml
[mandatory]
preset = "custom"
cycle_minutes = 90
break_minutes = 10

[advisory]
message = "Guarda fuori dalla finestra e sbatti lentamente le palpebre."
```

## Configurazione

Apri **Impostazioni** dal menu del widget. La scheda Avanzate contiene lingua, rilevamento dell'inattività, avvio con Windows e opzioni del widget:

<p align="center">
  <img src="docs/images/settings-advanced.png" alt="Scheda impostazioni Avanzate" width="420">
</p>

Le impostazioni sono salvate in:

```
~/.config/ocubreak/config.toml          (Linux)
%APPDATA%\ocubreak\config.toml          (Windows)
```

Esempio completo:

```toml
[interface]
language = "it"                # "en" oppure "it"

[mandatory]
preset = "polonia_germania"    # polonia_germania | italia | 5_su_45 | 10_su_90 | custom
cycle_minutes = 60             # usato solo con preset = "custom"
break_minutes = 5              # usato solo con preset = "custom"
notice_minutes = 2             # anticipo del preavviso

[advisory]
enabled = true
interval_minutes = 20
break_seconds = 20
message = ""                   # vuoto: il messaggio standard, fino a 140 caratteri

[lock]
text_color = "#FFFFFF"
background_color = "#000000"

[advanced]
idle_detection = true          # false: i timer non si fermano mai per inattività
idle_threshold_minutes = 5     # usato solo con idle_detection = true
show_widget_at_start = true    # false: all'avvio resta ridotto a icona nella barra

[sounds]
enabled = true                 # false: nessun suono
```

## Come funzionano i timer

- Con il rilevamento dell'inattività attivo (predefinito), i timer contano solo mentre usi il computer: dopo 5 minuti senza input da tastiera o mouse si fermano. Puoi disattivarlo per far contare il tempo sempre, per esempio mentre segui un corso.
- Una pausa obbligatoria completata azzera entrambi i timer.
- Una pausa consigliata completata azzera solo il proprio timer.
- Durante qualsiasi pausa i timer sono congelati.
- Puoi rinviare o saltare una pausa obbligatoria finché il lavoro continuo non raggiunge **1,5 × la durata del ciclo**. Con il preset predefinito (5 minuti ogni 60), il tratto più lungo senza pausa è di 90 minuti.

```mermaid
stateDiagram-v2
    [*] --> Lavoro
    Lavoro --> Consigliata: timer consigliata = 0
    Consigliata --> Lavoro: fine pausa (azzera solo il timer consigliata)
    Lavoro --> Preavviso: timer obbligatoria raggiunge il preavviso
    Preavviso --> Lavoro: "Aspetta" o "Richiedimelo tra…"
    Preavviso --> Obbligatoria: timer obbligatoria = 0 o "Blocca ora"
    Lavoro --> Obbligatoria: timer obbligatoria = 0
    Obbligatoria --> Lavoro: fine pausa (azzera entrambi i timer)
```

> [!NOTE]
> Le regole complete, con tutti i casi limite, sono in [docs/SPECIFICA.it.md](docs/SPECIFICA.it.md).

## Note sulla salute

Il preset predefinito è 5 minuti ogni 60, come riportato per Polonia e Germania. Il preset "15 min every 120" corrisponde alla regola generale per il lavoro al videoterminale in Italia, se il contratto non prevede diversamente. Verifica le regole che ti riguardano prima di affidartici.

La pausa consigliata di 20 secondi ogni 20 minuti è un consiglio diffuso in ambito oculistico, non un obbligo.

OcuBreak non sostituisce il parere di un medico o del medico competente.

## Uscire da una pausa

Durante una pausa puoi terminarla in anticipo con il tasto d'emergenza. Il default è **Ctrl+Alt+Shift+Q**. Un'uscita anticipata conta come pausa completata. Puoi anche tenere premuto per tre secondi il pulsante sullo schermo.

L'app non deve mai bloccare il computer in modo permanente. Se qualcosa va storto, puoi sempre terminare il processo da un altro terminale, per esempio via SSH o su una console virtuale (Ctrl+Alt+F3).

## Sviluppo

```bash
pip install -e ".[dev]"
pytest
```

Le animazioni per riposare gli occhi sono generate da `packaging/make_tip_animations.py`, che richiede Pillow. I GIF generati sono in `src/ocubreak/assets/tips/`. I suoni sono generati da `packaging/make_sounds.py`, che usa solo la libreria standard, e sono in `src/ocubreak/assets/sounds/`.

## Roadmap

- [x] Logica dei timer, con test
- [x] Widget e menu
- [x] Blocco a schermo intero su più monitor
- [x] Rinvio e salto
- [x] Avvio automatico
- [x] Interfaccia in italiano e inglese
- [x] Consigli per riposare gli occhi con animazioni
- [ ] Sfondi video
- [ ] Altre animazioni per gli esercizi
- [ ] Tasto d'emergenza configurabile
- [ ] Supporto macOS

## Sostieni il progetto

Se OcuBreak ti è utile, puoi sostenerne lo sviluppo su [Ko-fi](https://ko-fi.com/niccolovacca).

## Licenza

Distribuito con licenza [GNU General Public License v3.0](LICENSE). Puoi usare, studiare, modificare e ridistribuire il software. Le versioni modificate che distribuisci devono restare open source con la stessa licenza.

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

Applicazione desktop che ricorda di fare pause regolari e, quando serve, le impone con un blocco a schermo intero.

- **Pausa obbligatoria**: blocco a schermo intero su tutti i monitor, con countdown.
- **Pausa consigliata**: breve pausa periodica (default 20 secondi ogni 20 minuti), con notifica.
- **Widget**: conto alla rovescia sempre visibile fino alla prossima pausa.
- **Rinvio**: posticipa una pausa obbligatoria, entro un limite che tutela la salute.

> [!NOTE]
> **Stato: prima versione.** Le piattaforme supportate sono **Windows 10 e 11** e **Linux con X11**. Il supporto a macOS arriverà in una versione successiva. Le funzioni descritte sono implementate, ma vanno ancora provate: segnala ciò che non funziona.

## Requisiti

- Windows 10 o 11, oppure Linux con sessione X11 (Wayland non è supportato)
- Python 3.11 o superiore (non serve per l'eseguibile di Windows)
- Tkinter, di solito nel pacchetto `python3-tk`
- `mpv` (opzionale), per sfondi immagine o video

Su Debian o Ubuntu:

```bash
sudo apt install python3 python3-venv python3-tk libxss1 mpv
```

Su Fedora servono `python3-tkinter` e `libXScrnSaver`. Su Arch servono `tk` e `libxss`.

## Installazione

### Windows

Scarica `OcuBreak.exe` dalla pagina [Releases](https://github.com/niccolovacca/ocubreak/releases) e avvialo. Windows potrebbe mostrare un avviso di SmartScreen, perché il file non è firmato: clicca su **Ulteriori informazioni**, poi su **Esegui comunque**.

### Da sorgente (Windows e Linux)

```bash
git clone https://github.com/niccolovacca/ocubreak.git
cd ocubreak
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Avvio

Su Windows apri **OcuBreak** dal menu Start. Su Linux, dopo l'installazione, lancia `ocubreak` da terminale. Se è già in esecuzione, riaprirlo mostra di nuovo il widget.

Il widget ha un pulsante ☰ e un menu con il clic destro. Le voci sono scritte per esteso, per esempio "Avvia pausa obbligatoria ora" e "Salta la prossima pausa".

## Configurazione

Apri **Impostazioni** dal menu del widget. Le impostazioni sono salvate in:

```
~/.config/ocubreak/config.toml
```

Esempio:

```toml
[mandatory]
preset = "polonia_germania"  # polonia_germania | italia | 5_su_45 | 10_su_90 | custom
cycle_minutes = 60           # usato solo con preset = "custom"
break_minutes = 5            # usato solo con preset = "custom"
notice_minutes = 2           # anticipo della notifica di preavviso

[advisory]
enabled = true
interval_minutes = 20
break_seconds = 20

[lock]
text_color = "#FFFFFF"
background_color = "#000000"
background = ""              # percorso di un'immagine o di un video

[advanced]
idle_detection = true          # false: i timer non si fermano mai per inattività
idle_threshold_minutes = 5     # usato solo con idle_detection = true
show_widget_at_start = true    # false: all'avvio resta ridotto a icona nella barra
```

## Come funzionano i timer

- Con il rilevamento dell'inattività attivo (predefinito), i timer contano solo mentre usi il computer: dopo 5 minuti senza input da tastiera o mouse si fermano. Puoi disattivarlo nelle Impostazioni per far contare il tempo sempre, per esempio mentre segui un corso.
- Una pausa obbligatoria completata azzera entrambi i timer.
- Una pausa consigliata completata azzera solo il proprio timer.
- Durante qualsiasi pausa i timer sono congelati.
- Puoi rinviare o saltare una pausa obbligatoria finché il lavoro continuo non raggiunge **1,5 × la durata del ciclo**. Con il preset predefinito (5 minuti ogni 60), il tratto più lungo senza pausa è di 90 minuti.

```mermaid
stateDiagram-v2
    [*] --> Lavoro
    Lavoro --> Consigliata: timer consigliata = 0
    Consigliata --> Lavoro: fine pausa (azzera solo il timer consigliata)
    Lavoro --> Preavviso: timer consigliata = 0 e pausa obbligatoria entro il preavviso
    Preavviso --> Lavoro: "Aspetta" o "Richiedimelo tra…"
    Preavviso --> Obbligatoria: timer obbligatoria = 0 o "Blocca ora"
    Lavoro --> Obbligatoria: timer obbligatoria = 0
    Obbligatoria --> Lavoro: fine pausa (azzera entrambi i timer)
```

> [!NOTE]
> Le regole complete, con tutti i casi limite, sono in [docs/SPECIFICA.it.md](docs/SPECIFICA.it.md).

## Note sulla salute

Il preset predefinito è 5 minuti ogni 60, come riportato per Polonia e Germania. Il preset "italia" (15 minuti ogni 2 ore) corrisponde alla regola generale per il lavoro al videoterminale, se il contratto non prevede diversamente. Verifica le regole che ti riguardano prima di affidartici.

La pausa consigliata di 20 secondi ogni 20 minuti è un consiglio diffuso in ambito oculistico, non un obbligo.

OcuBreak non sostituisce il parere di un medico o del medico competente.

## Uscire da una pausa

Durante una pausa puoi terminarla in anticipo con il tasto d'emergenza impostato nelle Impostazioni. Il default è **Ctrl+Alt+Shift+Q**. Un'uscita anticipata conta come pausa completata.

L'app non deve mai bloccare il computer in modo permanente. Se qualcosa va storto, puoi sempre terminare il processo da un altro terminale, per esempio via SSH o su una console virtuale (Ctrl+Alt+F3).

## Sviluppo

```bash
pip install -e ".[dev]"
pytest
```

## Roadmap

- [ ] Logica dei timer, con test
- [ ] Widget e menu
- [ ] Blocco a schermo intero su più monitor
- [ ] Sfondi immagine e video
- [ ] Rinvio e salto
- [ ] Avvio automatico
- [ ] Supporto macOS

## Sostieni il progetto

Se OcuBreak ti è utile, puoi sostenerne lo sviluppo su [Ko-fi](https://ko-fi.com/niccolovacca).

## Licenza

Distribuito con licenza [GNU General Public License v3.0](LICENSE). Puoi usare, studiare, modificare e ridistribuire il software. Le versioni modificate che distribuisci devono restare open source con la stessa licenza.

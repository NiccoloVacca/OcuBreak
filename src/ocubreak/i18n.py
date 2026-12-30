"""Interface languages. English is the default; Italian is also available.

Every visible text is looked up by a key with t(). The language is set once at
startup from the configuration, and again whenever the user switches it.
"""

from __future__ import annotations

import re

LANGUAGES = {"en": "English", "it": "Italiano"}
DEFAULT_LANGUAGE = "en"

_current = DEFAULT_LANGUAGE

STRINGS: dict[str, dict[str, str]] = {
    # common
    "common.cancel": {"en": "Cancel", "it": "Annulla"},
    "common.confirm": {"en": "Confirm", "it": "Conferma"},
    "common.save": {"en": "Save", "it": "Salva"},
    "common.reset": {"en": "Reset", "it": "Ripristina"},
    "common.browse": {"en": "Browse…", "it": "Sfoglia…"},
    "common.remove": {"en": "Remove", "it": "Rimuovi"},
    "common.choose": {"en": "Choose…", "it": "Scegli…"},

    # widget
    "widget.mandatory": {"en": "Mandatory", "it": "Obbligatoria"},
    "widget.advisory": {"en": "Advisory", "it": "Consigliata"},
    "widget.on_break": {"en": "On break", "it": "In pausa"},

    # menu
    "menu.status": {"en": "Status: {status}", "it": "Stato: {status}"},
    "status.active": {"en": "active", "it": "attivo"},
    "status.off": {"en": "off", "it": "disattivato"},
    "status.on_break": {"en": "on break", "it": "in pausa"},
    "menu.mandatory_in": {"en": "Mandatory break in: {time}", "it": "Pausa obbligatoria tra: {time}"},
    "menu.advisory_in": {"en": "Advisory break in: {time}", "it": "Pausa consigliata tra: {time}"},
    "menu.start_mandatory": {"en": "Start mandatory break now", "it": "Avvia pausa obbligatoria ora"},
    "menu.start_advisory": {"en": "Start advisory break now", "it": "Avvia pausa consigliata ora"},
    "menu.turn_off": {"en": "Turn off", "it": "Spegni"},
    "menu.turn_on": {"en": "Turn on", "it": "Riattiva"},
    "menu.settings": {"en": "Settings…", "it": "Impostazioni…"},
    "menu.language": {"en": "Language", "it": "Lingua"},
    "menu.minimize": {"en": "Minimize", "it": "Riduci a icona"},
    "menu.quit": {"en": "Quit", "it": "Esci"},

    # buttons in the menu and in the notices
    "action.break_now": {"en": "Break now", "it": "Blocca ora"},
    "action.wait": {"en": "Wait", "it": "Aspetta"},
    "action.remind": {"en": "Remind me in…", "it": "Richiedimelo tra…"},
    "action.skip": {"en": "Skip the next break", "it": "Salta la prossima pausa"},
    "action.ignore": {"en": "Ignore", "it": "Ignora"},

    # notices
    "prompt.notice": {"en": "Mandatory break in {time}", "it": "Pausa obbligatoria tra {time}"},
    "prompt.advisory": {
        "en": "Time to look at a distant point for {seconds} seconds",
        "it": "Tempo di fissare un punto distante per {seconds} secondi",
    },

    # messages
    "msg.no_postpone": {"en": "No postponement is available right now.", "it": "Non ci sono rinvii disponibili."},
    "msg.settings_after_break": {
        "en": "The new times will apply at the end of the current break.",
        "it": "I nuovi tempi si applicheranno alla fine della pausa in corso.",
    },
    "msg.minutes_question": {"en": "How many minutes? (1 to {max})", "it": "Quanti minuti? (da 1 a {max})"},
    "msg.invalid_preset": {"en": "Invalid preset: {value}", "it": "Preset non valido: {value}"},
    "msg.whole_number": {"en": "{label}: enter a whole number", "it": "{label}: inserisci un numero intero"},
    "msg.color": {
        "en": "{label}: use the #RRGGBB format, for example #0E3B43",
        "it": "{label}: usa il formato #RRGGBB, per esempio #0E3B43",
    },
    "msg.invalid_language": {"en": "Invalid language: {value}", "it": "Lingua non valida: {value}"},

    # labels used in the messages above
    "label.cycle": {"en": "Cycle length", "it": "Durata ciclo"},
    "label.break": {"en": "Break length", "it": "Durata pausa"},
    "label.notice": {"en": "Heads-up", "it": "Preavviso"},
    "label.advisory_interval": {"en": "Advisory interval", "it": "Intervallo consigliata"},
    "label.advisory_break": {"en": "Advisory break length", "it": "Durata consigliata"},
    "label.text_color": {"en": "Text colour", "it": "Colore testo"},
    "label.background_color": {"en": "Background colour", "it": "Colore sfondo"},
    "label.idle": {"en": "Inactivity threshold", "it": "Soglia di inattività"},

    # timer engine messages, translated where they are shown
    "timer.break_running": {"en": "A break is already running.", "it": "C'è già una pausa in corso."},
    "timer.no_break_running": {"en": "No break is running.", "it": "Nessuna pausa è in corso."},
    "timer.postpone_during_break": {"en": "You cannot postpone during a break.", "it": "Non puoi rinviare durante una pausa."},
    "timer.already_due": {"en": "The mandatory break is already due.", "it": "La pausa obbligatoria è già prevista."},
    "timer.postpone_range": {
        "en": "The postponement must be between {low} and {high} seconds.",
        "it": "Il rinvio deve essere tra {low} e {high} secondi.",
    },
    "timer.skip_cap": {
        "en": "Skipping would exceed the continuous-work limit.",
        "it": "Saltare la pausa supererebbe il limite di lavoro continuo.",
    },

    # break overlay
    "overlay.mandatory_title": {"en": "Mandatory break", "it": "Pausa obbligatoria"},
    "overlay.advisory_title": {"en": "Advisory break", "it": "Pausa consigliata"},
    "overlay.mandatory_message": {"en": "Stand up, move, and look far away.", "it": "Alzati, muoviti e guarda lontano."},
    "overlay.advisory_message": {
        "en": "Look at a distant point for at least {seconds} seconds.",
        "it": "Fissa un punto distante per almeno {seconds} secondi.",
    },
    "overlay.exit_hint": {"en": "Ctrl+Alt+Shift+Q to exit", "it": "Ctrl+Alt+Shift+Q per uscire"},
    "overlay.hold_hint": {"en": "Hold for 3 seconds to exit", "it": "Tieni premuto 3 secondi per uscire"},

    # settings window
    "settings.title": {"en": "OcuBreak – Settings", "it": "OcuBreak – Impostazioni"},
    "tab.mandatory": {"en": "Mandatory break", "it": "Pausa obbligatoria"},
    "tab.advisory": {"en": "Advisory break", "it": "Pausa consigliata"},
    "tab.lock": {"en": "Break screen", "it": "Aspetto blocco"},
    "tab.shortcuts": {"en": "Shortcuts", "it": "Scorciatoie"},
    "tab.advanced": {"en": "Advanced", "it": "Avanzate"},
    "settings.preset": {"en": "Preset", "it": "Preset"},
    "settings.cycle": {"en": "Cycle length (minutes)", "it": "Durata ciclo (minuti)"},
    "settings.break": {"en": "Break length (minutes)", "it": "Durata pausa (minuti)"},
    "settings.notice": {"en": "Heads-up (minutes)", "it": "Preavviso (minuti)"},
    "settings.note_custom": {
        "en": "Cycle = work time between two mandatory breaks. Break = how long the screen is covered. "
              "A preset sets both: choose Custom to change them. Changing the times restarts the cycle.",
        "it": "Ciclo = tempo di lavoro tra due pause obbligatorie. Pausa = quanto dura lo schermo coperto. "
              "Un preset imposta entrambi: scegli Personalizzato per modificarli. Cambiare i tempi riavvia il ciclo.",
    },
    "settings.note_notice": {
        "en": "Heads-up = a small warning this many minutes before the mandatory break, with Break now, Wait, "
              "Remind me in… and Skip. If the break is less than 20 seconds away, no heads-up appears.",
        "it": "Preavviso = un piccolo avviso questi minuti prima della pausa obbligatoria, con Blocca ora, Aspetta, "
              "Richiedimelo tra… e Salta. Se la pausa è tra meno di 20 secondi, nessun preavviso.",
    },
    "settings.advisory_on": {"en": "Advisory break on", "it": "Pausa consigliata attiva"},
    "settings.interval": {"en": "Interval (minutes)", "it": "Intervallo (minuti)"},
    "settings.advisory_break": {"en": "Break length (seconds)", "it": "Durata pausa (secondi)"},
    "settings.advisory_message": {"en": "Custom message", "it": "Messaggio personalizzato"},
    "settings.note_advisory": {
        "en": "A short break reminder, such as looking far away for 20 seconds. A notification appears; "
              "press Break now to start it, Ignore to skip this one.",
        "it": "Un promemoria per una breve pausa, per esempio guardare lontano per 20 secondi. Compare una notifica: "
              "premi Blocca ora per iniziarla, Ignora per saltare questa.",
    },
    "settings.note_lock": {
        "en": "Colours of the full-screen break. Click a square to choose a colour, or type a hex code such as #FFFFFF. "
              "The preview shows the result.",
        "it": "Colori della pausa a schermo intero. Clicca un riquadro per scegliere un colore, oppure scrivi un codice "
              "esadecimale come #FFFFFF. L'anteprima mostra il risultato.",
    },
    "settings.note_advisory_message": {
        "en": "Leave empty to use the standard message. Up to 140 characters.",
        "it": "Lascia vuoto per il messaggio standard. Massimo 140 caratteri.",
    },
    "msg.message_too_long": {
        "en": "The custom message can be at most {max} characters.",
        "it": "Il messaggio personalizzato può avere al massimo {max} caratteri.",
    },
    "settings.emergency": {"en": "Emergency exit from the break", "it": "Uscita d'emergenza dalla pausa"},
    "settings.note_shortcut": {
        "en": "Ends a break early, and it counts as completed. The break screen also has a button to hold for 3 seconds. "
              "The shortcut is fixed for now; it will be editable in a later version.",
        "it": "Termina una pausa in anticipo, e conta come completata. La schermata di pausa ha anche un pulsante da tenere "
              "premuto per 3 secondi. La scorciatoia è fissa per ora; sarà modificabile in una versione successiva.",
    },
    "settings.detect": {"en": "Detect inactivity", "it": "Rileva inattività"},
    "settings.note_detect": {
        "en": "When on, the countdown pauses after the inactivity threshold below with no mouse or keyboard use. "
              "When off, the countdown never stops: useful if you are following a course but still want the breaks.",
        "it": "Se attivo, il conteggio si ferma quando non usi mouse né tastiera per la soglia qui sotto. "
              "Se lo disattivi, il conteggio non si ferma mai: utile se guardi un corso ma vuoi comunque fare le pause.",
    },
    "settings.idle_threshold": {"en": "Inactivity threshold (minutes)", "it": "Soglia di inattività (minuti)"},
    "settings.autostart": {"en": "Start OcuBreak when you sign in", "it": "Avvia OcuBreak all'accesso alla sessione"},
    "settings.note_autostart": {
        "en": "When on, OcuBreak starts by itself each time you sign in to Windows or Linux. "
              "When off, start it yourself from the Start menu or the applications menu.",
        "it": "Se attivo, OcuBreak parte da solo ogni volta che accedi a Windows o Linux. "
              "Se è disattivato, lo avvii tu dal menu Start o dal menu applicazioni.",
    },
    "settings.show_widget": {"en": "Show the widget when OcuBreak starts", "it": "Mostra il widget quando OcuBreak parte"},
    "settings.note_show": {
        "en": "When on, the widget appears as soon as OcuBreak starts. When off, OcuBreak starts minimized in the taskbar; "
              "the breaks still work. Starting OcuBreak again always brings the widget back.",
        "it": "Se attivo, il widget compare appena OcuBreak parte. Se è disattivato, OcuBreak parte ridotto a icona "
              "nella barra; le pause funzionano comunque. Riavviarlo mostra sempre di nuovo il widget.",
    },
    "settings.language": {"en": "Language", "it": "Lingua"},
    "settings.sounds": {"en": "Play sounds", "it": "Riproduci suoni"},
    "menu.sounds": {"en": "Play sounds", "it": "Riproduci suoni"},
    "settings.check_updates": {"en": "Check for new versions", "it": "Controlla nuove versioni"},
    "settings.note_check_updates": {
        "en": "When OcuBreak starts, it asks GitHub whether a newer version exists. Nothing is downloaded or installed, and the new version applies from the next start.",
        "it": "All'avvio, OcuBreak chiede a GitHub se esiste una versione più recente. Non scarica né installa nulla, e la modifica vale dal prossimo avvio.",
    },
    "overlay.error": {
        "en": "The break screen closed with an error (code {code}).\n\n{details}\n\nFull log: {log}",
        "it": "La schermata di pausa si è chiusa con un errore (codice {code}).\n\n{details}\n\nLog completo: {log}",
    },
    "overlay.error_no_details": {"en": "(no details were written)", "it": "(nessun dettaglio scritto)"},
    "update.menu": {"en": "New version {version}: download", "it": "Nuova versione {version}: scarica"},
    "update.popup": {
        "en": "OcuBreak {version} is available. Open the download page?",
        "it": "È disponibile OcuBreak {version}. Aprire la pagina di download?",
    },
    "settings.note_sounds": {
        "en": "Plays a bubble for notices, a 5-second alarm countdown before a mandatory break, a wave when it starts, and a soft breath for advisory breaks.",
        "it": "Riproduce una bolla per i preavvisi, un conto alla rovescia da sveglia 5 secondi prima della pausa obbligatoria, un'onda quando inizia e un soffio per le pause consigliate.",
    },
    "settings.note_language": {
        "en": "Applied when you save. You can also switch language from the widget.",
        "it": "Si applica al salvataggio. Puoi cambiare lingua anche dal widget.",
    },
    "tutorial.window": {"en": "OcuBreak – Guide", "it": "OcuBreak – Guida"},
    "tutorial.next": {"en": "Next", "it": "Avanti"},
    "tutorial.back": {"en": "Back", "it": "Indietro"},
    "tutorial.done": {"en": "Done", "it": "Fine"},
    "tutorial.counter": {"en": "{current} / {total}", "it": "{current} / {total}"},
    "tutorial.p1.title": {"en": "Welcome to OcuBreak", "it": "Benvenuto in OcuBreak"},
    "tutorial.p1.text": {"en": "OcuBreak reminds you to rest your eyes and move, and covers the screen when a break is due. This guide appears only once. Use Next to go through it.", "it": "OcuBreak ti ricorda di riposare gli occhi e muoverti, e copre lo schermo quando è ora di una pausa. Questa guida compare solo la prima volta. Usa Avanti per scorrerla."},
    "tutorial.p2.title": {"en": "The widget", "it": "Il widget"},
    "tutorial.p2.text": {"en": "It stays on screen with two countdowns: Mandatory is the time left to the full-screen break, Advisory is the time left to the short reminder. English and Italiano switch the language at any time.", "it": "Resta sullo schermo con due conti alla rovescia: Obbligatoria è il tempo che manca alla pausa a schermo intero, Consigliata è il tempo che manca al promemoria breve. English e Italiano cambiano lingua in qualsiasi momento."},
    "tutorial.p3.title": {"en": "The ☰ menu", "it": "Il menu ☰"},
    "tutorial.p3.text": {"en": "Click ☰, or right-click the widget, to start a break now, skip the next one, postpone a mandatory break, play or mute sounds, open Settings, change language, minimize or quit.", "it": "Clicca ☰, oppure fai clic destro sul widget, per avviare subito una pausa, saltare la prossima, rinviare una pausa obbligatoria, attivare o silenziare i suoni, aprire le Impostazioni, cambiare lingua, ridurre a icona o chiudere."},
    "tutorial.p4.title": {"en": "Short break reminder", "it": "Promemoria per la pausa breve"},
    "tutorial.p4.text": {"en": "Every 20 minutes by default, a notification suggests a short break, for example looking far away for 20 seconds. Break now starts it, Ignore skips this one.", "it": "Ogni 20 minuti per default, una notifica propone una pausa breve, per esempio guardare lontano per 20 secondi. Blocca ora la avvia, Ignora la salta questa volta."},
    "tutorial.p5.title": {"en": "Mandatory break", "it": "Pausa obbligatoria"},
    "tutorial.p5.text": {"en": "Shortly before it (2 minutes by default) a heads-up appears: Break now, Wait, Remind me in… or Skip the next break. When it starts, every monitor is covered with a countdown and an eye-rest tip.", "it": "Poco prima (2 minuti per default) compare un preavviso: Blocca ora, Aspetta, Richiedimelo tra… o Salta la prossima pausa. All'inizio ogni monitor viene coperto con un conto alla rovescia e un consiglio per gli occhi."},
    "tutorial.p6.title": {"en": "Postponing and skipping", "it": "Rinvii e salti"},
    "tutorial.p6.text": {"en": "You can postpone a mandatory break, or skip one per cycle, only while continuous work stays within 1.5 times the cycle length. After that the break starts on its own.", "it": "Puoi rinviare una pausa obbligatoria, o saltarne una per ciclo, solo finché il lavoro continuo resta entro 1,5 volte la durata del ciclo. Dopo, la pausa parte da sola."},
    "tutorial.p7.title": {"en": "Leaving a break early", "it": "Uscire da una pausa"},
    "tutorial.p7.text": {"en": "Press Ctrl+Alt+Shift+Q, or hold the on-screen button for 3 seconds. An early exit counts as a completed break.", "it": "Premi Ctrl+Alt+Shift+Q, oppure tieni premuto per 3 secondi il pulsante sullo schermo. Uscire in anticipo conta come pausa completata."},
    "tutorial.p8.title": {"en": "Settings", "it": "Impostazioni"},
    "tutorial.p8.text": {"en": "Mandatory break: preset, cycle, break length and heads-up. Advisory break: interval, length and custom message. Break screen: colours. Advanced: inactivity detection, startup with the system, widget at start, language and sounds.", "it": "Pausa obbligatoria: preset, ciclo, durata e preavviso. Pausa consigliata: intervallo, durata e messaggio personalizzato. Aspetto blocco: colori. Avanzate: rilevamento dell'inattività, avvio con il sistema, widget all'avvio, lingua e suoni."},
    "tutorial.p9.title": {"en": "Sounds", "it": "Suoni"},
    "tutorial.p9.text": {"en": "A bubble for notices, a 5-second alarm countdown before a mandatory break, a wave when it starts, and a soft breath for advisory breaks. You can mute them from the ☰ menu or in Advanced. Enjoy your breaks!", "it": "Una bolla per i preavvisi, un conto alla rovescia da sveglia 5 secondi prima della pausa obbligatoria, un'onda quando inizia e un soffio leggero per le pause consigliate. Puoi silenziarli dal menu ☰ o in Avanzate. Buone pause!"},
    # eye-rest tips shown during breaks
    "tip.far.title": {"en": "Look into the distance", "it": "Guarda lontano"},
    "tip.far.text": {"en": "Focus on something at least 6 metres away for 20 seconds.", "it": "Fissa un punto distante almeno 6 metri per 20 secondi."},
    "tip.finger.title": {"en": "Finger focus", "it": "Metti a fuoco il dito"},
    "tip.finger.text": {"en": "Hold a finger at arm's length, bring it slowly towards your nose until it blurs, then move it away. Repeat 5 times.", "it": "Tieni un dito a un braccio di distanza, avvicinalo lentamente al naso finché non si sfoca, poi allontanalo. Ripeti 5 volte."},
    "tip.blink.title": {"en": "Blink slowly", "it": "Sbatti le palpebre lentamente"},
    "tip.blink.text": {"en": "Close your eyes for a second, then open them. Repeat 10 times.", "it": "Chiudi gli occhi per un secondo, poi riaprili. Ripeti 10 volte."},
    "tip.eight.title": {"en": "Trace an eight", "it": "Disegna un 8 con lo sguardo"},
    "tip.eight.text": {"en": "Follow an imaginary figure eight lying on its side, slowly, with your head still.", "it": "Segui con lo sguardo un 8 immaginario steso di lato, lentamente, con la testa ferma."},
    "tip.sides.title": {"en": "Look side to side", "it": "Guarda a destra e a sinistra"},
    "tip.sides.text": {"en": "Move only your eyes between two points on the sides, without turning your head.", "it": "Muovi solo gli occhi tra due punti ai lati, senza girare la testa."},
    "tip.palm.title": {"en": "Palming", "it": "Palmi caldi"},
    "tip.palm.text": {"en": "Rub your palms together to warm them, cup them over your closed eyes and breathe slowly for 30 seconds.", "it": "Sfrega i palmi per scaldarli, appoggiali sugli occhi chiusi e respira lentamente per 30 secondi."},
    "preset.custom": {"en": "Custom", "it": "Personalizzato"},
}


def set_language(code: str) -> None:
    """Choose the language. Unknown codes fall back to English."""
    global _current
    _current = code if code in LANGUAGES else DEFAULT_LANGUAGE


def language() -> str:
    return _current


def t_in(code: str, key: str, **values) -> str:
    """The text for a key in a given language, with {placeholders} filled in."""
    entry = STRINGS.get(key)
    if entry is None:
        return key  # visible in the UI, so a missing key is easy to spot
    text = entry.get(code) or entry[DEFAULT_LANGUAGE]
    return text.format(**values) if values else text


def t(key: str, **values) -> str:
    """The text for a key in the current language."""
    return t_in(_current, key, **values)


_POSTPONE_RANGE = re.compile(r"postpone must be between (\d+) s and (\d+) s")
_TIMER_MESSAGES = {
    "a break is already running": "timer.break_running",
    "no break is running": "timer.no_break_running",
    "cannot postpone during a break": "timer.postpone_during_break",
    "the mandatory break is already due": "timer.already_due",
    "skipping would exceed the continuous-work cap": "timer.skip_cap",
}


def translate_timer_error(message: str) -> str:
    """Show a timer engine error in the current language."""
    match = _POSTPONE_RANGE.search(message)
    if match:
        return t("timer.postpone_range", low=match.group(1), high=match.group(2))
    key = _TIMER_MESSAGES.get(message)
    return t(key) if key else message

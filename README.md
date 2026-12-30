# MagentaTV One EPG (2. Generation)

**Version 0.2.0 – experimentelle Custom Integration für Home Assistant.**
Inoffizielles Projekt, nicht mit der Telekom verbunden. Es benötigt keine Telekom-Anmeldedaten.

## Neu in 0.2.0: EPG direkt im Home-Assistant-Dashboard

**Für bestehende Installationen: In HACS die neueste Version herunterladen, Home Assistant neu starten und das Dashboard neu laden (gegebenenfalls Strg+F5).**

1. Das gewünschte Dashboard öffnen → Bearbeiten → Karte hinzufügen.
2. **MagentaTV EPG** suchen und hinzufügen. Alternativ eine manuelle Karte mit diesem YAML anlegen:

```yaml
type: custom:magentatv-epg-card
hours: 3
rows: 20
```

Die Karte enthält eine scrollbare Programm-Zeitachse, Senderreihen, Suche, Jetzt, Zeitnavigation, Seitenwechsel, Sendungsdetails und bei zugeordneten Sendern die Umschaltfunktion. Am besten eine volle Dashboard-Breite verwenden.

Die Karte wird automatisch über die Integration geladen. Wenn sie nach dem Neustart und Neuladen nicht gefunden wird, unter Einstellungen → Dashboards → Ressourcen die JavaScript-Modul-URL `/magentatv_one_epg/static/epg-card.js?v=0.2.0` hinzufügen (ggf. erweiterter Modus).

Standardmäßig wird der deutsche öffentliche XMLTV-Feed von [FreeEPG](https://www.free-epg.de/countries/de) alle vier Stunden geladen. Es handelt sich nicht um das Telekom-eigene EPG oder die persönliche MagentaTV-Senderliste. Der Abruf erfolgt durch Home Assistant, der Anbieter erhält die üblichen Verbindungsdaten. Eine eigene XMLTV-Quelle kann festgelegt oder der Abruf deaktiviert werden. Ohne Senderliste wird der verfügbare EPG-Katalog angezeigt. Die XMLTV-ID eines Senders ist in den Sendungsdetails bzw. in der Senderzeile sichtbar.

**Keine Sendernummer ist voreingestellt:** Zum Anklicken und Umschalten die tatsächlichen Nummern der Box im Integrationsdialog zuordnen. In der Karte kann „Meine Sender“ dann auf diese Sender filtern.

## Was kann die Integration?

- EPG auf der Box öffnen, mit Pfeiltasten navigieren, OK/Zurück, Sendungsinfo, Home, Live-TV und Sender +/−.
- Sendernummern direkt per Aktion eingeben oder eine eigene Senderliste als Auswahl-Entität verwenden.
- EPG-Dashboard-Karte (XMLTV, standardmäßig FreeEPG Deutschland) mit Zeitachse und Sendungsdetails; zusätzlich Sensor für den zuletzt gewählten Sender und die Aktionen `get_guide` und `get_schedule`.
- Einrichtung über die HA-Oberfläche und anpassbare EPG-Tastenfolge.
- Keine Bildschirmspiegelung, kein IPTV-Streaming, keine Aufnahme-API, keine automatische Telekom-Senderliste und kein Auslesen der tatsächlich auf der Box laufenden Sendung.

Die Steuerung sendet Android-TV-Tasten über Home Assistants offizielle Integration **Android TV Remote**. Sie ist vom optionalen XMLTV-Abruf unabhängig. Die konkrete Tastenbelegung der MagentaTV One 2 ist nicht am Gerät getestet. Insbesondere GUIDE, TV, INFO oder die Zifferneingabe können je nach Firmware und App anders funktionieren. Es gibt keine Rückmeldung über die erfolgreiche Navigation oder den tatsächlich eingestellten Sender.

## Voraussetzungen

- Home Assistant 2025.6 oder neuer (angestrebte Mindestversion, nicht in einer laufenden HA-Instanz getestet).
- MagentaTV One (2. Generation) im selben erreichbaren Netzwerk.
- HA-Integration **Android TV Remote** installiert und mit der Box gekoppelt.
- Internetverbindung für den Standard-EPG oder optional eine eigene zulässige XMLTV-Quelle. Die Integration enthält keine EPG-Datenbank und keine Telekom-EPG-Schnittstelle.

## 1. Box koppeln und Tasten prüfen

1. Box einschalten, Home Assistant öffnen.
2. **Einstellungen → Geräte & Dienste → Integration hinzufügen → Android TV Remote**.
3. Box auswählen oder IP-Adresse angeben. Den angezeigten Kopplungscode eingeben.
4. Über **Entwicklerwerkzeuge → Aktionen** die Taste GUIDE testen (Entity-ID anpassen):

```yaml
action: remote.send_command
target:
  entity_id: remote.magenta_tv_one
data:
  command: GUIDE
```

Wenn die Programmübersicht nicht erscheint, zunächst prüfen, ob normale Tasten wie DPAD_DOWN oder BACK funktionieren und MagentaTV im Vordergrund ist. GUIDE ist der Android-Standard für die Programmübersicht (KEYCODE_GUIDE 172), kein bestätigter Telekom-spezifischer Code. Eine für deine Box funktionierende alternative Taste bzw. Tastenfolge lässt sich später in den Optionen eintragen. Treten nur bei GUIDE Probleme auf, kann die spezielle EPG-Taste der Box nicht über Android TV Remote verfügbar sein. Keine blinden Tastenfolgen automatisieren, solange der Ausgangsbildschirm nicht eindeutig ist.

## 2. Manuelle Installation (direkt aus diesem ZIP)

1. ZIP entpacken.
2. Den Ordner `custom_components/magentatv_one_epg` vollständig in das HA-Konfigurationsverzeichnis kopieren, sodass `/config/custom_components/magentatv_one_epg/manifest.json` existiert.
3. Home Assistant neu starten.
4. **Einstellungen → Geräte & Dienste → Integration hinzufügen → MagentaTV One EPG**.
5. Die gekoppelte Android-TV-Fernbedienung auswählen. EPG-Tastenfolge standardmäßig GUIDE; der Programmführer verwendet standardmäßig FreeEPG.

## 3. Über HACS installieren

1. In Home Assistant **HACS → Drei-Punkte-Menü → Benutzerdefinierte Repositories** öffnen.
2. Repository-URL `https://github.com/mksp1996/magentatv-one-epg` eintragen, Kategorie **Integration** auswählen und hinzufügen.
3. **MagentaTV One EPG** herunterladen.
4. Home Assistant neu starten.
5. Die Integration wie in Schritt 2 beschrieben über Geräte & Dienste hinzufügen.

Das Projekt ist eine experimentelle Integration, noch nicht im offiziellen HACS-Katalog gelistet oder in einer laufenden HA-Installation validiert.

## Senderliste und XMLTV konfigurieren

Im Einrichtungsdialog oder unter **Geräte & Dienste → MagentaTV One EPG → Konfigurieren** pro Sender eine Zeile einfügen:

```
1 | Das Erste | daserste.example
2 | ZDF | zdf.example
3 | RTL | rtl.example
```

Die Nummern und XMLTV-IDs sind ausschließlich illustrative Beispiele, keine bestätigte MagentaTV-Belegung! Deine tatsächlich in MagentaTV eingestellten Sendernummern und die `id`-Werte der `<channel>`-Elemente deiner XMLTV-Datei verwenden. Das letzte Feld kann leer bleiben, wenn keine EPG-Daten für einen Sender benötigt werden:

```
7 | Mein Sender |
```

- Quelle: Das Feld leer lassen für FreeEPG Deutschland oder eine vom eigenen EPG-Anbieter bereitgestellte HTTP(S)-URL eintragen. Kein Benutzername/Passwort in der URL. HTTPS empfohlen. Der Abruf kann über „EPG-Daten laden“ deaktiviert werden.
- Automatische Aktualisierung alle vier Stunden (FreeEPG) bzw. alle 30 Minuten (eigene XMLTV-URL), Darstellung der laufenden Sendung alle 30 Sekunden aktualisiert. Bis zu sieben Tage werden intern berücksichtigt; der Sensor zeigt bis zu acht aktuelle/kommende Sendungen an.
- XMLTV-Dateien bis 64 MiB, unkomprimiert und nach Dekompression. Zeitangaben ohne Zeitzonenoffset werden als UTC behandelt.
- Der Sensor zeigt ausschließlich die Programmplanung der letzten über diese Integration angeforderten Senderwahl. Wird über die Originalfernbedienung umgeschaltet, kann er davon nichts wissen. Bei neuem Start oder unklarem Senderwechsel über die Integration bleibt die Anzeige zunächst leer.
- Die Zifferntasten werden einzeln mit Pause (250 ms) gesendet. Bei Bedarf die Option „mit ENTER bestätigen“ einschalten. Für Sendernummern sollte Live-TV aktiv und der EPG geschlossen sein.

## Aktionen und Automatisierungen

```yaml
action: magentatv_one_epg.open_guide
```

```yaml
action: magentatv_one_epg.tune
data:
  number: 12
```

```yaml
action: magentatv_one_epg.get_schedule
data:
  number: 12
  limit: 8
response_variable: epg
```

Die vollständige Programmübersicht liefert zusätzlich:

```yaml
action: magentatv_one_epg.get_guide
data:
  hours: 3
  query: "ZDF"
  limit: 24
response_variable: guide
```

Wenn mehrere Integrationen eingerichtet wurden, die jeweilige Instanz im Aktionsdialog wählen bzw. `entry_id` im Datenfeld angeben. Die Senderwahl schickt den Befehl, bestätigt aber nicht den Empfang des Senders.

## Dashboard

Für die neue EPG-Karte ist die oben angegebene Konfiguration ausreichend. Unter `examples/dashboard.yaml` liegt zusätzlich ein YAML-Beispiel für native HA-Karten mit EPG-Buttons, Senderauswahl und Programmübersicht. Die beispielhaften Entity-IDs unbedingt durch die tatsächlich erzeugten IDs ersetzen. Ohne XMLTV die Markdown-Karte weglassen; ohne Senderliste auch die Senderauswahl weglassen.

## Problembehandlung

- Steuerung funktioniert nicht: Integration Android TV Remote direkt testen, Box einschalten und Verbindung prüfen.
- Senderwechsel falsch: eigene Sendernummern kontrollieren, Live-TV öffnen, ENTER-Option testen.
- XMLTV leer: EPG-Option aktivieren, Internetzugang oder eigene URL prüfen und etwas warten. Für die EPG-Karte ist keine Senderzuordnung erforderlich. Unter System → Protokolle nach „XMLTV-Abruf fehlgeschlagen“ suchen. Unbekannte oder veraltete Programme werden nicht erfunden.
- EPG-Taste funktioniert nicht: alternative nachweislich funktionierende Android-Taste bzw. Tastenfolge konfigurieren. Die App-/Firmware-Unterstützung muss auf dem realen Gerät geprüft werden.

## Tests

`python3 -m unittest discover -s tests -v` prüft Senderzuordnung, Ziffernfolgen, XMLTV-Auswertung, Zeitoffsets und Eingabevalidierung. Die neuen Guide-Tests prüfen Senderkatalog, Zeitfenster, Suche und Sendernummern. Eine vollständige Laufzeitprüfung in Home Assistant und auf der MagentaTV One 2 steht noch aus.

## Referenzen

- Android TV Remote: https://www.home-assistant.io/integrations/androidtv_remote/
- Android KeyEvent: https://developer.android.com/reference/android/view/KeyEvent#KEYCODE_GUIDE
- MagentaTV Sender sortieren: https://www.telekom.de/hilfe/geraete/magenta-tv/sender-sortieren
- HACS: https://hacs.dev/docs/publish/integration/

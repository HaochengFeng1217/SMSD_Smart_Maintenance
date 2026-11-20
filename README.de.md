# SMSD_Smart_Maintenance

<p>
<a href="README.md"><kbd>English</kbd></a>
<a href="README.de.md"><kbd><strong>Deutsch</strong></kbd></a>
<a href="README.zh-CN.md"><kbd>中文</kbd></a>
</p>

Smart Maintenance ist ein studentisches Zweierprojekt von **Haocheng Feng** und **Luca Siewecke**. Ziel ist es, anhand von AI4I-2020-Datensätzen das Risiko eines Maschinenausfalls zu erkennen und über einen IoT-Service darzustellen.

**Stand: Schritte 1–5 auf `feature/ml` abgeschlossen (20. November 2026).** Die tatsächliche Kaggle-CSV wurde analysiert und drei Modellfamilien wurden verglichen. Die vollständige Pipeline mit festgelegtem Schwellenwert ist lokal exportiert; siehe [ML-Einrichtung](ml/README.md) und [gemessene Phase-2-Ergebnisse](docs/ml-phase2-results.md). API-Modellintegration, MQTT-Validierung und Dashboard stehen noch aus. Scores sind nicht kalibriert und belegen keine reale Betriebszuverlässigkeit.

## Architektur

Wiedergabe von Datensätzen → Sensorsimulator → Mosquitto MQTT → Node-RED → HTTP-Vorhersage-API → Node-RED → ThingsBoard-Dashboard.

Bei der Wiedergabe werden unabhängige Datensätze abgespielt; es handelt sich nicht um eine reale Maschinenzeitreihe. ThingsBoard ist das vorgesehene Hauptdashboard. OPC UA wird im Bericht diskutiert, ist hier aber nicht implementiert.

## Zuständigkeiten (angestrebter Aufwand etwa 50:50)

| Bereich | Federführung | Gemeinsame Aufgaben |
| --- | --- | --- |
| EDA, Datenbereinigung, Features, ML-Training und -Evaluation, Vorhersage-API | Haocheng | Prüfung der Schnittstellenvereinbarung und Integration |
| Sensorsimulator, MQTT, Node-RED, ThingsBoard, Dashboard und Warnungen | Luca | Prüfung der Schnittstellenvereinbarung und Integration |
| Integration, Tests, Bericht, Folien und Demo | Beide | Ausgewogene Beiträge und gegenseitiges Review |

## Repository-Struktur

- `ml/`: API-Grundgerüst, Aufgabenübersicht für EDA und Training sowie Platzhalter für Notebooks und Modelle.
- `iot/`: Grundgerüst eines CSV-Replay-Simulators und Anleitungen zu MQTT, Node-RED und ThingsBoard.
- `docs/`: Projektplan, Anforderungen, Datenvertrag, Hinweise zur Reproduzierbarkeit und Berichtsgliederung.
- `data/`: Hinweise zur Datenherkunft sowie von Git ignorierte lokale Verzeichnisse für Rohdaten und verarbeitete Daten.
- `tests/`: Prüfungen für Datenvertrag, Simulator und API-Grundgerüst mit der Python-Standardbibliothek.

## Schnellstart (ohne Daten, Broker oder Modell)

Im Hauptverzeichnis des Repositorys mit Python 3.9 oder neuer ausführen. Python 3.11 ist als gemeinsame Teamumgebung vorgesehen:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m iot.simulator --example
python -m ml.predict_api
```

In einem weiteren Terminal:

```sh
curl http://127.0.0.1:8000/health
curl -i -H 'Content-Type: application/json' \
  --data-binary @docs/contracts/examples/sensor-input.json \
  http://127.0.0.1:8000/predict
```

`/health` meldet `model_ready: false`; eine gültige Anfrage an `/predict` liefert **503 MODEL_NOT_READY**. Es werden keine Vorhersagen erfunden. Ungültige Eingaben liefern den Status 422. Der Server dient als lokales Entwicklungsgrundgerüst und ist nicht für den Produktivbetrieb vorgesehen.

Für den optionalen MQTT-Publisher ist `python -m pip install -r iot/requirements.txt` erforderlich. Pakete für ML-Experimente sind separat in `ml/requirements.txt` aufgeführt; für die Prüfungen des Grundgerüsts werden sie nicht benötigt. Hinweise zu Einrichtung, Datenbeschaffung, Experimentprotokollen und Einschränkungen stehen unter [Reproduzierbarkeit](docs/reproducibility.md).

## Zusammenarbeit

Verwendet Branches wie `haocheng/ml-baseline` und `luca/iot-replay` und prüft Änderungen vor dem Zusammenführen gemeinsam. Stimmt Änderungen am Datenvertrag ab, bevor eine der beiden Seiten angepasst wird. Rohdaten, Zugangsdaten, lokale Umgebungsdateien und trainierte Modellartefakte dürfen nicht eingecheckt werden. `.env.example` dokumentiert lediglich die Variablennamen; tatsächliche Werte werden über die lokale Umgebung bereitgestellt. Eine automatische `.env`-Ladefunktion ist nicht enthalten.

Beginnt mit dem [Projektplan](docs/project-plan.md), den [Anforderungen](docs/requirements.md), dem [JSON-Datenvertrag](docs/data-contract.md) und den Aufgabenbeschreibungen für [ML](ml/README.md) und [IoT](iot/README.md). Die verlinkten Detaildokumente sind derzeit auf Englisch.

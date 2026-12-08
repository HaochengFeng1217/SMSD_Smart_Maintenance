# Smart Maintenance

<p>
<a href="README.md"><kbd>English</kbd></a>
<a href="README.de.md"><kbd><strong>Deutsch</strong></kbd></a>
<a href="README.zh-CN.md"><kbd>中文</kbd></a>
</p>

Ein Hochschulprojekt von **Haocheng Feng** und **Luca Siewecke** im Modul *Smart Services und -Devices* an der Hochschule Bielefeld. Die Demo spielt Sensordaten aus AI4I 2020 ab und zeigt die Modellergebnisse in ThingsBoard.

**Stand der Integration (9. Dezember 2026).** Lokale Tests einschließlich eines Starts mit neuen Docker-Volumes bestätigten Vorhersagen für niedriges und hohes Risiko, den Status `unavailable` bei ungültigen Eingaben oder API-Fehlern und die Wiederherstellung. Bleiben 15 Sekunden lang neue Sensordaten aus, meldet Node-RED einmal pro Unterbrechung den Status `stale`. Die Sensordiagramme zeigen einzelne Replay-Datenpunkte der letzten fünf Minuten. Die Hinweiskarte im Dashboard zeigt Modell- oder Dienstmeldungen an. Siehe [Integrationsnachweis](docs/integration-validation.md).

## Integrierte Demo starten

Die [Demo-Anleitung](docs/demo-runbook.md) beschreibt Vorbereitung, Import von Flow und Dashboard, gezielte CSV-Beispiele für niedriges und hohes Risiko, ungültige Eingaben, den Aktualitätsstatus und die Wiederherstellung. Die [IoT-Anleitung](iot/README.md) dokumentiert die per Digest fixierten Container-Images. Die [eigenständige ML-Demo](#ml-demo-starten) kann separat ausgeführt werden.

## Modellergebnisse

Der ausgewählte Random Forest verwendet sechs Modelleingaben sowie Temperaturdifferenz und mechanische Leistung. Modell und Schwellenwert wurden anhand des Validierungssatzes ausgewählt. Bei einem Schwellenwert von **0,23906** erzielte das Modell folgende Ergebnisse auf dem Testsatz mit 2.000 Datensätzen.

| Precision | Recall | F1 | Average Precision | Erkannte Ausfälle | Übersehene Ausfälle | Fehlalarme |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 83,58 % | 82,35 % | 82,96 % | 0,8821 | 56 von 68 | 12 | 11 |

AI4I 2020 besteht aus synthetischen Daten. Die Zielvariable beschreibt einen Ausfall im jeweiligen Datensatz. Die Scores sind unkalibriert. Details zur Aufteilung, zum Modellvergleich und zu den Grenzen der Übertragbarkeit stehen im [Versuchsbericht](docs/ml-phase2-results.md).

## ML-Demo starten

Die Demo verwendet Python 3.11.11 und [uv](https://docs.astral.sh/uv/getting-started/installation/). Für eine neue lokale Kopie:

```sh
git clone --branch integration/ml-iot https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git
cd SMSD_Smart_Maintenance
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt
```

Die [CSV-Datei herunterladen](ml/README.md#2-get-the-dataset) und unter `data/raw/ai4i2020.csv` ablegen. Anschließend das lokale Modell erzeugen und die API starten.

```sh
python -m ml.src.train
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

In einem zweiten Terminal zum Repository wechseln, dieselbe Umgebung aktivieren und die Demo ausführen.

```sh
curl -fsS http://127.0.0.1:8000/health
python -m ml.demo_client --limit 4
```

Die Statusantwort sollte `model_ready: true` enthalten. Der Client sendet vier Datensätze und prüft, ob die API eine ungültige Anfrage ablehnt. Bei laufendem Server steht die [interaktive API-Dokumentation](http://127.0.0.1:8000/docs) zur Verfügung. Der [ML-Leitfaden](ml/README.md) beschreibt die Tests, die Ausführung der Notebooks und die Modellartefakte.

## Architektur und Zuständigkeiten

| Ablauf | Datenpfad | Zuständig |
| --- | --- | --- |
| Eigenständige ML-Demo | AI4I-2020-CSV → HTTP-Democlient → FastAPI → Modellscore und Ausfallindikator | Haocheng |
| Integrierte lokale Demo | CSV-Replay → Mosquitto MQTT → Node-RED → FastAPI → Node-RED → ThingsBoard | Luca (IoT), Haocheng (API) |
| Projektabschluss | Integrationstests, Dokumentation und Präsentation | Beide |

Der [JSON-Vertrag v1](docs/data-contract.md) definiert die Schnittstelle. Der [API-Integrationsleitfaden](docs/api-integration.md) beschreibt Anfrage und Antwort, Maßeinheiten, Verfügbarkeit, Fehler und die Adressierung in Node-RED.

| Pfad | Inhalt |
| --- | --- |
| [`ml/`](ml/README.md) | Notebooks für Datenanalyse, Aufbereitung und Training, Modellexport, FastAPI und Democlient |
| [`iot/`](iot/README.md) | Docker-Konfiguration, MQTT-Replay, Node-RED-Flow und ThingsBoard-Dashboard |
| [`tests/`](tests/) | Tests für Datensatz, Modell, Simulator, Datenvertrag und API |
| [`data/`](data/README.md) | Ablage und Herkunft der Daten |
| [`docs/`](docs/) | [Projektplan](docs/project-plan.md), [Anforderungen](docs/requirements.md) und [Übergabe an Luca](docs/luca-handoff.md) |

ML-Änderungen erfolgen auf `feature/ml`. Änderungen am gemeinsamen JSON-Vertrag stimmen beide Projektmitglieder ab. Rohdaten, Zugangsdaten, lokale Umgebungen und trainierte Modelle bleiben außerhalb von Git.

<p align="center">
  <img src="docs/assets/readme-hero.svg" alt="Smart Maintenance | AI4I 2020 · Machine Learning · IoT" width="960" />
</p>

<p align="center">
  <a href="README.md"><kbd>English</kbd></a> &nbsp; <a href="README.de.md"><kbd><strong>Deutsch</strong></kbd></a> &nbsp; <a href="README.zh-CN.md"><kbd>中文</kbd></a>
</p>

<p align="center">
  <strong>Maschinenausfälle klassifizieren und Ergebnisse im vernetzten Wartungsdashboard anzeigen.</strong><br />
  Haocheng Feng &amp; Luca Siewecke · Hochschule Bielefeld · Smart Services und -Devices
</p>

<p align="center">
  <a href="docs/demo-runbook.md"><strong>▶ Demo-Anleitung</strong></a> &nbsp;·&nbsp; <a href="docs/integration-validation.md">Abnahmetests</a> &nbsp;·&nbsp; <a href="docs/ml-phase2-results.md">Modellbericht</a> &nbsp;·&nbsp; <a href="https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/workflows/ml-checks.yml?query=branch%3Aintegration%2Fml-iot">GitHub Actions</a>
</p>

<p align="center">
  <kbd>Python 3.11.11</kbd> &nbsp; <kbd>scikit-learn</kbd> &nbsp; <kbd>FastAPI</kbd> &nbsp; <kbd>MQTT</kbd> &nbsp; <kbd>Node-RED</kbd> &nbsp; <kbd>ThingsBoard</kbd>
</p>

> [!IMPORTANT]
> **Präsentationsprototyp · 9. Dezember 2026.** Das Gesamtsystem hat lokale Ende-zu-Ende-Tests einschließlich eines Starts mit neuen Docker-Volumes bestanden. Die Probe auf dem tatsächlichen Präsentationsrechner steht noch aus.

## Überblick

Smart Maintenance ist ein studentisches Zweierprojekt. Es spielt synthetische Maschinendatensätze aus AI4I 2020 ab, klassifiziert Ausfälle im jeweiligen Datensatz und überträgt Prognosestatus und Sensordaten an ein IoT-Dashboard.

- **Machine Learning:** ausgeführte EDA, Aufbereitung ohne Datenleckage, Feature Engineering, Vergleich von Random Forest und logistischer Regression, gespeicherte Pipeline und FastAPI-Inferenz.
- **IoT:** Python-CSV-Replay, Mosquitto MQTT, Node-RED und ThingsBoard-Dashboard für Sensoren und Risiken.
- **Fehlerbehandlung:** ungültige Eingaben, Dienstausfälle, Duplikate und veraltete Telemetrie werden berücksichtigt; eine fehlgeschlagene Vorhersage wird nie als geringes Risiko angezeigt.

## Systemarchitektur

<p align="center">
  <img src="docs/assets/architecture.svg" alt="AI4I CSV replay → Mosquitto MQTT → Node-RED → FastAPI model → Node-RED → ThingsBoard" width="960" />
</p>

Der gemeinsame JSON-Vertrag v1 definiert sechs Modelleingaben sowie Geräte- und Zeitmetadaten; die Einheiten sind Kelvin, rpm, Nm und min. Node-RED sendet die Anfrage an FastAPI und überträgt das Ergebnis als Telemetrie an ThingsBoard. Die eigenständige ML-Demo kommt ohne MQTT-Stack aus.

[Sensorvertrag](docs/data-contract.md) · [API-Integrationsleitfaden](docs/api-integration.md) · [IoT-Anleitung](iot/README.md)

## Modellbewertung

**10.000 Datensätze · 339 Ausfälle (3,39 %) · stratifizierte Aufteilung 60/20/20 (Seed 42).** Der ausgewählte ungewichtete Random Forest verwendet sechs Eingaben sowie Temperaturdifferenz und mechanische Leistung. Der Schwellenwert **0,23906** wurde auf dem Validierungssatz, nicht auf dem zurückgehaltenen Testsatz, gewählt.

<p align="center">
  <img src="docs/assets/model-evaluation.svg" alt="Held-out 2000 records: F1 82.96%, precision 83.58%, recall 82.35%, average precision 0.8821; confusion matrix TN 1921, FP 11, FN 12, TP 56." width="960" />
</p>

**Zurückgehaltener Testsatz (n = 2.000):** Precision **83,58 %** · Recall **82,35 %** · F1 **82,96 %** · AP **0,8821**. Von 68 tatsächlichen Ausfällen wurden 56 erkannt und 12 übersehen; es gab 11 Fehlalarme.

**[Versuchsbericht, Konfusionsmatrix und Grenzen lesen →](docs/ml-phase2-results.md)**

**Notebooks:** [EDA](ml/notebooks/EDA.ipynb) · [Datenaufbereitung](ml/notebooks/02_preprocessing.ipynb) · [Modelltraining](ml/notebooks/03_model_training.ipynb)

## Szenarien der Live-Demo

<p align="center">
  <img src="docs/assets/dashboard-preview.png" alt="Realer ThingsBoard-Screenshot: Prognose ok, hohes Risiko, Modellwarnung und Replay-Diagramme für Drehmoment, Werkzeugverschleiß und Temperatur" width="960" /><br />
  <sub>Tatsächliches lokales ThingsBoard-Dashboard, 9. Dezember 2026 · CSV-Replay mit hohem Risiko (Position 50) · Ausschnitt aus der Demo mit unabhängigen synthetischen Datensätzen.</sub>
</p>

Die folgenden Fälle wurden beim lokalen abschließenden Abnahmetest beobachtet. Die beispielhaften Modellscores sind unkalibrierte Klassifikatorwerte, keine betrieblichen Ausfallwahrscheinlichkeiten.

| Szenario | Prognosestatus / Risiko | Beobachtetes Verhalten |
| --- | --- | --- |
| CSV-Position 0 | `ok` / `low` | Score 0; Sensorupdate |
| CSV-Position 50 | `ok` / `high` | Score 0,95736; Modellwarnung |
| Negatives Drehmoment | `unavailable` / `unavailable` | HTTP 422; ungültiger Messwert nicht gespeichert |
| Kein gültiger neuer Datensatz für ≥15 s | `stale` / `stale` | Nur Statusupdate; alte Messzeitstempel unverändert |
| Neuer Datensatz nach Wiederherstellung | `ok` / `high` | Aktuelle Vorhersage wieder verfügbar |

## Projekt starten

Den überprüften Integrationsbranch klonen (nicht das Startergerüst):

```sh
git clone --branch integration/ml-iot https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance.git
cd SMSD_Smart_Maintenance
```

Die Demo-Anleitung führt durch Docker, Gerätezuordnung in ThingsBoard sowie den Import des Node-RED-Flows und Dashboards. Die eigenständige ML-Demo funktioniert auch ohne Docker.

**[Demo-Anleitung →](docs/demo-runbook.md)**

**1. Python vorbereiten** — Python 3.11.11 und [uv](https://docs.astral.sh/uv/getting-started/installation/).

```sh
uv python install 3.11.11
uv venv --python 3.11.11 .venv
source .venv/bin/activate
uv pip sync ml/requirements.lock.txt
uv pip install -r ml/requirements-api.lock.txt -r iot/requirements.txt
uv pip check
```

**2. Daten und Modell vorbereiten** — [Original-CSV herunterladen](ml/README.md#2-get-the-dataset) unter `data/raw/ai4i2020.csv` speichern. Das überprüfte lokale Modell mit passenden Metadaten wiederverwenden, falls vorhanden; sonst mit der Original-CSV trainieren. FastAPI in Terminal A starten.

```sh
python -m ml.src.train
python -m uvicorn ml.api:app --host 127.0.0.1 --port 8000
```

**3. Inferenz prüfen** — in Terminal B im Projektverzeichnis `.venv` aktivieren und ausführen:

```sh
curl -fsS http://127.0.0.1:8000/health
python -m ml.demo_client --limit 4
```

Die Statusantwort muss `model_ready: true` enthalten. Der Client sendet echte Datensätze und prüft ungültige Eingaben. Bei laufender API steht die [interaktive API-Dokumentation](http://127.0.0.1:8000/docs) bereit.

**4. Integrierte Demo** — Dienste gemäß der [Demo-Anleitung](docs/demo-runbook.md) konfigurieren und starten. Wenn Broker, importierter Flow, Dashboard und API bereit sind, die vorbereitete Sequenz in Terminal B veröffentlichen:

```sh
python -m iot.demo_replay --case sequence --include-invalid --delay 4 --idle-seconds 20 --publish
```

Das lokale Dashboard zeigt Risiko und Hinweise; eine Pause von 20 Sekunden prüft den Aktualitätsstatus. Einzelfälle, Wiederherstellung und Beenden sind in der Anleitung beschrieben.

## Repository erkunden

| Bereich | Pfad | Inhalt |
| --- | --- | --- |
| Datenanalyse | [`ml/notebooks`](ml/notebooks) | Ausgeführte EDA-, Aufbereitungs- und Trainingsnotebooks |
| Modell & API | [`ml/README.md`](ml/README.md) | Reproduktion, gespeicherte Pipeline und Vorhersagedienst |
| IoT | [`iot/README.md`](iot/README.md) | MQTT-Replay, fixierte Docker-Images, Node-RED und ThingsBoard |
| Tests | [`tests`](tests) | Prüfungen für Daten, Simulator, Modell, Vertrag und API |
| Dokumentation | [`docs`](docs) | Architektur, Anforderungen, Abnahme und Präsentation |
| Datenherkunft | [`docs/data-provenance.md`](docs/data-provenance.md) | Datenquelle, SHA-256 und ursprüngliche Lizenz |

## Team und Zuständigkeiten

| Verantwortlich | Hauptbeitrag |
| --- | --- |
| Haocheng Feng | EDA, Aufbereitung, Feature Engineering, Machine Learning und FastAPI |
| Luca Siewecke | Sensor-Replay, MQTT, Node-RED und ThingsBoard-Dashboard |
| Beide | Integration, Tests, Dokumentation und Präsentation |

Entwicklungsbranches: [`feature/ml`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/feature/ml) · [`feature/iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/feature/iot) · [`integration/ml-iot`](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/tree/integration/ml-iot). Änderungen am gemeinsamen Vertrag werden gemeinsam geprüft.

## Verifikation und Grenzen

**9. Dezember 2026 — auf einem lokalen Apple-Silicon-Mac verifiziert.** Die Ende-zu-Ende-Tests umfassten auch ungültiges JSON, Duplikate, API-Ausfall, eine Anfrage-Zeitüberschreitung nach etwa fünf Sekunden sowie Broker-Unterbrechung und Wiederherstellung. Der Start mit neuen Docker-Volumes, neuem Gerät und neuer fixierter Python-Umgebung war erfolgreich.

| Prüfung | Ergebnis |
| --- | --- |
| Python-Tests (echtes Modellartefakt) | **51 bestanden** |
| Node-RED-Flow-Tests | **20/20 bestanden** |
| GitHub Actions (verifizierter Lauf) | **50 bestanden**, 1 absichtlich übersprungen (ohne lokale Artefakte); Flow-Tests bestanden |

[Abnahmeprotokoll](docs/integration-validation.md) · [Verifizierter CI-Lauf](https://github.com/HaochengFeng1217/SMSD_Smart_Maintenance/actions/runs/48184575057) · [Abnahmecheckliste](docs/requirements.md) · [Dokumentation der KI-Unterstützung](docs/ai-assistance.md)

> [!NOTE]
> **Geltungsbereich.** Ein lokaler studentischer Prototyp für ein Gerät mit unabhängigen synthetischen Datensätzen; keine echte Maschinenzeitreihe, kein produktives Alarmsystem, keine Restlebensdauerschätzung und keine kalibrierte Wahrscheinlichkeit. Der Aktualitätswächter benötigt funktionierende Node-RED- und ThingsBoard-Dienste. Probe auf dem Präsentationsrechner und formale Kursabgaben müssen noch bestätigt werden. Rohdaten, lokale Modellartefakte, Zugangsdaten und Umgebungen bleiben außerhalb von Git. OPC UA ist ein Diskussionsthema, nicht implementiert.

---

<p align="center"><sub>Entwickelt für Smart Services und -Devices · Hochschule Bielefeld</sub></p>

# Coop Tracker

Doplněk (aplikace) pro Home Assistant. Sleduje kameru v kurníku a hlásí, zda jsou
slepice na bidle. Vše běží lokálně, obraz neopouští váš Home Assistant.

| Stav `sensor.coop_tracker_roost` | Význam |
| --- | --- |
| `all` | všechny slepice jsou v zóně |
| `some` | v zóně je aspoň jedna, ale ne všechny |
| `none` | v zóně není žádná |
| `unavailable` | kamera nebo doplněk nefunguje, výsledek není znám |

Další senzory: `hens_in_zone` a `hens_visible` (počty).

Návod k použití je v [DOCS.md](coop_tracker/DOCS.md), další vývoj v [plánu](docs/PLAN.md).

## Instalace

Potřebujete Home Assistant OS (nebo Supervised) na `amd64` či `aarch64`, kameru
přidanou v HA a doplněk Mosquitto broker s integrací MQTT.

1. **Nastavení → Aplikace (Doplňky) → Obchod → ⋮ → Repozitáře**
2. Vložte `https://github.com/TyrKysS/ha-coop-tracker`
3. Nainstalujte **Coop Tracker** a spusťte ho. První sestavení trvá několik minut.

### Dokud je repozitář soukromý

Home Assistant se k soukromému repozitáři bez přihlášení nedostane. Možnosti:

- **Token v adrese.** Na GitHubu vytvořte *fine-grained token* jen pro tento
  repozitář s právem *Contents: Read-only* a vložte
  `https://TyrKysS:TOKEN@github.com/TyrKysS/ha-coop-tracker`.
  Token se v HA uloží čitelně, proto mu nedávejte širší práva.
- **Ruční kopie.** Složku `coop_tracker` nakopírujte přes Sambu do sdílené složky
  pro lokální doplňky (`addons`). Objeví se v obchodě mezi lokálními.

## Vyzkoušení na videu, bez Home Assistantu

```sh
uv venv -p 3.13 .venv
uv pip install -r coop_tracker/requirements.txt 'opencv-python>=5'
.venv/bin/python tools/preview.py video.mp4      # nebo 0 = webkamera, rtsp://…
```

Zónu nakreslíte tažením myši přímo do obrazu. Mezerník pozastaví video, `+`/`-` mění
práh detekce, `c` smaže zónu, `q` ukončí. S `--expected 5` zadáte počet slepic.
Náhled ukazuje okamžitý stav, doplněk navíc čeká na několik shodných kontrol.

## Snímky pro dotrénování

```sh
.venv/bin/python tools/dataset.py prepare video.mp4 --hens 4
.venv/bin/python tools/dataset.py check
```

První příkaz vybere snímky a předkreslí rámečky, druhý je ukáže ke kontrole.
Snímky zůstávají ve složce `data/`, kterou git ignoruje.

## Vývoj

```sh
uv venv -p 3.13 .venv
uv pip install -r coop_tracker/requirements.txt pytest
.venv/bin/pytest
```

Spuštění mimo HA, proti vaší instanci (token vytvoříte v HA ve svém profilu):

```sh
cd coop_tracker && mkdir -p ../data
COOP_DEV=1 DATA_DIR=../data HA_URL=http://homeassistant.local:8123 \
  SUPERVISOR_TOKEN=... ../.venv/bin/python -m coop
```

UI pak běží na http://localhost:8099. `COOP_DEV` vypíná kontrolu přístupu, v síti
ho nenechávejte zapnutý. MQTT nastavíte v `data/options.json` (`mqtt_host` atd.).

Při vydání zvyšte `version` v `coop_tracker/config.yaml`, jinak HA aktualizaci nenabídne.

Model: D-FINE-M / Objects365, Apache-2.0, viz [NOTICE](coop_tracker/model/NOTICE.md).

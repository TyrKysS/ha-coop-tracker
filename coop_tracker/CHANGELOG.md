# Changelog

## 0.5.0

- You can set the hours when the hens are watched. Outside them the app downloads nothing from
  the camera and the state is `Unknown`. Without the hours it watches all the time, as before.

*Česky:* Jde nastavit čas, kdy se slepice sledují. Mimo něj doplněk z kamery nic nestahuje a stav
je `Neznámý`. Bez nastaveného času sleduje pořád, stejně jako dosud.

## 0.4.0

- You can upload your own detection model in the web interface. It is kept when the app is
  updated, and you can return to the default model at any time.
- **The default model is again the original one**, not the one trained on a single coop. The
  default detection threshold for new installations is therefore 20 % again. If you update from
  an older version, upload your own model or lower *Detection threshold* to about 20 %, and
  check the counts before you let the app control a door.

*Česky:* Ve webovém rozhraní jde nahrát vlastní model. Aktualizace doplňku ho nesmaže a kdykoli
se můžete vrátit k výchozímu. **Výchozí je znovu původní model**, ne ten dotrénovaný v jediném
kurníku, a nové instalace proto mají výchozí citlivost zase 20 %. Po aktualizaci ze starší verze
nahrajte vlastní model, nebo snižte *Citlivost detekce* asi na 20 %, a než doplňku svěříte
dvířka, zkontrolujte počty.

## 0.3.1

- The detector was trained on 70 more pictures from a second day. It no longer takes a food
  bowl for a hen and counts hens crowded in a nest box better, though still not reliably.

*Česky:* Detektor se doučil na dalších 70 snímcích z druhého dne. Misku s krmením už nepovažuje za
slepici a lépe, i když stále ne spolehlivě, počítá slepice natěsnané v bedně.

## 0.3.0

- English and Czech web interface, helper values and documentation.
- Licensed under Apache-2.0.

*Česky:* Rozhraní, hodnoty helperu i dokumentace jsou v angličtině a češtině. Licence Apache-2.0.

## 0.2.0

- The result is written to a dropdown helper. MQTT is no longer needed.
- The detector was fine-tuned on hens seen from above.

*Česky:* Výsledek se zapisuje do helperu (rozbalovací nabídka), MQTT už není potřeba. Detektor je
dotrénovaný na slepice snímané shora.

## 0.1.0

- First version: camera selection, roost zone, hen detection and states over MQTT.

*Česky:* První verze: výběr kamery, zóna bidla, detekce slepic a stavy přes MQTT.

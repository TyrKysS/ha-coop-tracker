# Coop Tracker

*Česká verze následuje za anglickou.*

# English

## How it works

```
camera in HA ──snapshot──> hen detector ──> zone and count ──> confirmation ──> helper in HA ──> your automations
```

1. Every few seconds the app takes a snapshot from a camera entity in Home Assistant.
2. A neural network finds the hens and puts a box around each of them.
3. A hen counts as roosting when enough of its box lies inside your zone.
4. A new state has to be seen several times in a row before it is accepted, so a single
   wrong detection does not trigger anything.
5. The state is written to a dropdown helper (`input_select`).

| English helper | Czech helper | Meaning |
| --- | --- | --- |
| `All on roost` | `Všechny na bidle` | All hens are in the zone |
| `Some on roost` | `Část na bidle` | At least one hen is in the zone, but not all |
| `None on roost` | `Žádná na bidle` | No hen is in the zone |
| `Unknown` | `Neznámý` | The camera or the app is not working, the state is still being determined, or it is outside the watched hours |

The app creates the helper in the language you are using at that moment. Switching the web
interface to another language later does not change the values, so your automations keep
working.

"All" is deliberately strict, because it may close a door. The camera must see no hen
outside the zone, and the zone must contain at least as many hens as you entered.

## Setup

Open the web interface of the app. It follows the language of your browser, and you can
switch between English and Czech in the top corner.

1. Choose the **Camera**.
2. Click **Create helper**, or choose your own under *Write the state to*. Only dropdown
   helpers that contain all four values in one language are listed.
3. Enter the **Number of hens**.
4. **Save**, and wait for the picture to appear.
5. Drag a rectangle around the roost and save again. Include the whole bodies of the hens,
   not just the perch.

Hens inside the zone have a green box, the others an orange one.

| Setting | Default | Meaning |
| --- | --- | --- |
| Number of hens | 0 | Number of hens. 0 means unknown, and "all" then only means *all that the camera can see right now* |
| Detection threshold | 20 % | Minimum confidence. A lower value finds more hens but makes more mistakes |
| Part of the hen in the zone | 50 % | How much of a hen's box must be inside the zone |
| Check interval | 10 s | Time between checks |
| Confirmations | 3 | Number of equal results in a row needed to change the state |
| Watch only between | empty | Hours when the hens are watched, in the time zone of Home Assistant. They may cross midnight. Empty means always |

Outside the watched hours the app downloads nothing from the camera, except for one picture
after it starts or after you save the settings, so that you can draw the zone. Hens go to roost
at a different time in summer and in winter, so adjust the hours during the year.

**If you control a door, always enter the number of hens.** With 0 the app cannot know that
a hen is missing from the picture.

## Your own model

The app comes with a general model that was not trained on hens seen from above. You can train
it on pictures from your own coop on a computer, as described in
[CONTRIBUTING.md](https://github.com/TyrKysS/ha-coop-tracker/blob/main/CONTRIBUTING.md#train-on-your-own-coop),
and upload the resulting `.onnx` file under **Model** in the web interface.

- The app tries the file first. If it cannot be used, the current model stays.
- The new model is used immediately, without a restart. The state is `Unknown` until it is
  confirmed again.
- Check the boxes and *Detection threshold* afterwards. A trained model usually works better
  with a higher value, about 50 %.
- The model is kept when the app is updated and is part of its backup (about 40 MB).
- **Return to the default model** deletes the uploaded file from the app, so keep a copy.

Only models exported by `tools/export_model.py` are supported, not other ONNX models.

## Using the result

This example closes the door when all hens have been on the roost for ten minutes after
sunset. The template condition checks that the value is fresh:

```yaml
triggers:
  - trigger: state
    entity_id: input_select.hens_on_roost
    to: "All on roost"
    for: "00:10:00"
conditions:
  - condition: sun
    after: sunset
  - condition: template
    value_template: >
      {{ now() - states.input_select.hens_on_roost.last_reported < timedelta(minutes=3) }}
actions:
  - action: cover.close_cover
    target:
      entity_id: cover.coop_door
```

Or send a notification to your phone. Keep the triggers and conditions and replace the actions.
The name of your phone is in the list of actions in Home Assistant:

```yaml
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: Coop
      message: All hens are on the roost.
```

The app writes `Unknown` when the camera fails and when the app is stopped normally. If it
crashes or loses power, the last value stays in the helper. The app therefore repeats the
value about once a minute, and `last_reported` shows how old it is.

In Node-RED, use an *events: state* node on the same helper.

## Limitations

**Do not rely on the app as the only protection of your animals.** Compare the counts with
reality for several evenings before you let it control a door, and add a notification for
the case when "all" does not come in time.

- **The default model is general.** It often misses hens or counts several as one when they
  sit close together and are seen from above. In a recording from one coop it counted four
  hens squeezed together on the roost correctly in 39 % of frames.
- **Training helps, but only for your coop.** A trial model trained on pictures from that coop
  reached 91 % on a part of the recording it had not seen. On four hens crowded in and around
  a nest box, a later model still reached only 42 %, and on unrelated photos it made more
  mistakes than the default one.
- **Mistakes go both ways.** Hens that sit close together may be counted as one, and one
  hen may occasionally be counted twice.
- **Night vision is unreliable.** In one coop with an infrared camera the app could find all
  four hens, but when they sat close together the state kept changing between "all" and
  "some". The accuracy has not been measured.
- **One camera and one zone.** The zone is a rectangle.
- **Hens are not told apart.** The app counts them but does not know which one is which.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| Hens have no box | Lower *Detection threshold*, check focus and light |
| Too many hens are counted | Raise *Detection threshold*, or train your own model |
| The uploaded model cannot be used | Export it again with `tools/export_model.py` and upload it. Until then the default model is used |
| The state never reaches "all" | Check the number of hens, and that the zone covers their whole bodies |
| The state changes slowly | It waits for several equal results, by default 3 × 10 s. Reduce *Check interval* or *Confirmations* |
| Writing to the helper failed | The helper was deleted or lacks one of the values. Create a new one and save |

# Čeština

## Jak to funguje

```
kamera v HA ──snímek──> detektor slepic ──> zóna a počet ──> potvrzení ──> helper v HA ──> vaše automatizace
```

1. Doplněk si každých několik sekund vezme snímek z entity kamery v Home Assistantu.
2. Neuronová síť najde slepice a každou označí rámečkem.
3. Slepice se počítá na bidle, když je v zóně dostatečná část jejího rámečku.
4. Nový stav se musí několikrát po sobě zopakovat, takže jedna chybná detekce nic nespustí.
5. Stav se zapíše do helperu typu *Rozbalovací nabídka* (`input_select`).

| Český helper | Anglický helper | Význam |
| --- | --- | --- |
| `Všechny na bidle` | `All on roost` | Všechny slepice jsou v zóně |
| `Část na bidle` | `Some on roost` | V zóně je aspoň jedna slepice, ale ne všechny |
| `Žádná na bidle` | `None on roost` | V zóně není žádná slepice |
| `Neznámý` | `Unknown` | Kamera nebo doplněk nefunguje, stav se teprve zjišťuje, nebo je mimo sledovaný čas |

Helper se vytvoří v jazyce, který právě používáte. Pozdější přepnutí jazyka rozhraní už jeho
hodnoty nezmění, takže vaše automatizace fungují dál.

„Všechny“ je záměrně přísné, protože se podle něj mohou zavírat dvířka. Kamera nesmí vidět
žádnou slepici mimo zónu a v zóně jich musí být aspoň tolik, kolik jste zadali.

## Nastavení

Otevřete webové rozhraní doplňku. Řídí se jazykem prohlížeče a v rohu ho můžete přepnout
mezi češtinou a angličtinou.

1. Vyberte **Kameru**.
2. Klikněte na **Vytvořit helper**, nebo vyberte vlastní v poli *Kam zapisovat stav*.
   Nabízejí se jen rozbalovací nabídky, které mají všechny čtyři hodnoty v jednom jazyce.
3. Zadejte **Počet slepic**.
4. Klikněte na **Uložit** a počkejte, až se objeví obraz.
5. Tažením nakreslete obdélník kolem bidla a znovu uložte. Zahrňte celá těla slepic, ne jen
   samotné bidlo.

Slepice v zóně mají zelený rámeček, ostatní oranžový.

| Nastavení | Výchozí | Význam |
| --- | --- | --- |
| Počet slepic | 0 | 0 znamená neznámý. „Všechny“ pak jsou jen *všechny, které kamera právě vidí* |
| Citlivost detekce | 20 % | Nejnižší přijatá jistota. Nižší hodnota najde víc slepic, ale i víc omylů |
| Část slepice v zóně | 50 % | Jak velká část rámečku slepice musí být v zóně |
| Interval kontroly | 10 s | Čas mezi kontrolami |
| Potvrzení změny | 3 | Kolik shodných výsledků za sebou změní stav |
| Sledovat jen v čase | prázdné | Kdy se slepice sledují, v časovém pásmu Home Assistantu. Čas může přesahovat půlnoc. Prázdné znamená pořád |

Mimo sledovaný čas doplněk z kamery nic nestahuje, jen jeden snímek po spuštění nebo po uložení
nastavení, abyste mohli nakreslit zónu. V létě chodí slepice na bidlo jindy než v zimě, proto
čas během roku upravte.

**Pokud ovládáte dvířka, počet slepic vždy vyplňte.** S nulou doplněk nepozná, že některá
slepice v záběru chybí.

## Vlastní model

Doplněk obsahuje obecný model, který se neučil na slepicích snímaných shora. Na počítači ho
můžete dotrénovat na snímcích z vlastního kurníku podle
[CONTRIBUTING.md](https://github.com/TyrKysS/ha-coop-tracker/blob/main/CONTRIBUTING.md#train-on-your-own-coop)
a výsledný soubor `.onnx` nahrát ve webovém rozhraní v části **Model**.

- Doplněk soubor nejdřív vyzkouší. Když nejde použít, zůstane dosavadní model.
- Nový model se použije hned, bez restartu. Než se stav znovu potvrdí, je `Neznámý`.
- Potom zkontrolujte rámečky a *Citlivost detekce*. Dotrénovanému modelu obvykle vyhovuje
  vyšší hodnota, asi 50 %.
- Aktualizace doplňku model nesmaže a model je součástí zálohy doplňku (asi 40 MB).
- **Vrátit výchozí model** smaže nahraný soubor z doplňku, proto si nechte kopii.

Podporované jsou jen modely z `tools/export_model.py`, ne jiné modely ONNX.

## Použití výsledku

Příklad zavře dvířka, když jsou po západu slunce všechny slepice deset minut na bidle.
Podmínka se šablonou kontroluje, že je hodnota čerstvá:

```yaml
triggers:
  - trigger: state
    entity_id: input_select.slepice_na_bidle
    to: "Všechny na bidle"
    for: "00:10:00"
conditions:
  - condition: sun
    after: sunset
  - condition: template
    value_template: >
      {{ now() - states.input_select.slepice_na_bidle.last_reported < timedelta(minutes=3) }}
actions:
  - action: cover.close_cover
    target:
      entity_id: cover.kurnik_dvirka
```

Nebo si nechte poslat notifikaci na mobil. Spouštěče a podmínky nechte a vyměňte jen akce.
Název svého telefonu najdete v Home Assistantu v nabídce akcí:

```yaml
actions:
  - action: notify.mobile_app_muj_telefon
    data:
      title: Kurník
      message: Všechny slepice jsou na bidle.
```

Při výpadku kamery i při řádném zastavení doplněk zapíše `Neznámý`. Když ale spadne nebo
přijde o napájení, zůstane v helperu poslední hodnota. Doplněk ji proto asi jednou za minutu
zapisuje znovu a `last_reported` ukazuje, jak je stará.

V Node-RED použijte uzel *events: state* nad stejným helperem.

## Omezení

**Nespoléhejte na doplněk jako na jedinou ochranu zvířat.** Než mu svěříte dvířka, porovnávejte
několik večerů počty se skutečností a přidejte upozornění pro případ, že stav „všechny“
včas nenastane.

- **Výchozí model je obecný.** Slepice natěsnané u sebe a snímané shora často přehlédne nebo
  jich započítá víc jako jednu. V záznamu z jednoho kurníku spočítal čtyři slepice natěsnané
  na bidle správně v 39 % snímků.
- **Dotrénování pomáhá, ale jen pro váš kurník.** Zkušební model naučený na snímcích z téhož
  kurníku dosáhl na části záznamu, kterou neviděl, 91 %. U čtyř slepic natěsnaných v bedně a
  kolem ní měl i pozdější model jen 42 % a na cizích fotografiích dělal víc chyb než výchozí.
- **Chyby jdou oběma směry.** Slepice těsně u sebe se mohou započítat jako jedna a jedna
  slepice občas dvakrát.
- **Noční vidění je nespolehlivé.** V jednom kurníku s infračervenou kamerou doplněk dokázal
  najít všechny čtyři slepice, ale když seděly těsně u sebe, stav přeskakoval mezi „všechny“
  a „část“. Přesnost není změřená.
- **Jedna kamera a jedna zóna.** Zóna je obdélník.
- **Slepice se nerozlišují.** Doplněk je počítá, ale neví, která je která.

## Řešení potíží

| Potíž | Co s tím |
| --- | --- |
| Slepice nemají rámeček | Snižte *Citlivost detekce*, zkontrolujte ostrost a světlo |
| Slepic se počítá moc | Zvyšte *Citlivost detekce*, nebo dotrénujte vlastní model |
| Nahraný model nejde použít | Exportujte ho znovu přes `tools/export_model.py` a nahrajte. Do té doby běží výchozí model |
| Stav „všechny“ nikdy nenastane | Zkontrolujte počet slepic a zda zóna zahrnuje celá jejich těla |
| Stav se mění pomalu | Čeká se na několik shodných výsledků, výchozí je 3 × 10 s. Zkraťte *Interval kontroly* nebo snižte *Potvrzení změny* |
| Zápis do helperu selhal | Helper byl smazán nebo mu chybí některá hodnota. Vytvořte nový a uložte |

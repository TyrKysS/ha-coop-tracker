# Coop Tracker

[English](README.md) | **Čeština**

Doplněk (nově „aplikace“) pro Home Assistant, který sleduje kameru v kurníku a řekne vám,
zda jsou slepice na bidle.

- [O co jde](#o-co-jde)
- [K čemu se hodí](#k-čemu-se-hodí)
- [Jak to funguje](#jak-to-funguje)
- [Požadavky](#požadavky)
- [Instalace](#instalace)
- [Nastavení](#nastavení)
- [Použití výsledku](#použití-výsledku)
- [Omezení](#omezení)
- [Řešení potíží](#řešení-potíží)
- [Vývoj](#vývoj)
- [Licence a poděkování](#licence-a-poděkování)

## O co jde

Slepice večer nasedají na bidlo samy. Než zavřete dvířka nebo zhasnete, chcete ale vědět,
že jsou tam opravdu všechny. Časovač ani čidlo světla to nepoznají, kamera ano.

Coop Tracker najde slepice v obrazu kamery, porovná jejich polohu se zónou, kterou kolem
bidla nakreslíte, a zapíše jednu ze čtyř hodnot do helperu v Home Assistantu.

**Cílem je spolehlivě odpovědět na jedinou otázku: kde jsou slepice?** Doplněk neobsahuje
žádná pravidla a nic neovládá. Co se má stát dál, určíte vlastní automatizací v Home
Assistantu nebo Node-RED.

Vše běží lokálně. Obraz se zpracovává v paměti vašeho Home Assistantu a nikam se neposílá.

## K čemu se hodí

- Zavřít dvířka, jakmile jsou všechny slepice na bidle.
- Ztlumit nebo zhasnout světlo, když se usadí.
- Poslat upozornění, když po setmění některá slepice chybí.
- Sledovat v historii, kdy slepice nasedají.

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
| `Neznámý` | `Unknown` | Kamera nebo doplněk nefunguje, případně se stav teprve zjišťuje |

Helper se vytvoří v jazyce, který právě používáte. Pozdější přepnutí jazyka rozhraní už jeho
hodnoty nezmění, takže vaše automatizace fungují dál.

„Všechny“ je záměrně přísné, protože se podle něj mohou zavírat dvířka. Kamera nesmí vidět
žádnou slepici mimo zónu a v zóně jich musí být aspoň tolik, kolik jste zadali.

## Požadavky

- Home Assistant OS nebo Supervised na `amd64` či `aarch64`
- Kamera, která už je v Home Assistantu jako entita `camera`
- Záběr na celé bidlo, ideálně shora, a dostatek světla

Není potřeba MQTT broker, cloudový účet ani grafická karta.

## Instalace

1. V Home Assistantu otevřete **Nastavení → Aplikace** (ve starších verzích Doplňky)
   **→ obchod → ⋮ → Repozitáře**.
2. Přidejte `https://github.com/TyrKysS/ha-coop-tracker`.
3. Nainstalujte **Coop Tracker** a spusťte ho. První sestavení trvá několik minut.

### Dokud je repozitář soukromý

Home Assistant se k soukromému repozitáři bez přihlášení nedostane. Jsou dvě možnosti, ani
jedna ale s tímto projektem zatím nebyla vyzkoušena.

- **Token v adrese.** Vytvořte *fine-grained personal access token* jen pro tento repozitář
  s právem *Contents: Read-only* a přidejte
  `https://TyrKysS:TOKEN@github.com/TyrKysS/ha-coop-tracker`. Home Assistant token ukládá
  čitelně, proto mu nedávejte žádná další práva.
- **Ruční kopie.** Složku `coop_tracker` zkopírujte do sdílené složky `addons`, například
  přes Sambu. V obchodě se objeví mezi lokálními aplikacemi.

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
| Citlivost detekce | 50 % | Nejnižší přijatá jistota. Nižší hodnota najde víc slepic, ale i víc omylů |
| Část slepice v zóně | 50 % | Jak velká část rámečku slepice musí být v zóně |
| Interval kontroly | 10 s | Čas mezi kontrolami |
| Potvrzení změny | 3 | Kolik shodných výsledků za sebou změní stav |

**Pokud ovládáte dvířka, počet slepic vždy vyplňte.** S nulou doplněk nepozná, že některá
slepice v záběru chybí.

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

Při výpadku kamery i při řádném zastavení doplněk zapíše `Neznámý`. Když ale spadne nebo
přijde o napájení, zůstane v helperu poslední hodnota. Doplněk ji proto asi jednou za minutu
zapisuje znovu a `last_reported` ukazuje, jak je stará.

V Node-RED použijte uzel *events: state* nad stejným helperem.

## Omezení

**Nespoléhejte na doplněk jako na jedinou ochranu zvířat.** Než mu svěříte dvířka, porovnávejte
několik večerů počty se skutečností a přidejte upozornění pro případ, že stav „všechny“
včas nenastane.

- **Naučeno v jednom kurníku.** Detektor byl dotrénován na 138 snímcích z jediného kurníku se
  čtyřmi hnědými slepicemi, jednou kamerou shora a z jednoho dne při umělém světle. S jinými
  plemeny, úhly nebo světlem čekejte horší výsledky. Na cizích fotografiích dělá víc chyb než
  původní model.
- **Počítání není dokonalé.** V části záznamu vynechané z tréninku spočítal zkušební model
  čtyři slepice natěsnané na bidle správně v 91 % snímků, původní model v 39 %. Vydaný model
  se pak učil na všech snímcích, takže pro něj nezávislé měření zatím není.
- **Chyby jdou oběma směry.** Slepice těsně u sebe se mohou započítat jako jedna a jedna
  slepice občas dvakrát.
- **Noční vidění není vyzkoušené.** S infračervenou kamerou doplněk zatím nikdo nezkoušel.
- **Jedna kamera a jedna zóna.** Zóna je obdélník.
- **Slepice se nerozlišují.** Doplněk je počítá, ale neví, která je která.

## Řešení potíží

| Potíž | Co s tím |
| --- | --- |
| Slepice nemají rámeček | Snižte *Citlivost detekce*, zkontrolujte ostrost a světlo |
| Stav „všechny“ nikdy nenastane | Zkontrolujte počet slepic a zda zóna zahrnuje celá jejich těla |
| Stav se mění pomalu | Čeká se na několik shodných výsledků, výchozí je 3 × 10 s. Zkraťte *Interval kontroly* nebo snižte *Potvrzení změny* |
| Zápis do helperu selhal | Helper byl smazán nebo mu chybí některá hodnota. Vytvořte nový a uložte |

## Vývoj

Spuštění testů, zkoušení na videu, dotrénování na vlastním kurníku a vydání nové verze popisuje
[anglická verze](README.md#development). Rozhodnutí a další plány jsou v [plánu](docs/PLAN.md).

## Licence a poděkování

Copyright 2026 TyrKysS. Projekt je pod licencí [Apache License 2.0](LICENSE), stejnou, jakou
používá Home Assistant.

Detektor vychází z modelu [D-FINE](https://github.com/Peterande/D-FINE) natrénovaného na
Objects365, licence Apache-2.0. Viz [poznámka k modelu](coop_tracker/model/NOTICE.md).

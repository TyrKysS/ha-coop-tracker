# Plán

## Architektura

```
kamera v HA ──snímek──> detektor (D-FINE, ONNX) ──> zóna + počet ──> potvrzení ──> helper v HA ──> vaše automatizace
                                                        ▲
                                      webové UI v HA (ingress): kamera, zóna, prahy
```

| Rozhodnutí | Důvod |
| --- | --- |
| Snímky přes entitu kamery v HA | Funguje s každou kamerou v HA, není třeba řešit RTSP a hesla |
| D-FINE-M / Objects365 | Zná přímo třídu „Chicken“, kterou COCO nemá; licence Apache-2.0 |
| ONNX Runtime na CPU | Běží na x86 i Raspberry Pi bez akcelerátoru |
| Výchozí model uložený v repozitáři | Instalace funguje i u soukromého repozitáře |
| Vlastní model se nahrává do `/data` | Dotrénování nevyžaduje novou verzi doplňku; výchozí zůstává původní, obecný model |
| Výstup do helperu (rozbalovací nabídka) | Žádný další doplněk; hodnota přežije restart HA |
| Žádná pravidla v doplňku | Doplněk jen hlásí, kde slepice jsou. Zbytek patří do automatizací |
| Stavy se vylučují (`all`/`some`/`none`) | Jednoznačné spouštění automatizací |
| Výpadek kamery = `Neznámý` | Porucha se nesmí tvářit jako „žádná slepice“ |

## Fáze

### 1. Základ (0.1.0, hotovo)
Kamera, kreslení zóny, detekce, tři stavy a výstup do HA.

### 2. Ověření ve skutečném kurníku (probíhá)
- V infračerveném režimu kamery model dokáže najít všechny čtyři slepice, ale když sedí
  těsně u sebe, stav přeskakuje mezi `all` a `some`. Přesnost potmě není změřená.
- Dál několik večerů porovnávat počty se skutečností.
- Denní záběry shora se 4 slepicemi (3 videa, 120 snímků z každého): po snížení prahu
  na 20 % a odstranění rámečků kolem skupin vyjdou přesně 4 slepice v 96, 84 a 68 %
  snímků, předtím v 67, 48 a 36 %.
- Sledovat hlavně dvojité započtení. Na testovací fotografii s 8 ptáky model po úpravě
  hlásí 7. Nadhodnocený počet může vyvolat falešné `all`.
- Změřit dobu jedné kontroly na cílovém hardwaru.
- Hotovo, když stav `all` nikdy nenastane neprávem a správně nastane většinu večerů.

### 3. Dotrénování na vlastních snímcích (podle výsledku fáze 2)
- Tlačítko pro uložení snímku včetně detekcí, jen lokálně.
- Oprava označení a dotrénování na nočních IR snímcích a natěsnaných slepicích.

Výsledek prvního dotrénování (138 denních snímků z jednoho dne): na časovém úseku, který
model při tréninku neviděl, vyjdou přesně 4 slepice na bidle v 91 % snímků místo 39 %.

Druhé dotrénování (přidáno 70 snímků z 29. 12.): miska a taška hlášené jako slepice zmizely
(miska 25 → 0 a taška 16 → 0 z 36 snímků vynechaných z tréninku). V nezávislé části záznamu se
slepicemi v bedně vyjdou přesně 4 ve 42 % snímků místo 10 %. Záznamy z 28. 12. zůstaly
prakticky stejné (95 % → 94 %).
- Natěsnané slepice v bedně zůstávají slabé místo, přidat další označené snímky.
- Model se přizpůsobil jednomu kurníku a na cizích fotografiích má víc omylů. Před
  zveřejněním přidat snímky z jiných kurníků nebo dodávat původní model.
  Od 0.4.0 se dodává původní model a dotrénovaný se nahrává ve webovém rozhraní.

### 4. Zveřejnění
- Hotové obrazy v GHCR místo sestavování u uživatele, ikona.
- Podle zájmu: více zón a více kamer.

### 5. Oči v infračerveném světle
Otevřené oko odráží IR přísvit jako malý jasný bod.

- Oči hledat jen uvnitř nalezených slepic, ve výřezu z **plného rozlišení**. Detektor
  pracuje s 640 × 640, kde by oko zaniklo.
- Začít jednoduše: malé jasné body v horní části slepice, sledované přes více snímků.
- Výstup: počet slepic s viditelným otevřeným okem a doba od posledního záblesku.
- Omezení: chybějící odlesk **neznamená** spánek, slepice může být jen otočená. Výstup
  proto bude „oči viditelné / neviditelné“, ne „spí / nespí“.
- Nejdřív ověřit na reálných záběrech, zda kamera odlesk vůbec zachytí. Záleží na
  úhlu mezi přísvitem a objektivem, na rozlišení a kompresi.

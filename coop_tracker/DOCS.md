# Coop Tracker

## Nastavení

1. Nainstalujte a spusťte **Mosquitto broker** a přidejte integraci **MQTT**.
2. Spusťte Coop Tracker a otevřete jeho webové rozhraní.
3. Vyberte kameru a uložte.
4. Tažením po obrazu nakreslete obdélník kolem bidla. Slepice sedí *nad* bidlem,
   zóna proto musí zahrnout i jejich těla.
5. Zadejte počet slepic a uložte.

V HA se objeví zařízení **Coop Tracker** se třemi senzory.

## Kdy je stav `all`

Všechny podmínky musí platit zároveň:

- v zóně je aspoň jedna slepice,
- mimo zónu kamera žádnou nevidí,
- v zóně je aspoň zadaný počet slepic (pokud není 0).

S počtem 0 znamená `all` jen „všechny, které kamera právě vidí“. Slepice mimo záběr
se nepozná. **Pokud podle stavu zavíráte dvířka, počet vždy vyplňte.**

Slepice natěsnané na bidle se překrývají a model jich může napočítat méně. Stav pak
zůstane `some`. Pomůže kamera zepředu nebo shora a nižší práh citlivosti.

Občas se naopak jedna slepice započítá dvakrát, takže `all` může nastat, i když jedna
chybí. Před použitím k zavírání dvířek proto několik večerů kontrolujte počty v UI.

## Příklad automatizace

```yaml
triggers:
  - trigger: state
    entity_id: sensor.coop_tracker_roost
    to: "all"
    for: "00:10:00"
conditions:
  - condition: sun
    after: sunset
actions:
  - action: cover.close_cover
    target:
      entity_id: cover.kurnik_dvirka
```

Doporučujeme přidat i upozornění, když po setmění stav `all` do určité doby nenastane.

## Potíže

- **MQTT není připojeno:** zkontrolujte, že Mosquitto běží. Vlastní broker zadejte
  na kartě Konfigurace.
- **Slepice nejsou označené:** snižte práh citlivosti, zkontrolujte ostrost a přisvícení.
- **Stav se mění pomalu:** změna se projeví až po několika shodných kontrolách
  (výchozí 3 × 10 s).

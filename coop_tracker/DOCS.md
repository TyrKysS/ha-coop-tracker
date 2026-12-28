# Coop Tracker

## Nastavení

1. Spusťte Coop Tracker a otevřete jeho webové rozhraní.
2. Vyberte kameru.
3. Klikněte na **Vytvořit helper**, nebo vyberte vlastní. V nabídce jsou jen helpery typu
   *Rozbalovací nabídka*, které mají přesně tyto hodnoty: `Všechny na bidle`,
   `Část na bidle`, `Žádná na bidle`, `Neznámý`.
4. Zadejte počet slepic a uložte.
5. Až se objeví obraz, tažením nakreslete obdélník kolem bidla a znovu uložte. Zóna musí
   zahrnout celá těla slepic, ne jen samotné bidlo.

## Kdy nastane `Všechny na bidle`

Všechny podmínky musí platit zároveň:

- v zóně je aspoň jedna slepice,
- mimo zónu kamera žádnou nevidí,
- v zóně je aspoň zadaný počet slepic (pokud není 0).

S počtem 0 znamená `Všechny na bidle` jen „všechny, které kamera právě vidí“. Slepice mimo záběr
se nepozná. **Pokud podle stavu zavíráte dvířka, počet vždy vyplňte.**

Slepice natěsnané na bidle se překrývají a model jich může napočítat méně. Stav pak
zůstane `Část na bidle`. Pomůže kamera zepředu nebo shora a nižší práh citlivosti.

Občas se naopak jedna slepice započítá dvakrát, takže `Všechny na bidle` může nastat, i když jedna
chybí. Před použitím k zavírání dvířek proto několik večerů kontrolujte počty v UI.

## Příklad automatizace

```yaml
triggers:
  - trigger: state
    entity_id: input_select.slepice_na_bidle
    to: "Všechny na bidle"
    for: "00:10:00"
conditions:
  - condition: sun
    after: sunset
actions:
  - action: cover.close_cover
    target:
      entity_id: cover.kurnik_dvirka
```

Doporučujeme přidat i upozornění, když po setmění stav `Všechny na bidle` do určité doby nenastane.

## Když doplněk přestane běžet

Při výpadku kamery i při řádném zastavení doplněk zapíše `Neznámý`. Pokud ale spadne celý
naráz, v helperu zůstane poslední hodnota. Doplněk ji proto aspoň jednou za minutu
zapisuje znovu a stáří zápisu lze přidat jako podmínku automatizace:

```yaml
- condition: template
  value_template: >
    {{ now() - states.input_select.slepice_na_bidle.last_reported < timedelta(minutes=3) }}
```

## Potíže

- **Zápis do helperu selhal:** helper byl nejspíš smazán nebo mu chybí některá hodnota.
  Vytvořte nový a uložte nastavení.
- **Slepice nejsou označené:** snižte práh citlivosti, zkontrolujte ostrost a přisvícení.
- **Stav se mění pomalu:** změna se projeví až po několika shodných kontrolách
  (výchozí 3 × 10 s).

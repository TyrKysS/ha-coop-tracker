# Aplikace pro Home Assistant: Coop Tracker

[![CI][ci-shield]][ci]
![Stav projektu][project-stage-shield]
[![Licence][license-shield]](LICENSE)

![Podporuje architekturu aarch64][aarch64-shield]
![Podporuje architekturu amd64][amd64-shield]

Kamera v kurníku vám řekne, zda jsou slepice na bidle.

[English](README.md) | **Čeština**

## O doplňku

Slepice večer nasedají na bidlo samy. Než zavřete dvířka nebo zhasnete, chcete ale vědět,
že jsou tam opravdu všechny. Časovač ani čidlo světla to nepoznají, kamera ano.

Coop Tracker najde slepice v obrazu kamery, porovná jejich polohu se zónou, kterou kolem
bidla nakreslíte, a výsledek zapíše do helperu typu *Rozbalovací nabídka* (`input_select`)
v Home Assistantu. Co se má stát dál, určíte vlastní automatizací.

[:books: Přečtěte si celou dokumentaci][docs]

## Vlastnosti

- **Běží lokálně**: obraz se zpracovává v paměti vašeho Home Assistantu a nikam se neposílá.
- **Jednoduchý výsledek**: jeden helper se čtyřmi hodnotami: `Všechny na bidle`,
  `Část na bidle`, `Žádná na bidle` a `Neznámý`.
- **Libovolná kamera**, která je v Home Assistantu jako entita `camera`.
- **Webové rozhraní** pro výběr kamery a nakreslení zóny, v češtině a angličtině.
- **Nic navíc**: není potřeba MQTT broker, cloudový účet ani grafická karta.

> [!WARNING]
> Doplněk je experimentální. Nespoléhejte na něj jako na jedinou ochranu zvířat. Detektor byl
> dotrénován v jediném kurníku se čtyřmi hnědými slepicemi, proto si před ovládáním dvířek
> přečtěte, jaká má [omezení][limitations].

## Instalace

Potřebujete Home Assistant OS nebo Supervised na `amd64` či `aarch64`.

1. Přidejte tento repozitář do Home Assistantu:

   [![Otevřít Home Assistant a zobrazit dialog pro přidání repozitáře s předvyplněnou adresou.][add-repo-shield]][add-repo]

   Nebo otevřete **Nastavení → Aplikace** (ve starších verzích Doplňky) **→ obchod → ⋮ →
   Repozitáře** a přidejte tuto adresu:

   ```txt
   https://github.com/TyrKysS/ha-coop-tracker
   ```

2. Nainstalujte **Coop Tracker**. První sestavení trvá několik minut.
3. Spusťte doplněk a otevřete jeho webové rozhraní.
4. Pokračujte podle [návodu k nastavení][setup].

<details>
<summary>Dokud je repozitář soukromý</summary>

Home Assistant se k soukromému repozitáři bez přihlášení nedostane. Jsou dvě možnosti, ani
jedna ale s tímto projektem zatím nebyla vyzkoušena.

- **Token v adrese.** Vytvořte *fine-grained personal access token* jen pro tento repozitář
  s právem *Contents: Read-only* a přidejte
  `https://TyrKysS:TOKEN@github.com/TyrKysS/ha-coop-tracker`. Home Assistant token ukládá
  čitelně, proto mu nedávejte žádná další práva.
- **Ruční kopie.** Složku `coop_tracker` zkopírujte do sdílené složky `addons`, například
  přes Sambu. V obchodě se objeví mezi lokálními aplikacemi.

</details>

## Podpora

Nejdřív se podívejte do části [Řešení potíží][troubleshooting]. Pokud nepomůže,
[založte issue][issue] na GitHubu.

Změny v jednotlivých verzích najdete v [seznamu změn](coop_tracker/CHANGELOG.md).

## Přispívání

Příspěvky jsou vítané. Spuštění testů, zkoušení na videu a dotrénování na vlastním kurníku
popisuje [návod pro přispěvatele](CONTRIBUTING.md) (anglicky).

## Licence

Copyright 2026 TyrKysS. Projekt je pod licencí [Apache License 2.0](LICENSE).

Detektor vychází z modelu [D-FINE][d-fine] natrénovaného na Objects365, licence Apache-2.0.
Viz [poznámka k modelu](coop_tracker/model/NOTICE.md).

[aarch64-shield]: https://img.shields.io/badge/aarch64-yes-green.svg
[add-repo-shield]: https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg
[add-repo]: https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2FTyrKysS%2Fha-coop-tracker
[amd64-shield]: https://img.shields.io/badge/amd64-yes-green.svg
[ci-shield]: https://github.com/TyrKysS/ha-coop-tracker/actions/workflows/ci.yaml/badge.svg
[ci]: https://github.com/TyrKysS/ha-coop-tracker/actions/workflows/ci.yaml
[d-fine]: https://github.com/Peterande/D-FINE
[docs]: coop_tracker/DOCS.md#čeština
[issue]: https://github.com/TyrKysS/ha-coop-tracker/issues
[license-shield]: https://img.shields.io/badge/license-Apache--2.0-blue.svg
[limitations]: coop_tracker/DOCS.md#omezení
[project-stage-shield]: https://img.shields.io/badge/project%20stage-experimental-yellow.svg
[setup]: coop_tracker/DOCS.md#nastavení
[troubleshooting]: coop_tracker/DOCS.md#řešení-potíží

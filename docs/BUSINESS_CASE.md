# Uzasadnienie utworzenia connectora

## 1. Nazwa

- System: BaseLinker / Base.com API
- Proponowane repozytorium: `urirun-connectors/urirun-connector-baselinker`
- Status: pierwszy dzialajacy MVP utworzony; wymagany test na koncie klienta lub oficjalnym srodowisku testowym przed oznaczeniem jako produkcyjny
- Priorytet: P1 / BUILD NOW

## 2. Problem, ktory rozwiazujemy

Firma sprzedajaca na Allegro, Amazon, eBay lub w sklepie internetowym korzysta z BaseLinker jako huba marketplace oraz z ERP/WMS albo eksportu CSV po stronie magazynu. Zamowienia, stany i ceny musza byc zgodne w kilku miejscach. Gdy synchronizacja opoznia sie albo API zwraca blad, operator moze recznie poprawiac dane bez pelnego audytu, a sklep ryzykuje overselling, bledna cene lub opozniona realizacje zamowienia.

Connector ma umozliwic pobranie zamowien i stanow z BaseLinker, porownanie ich z danymi ERP/WMS/CSV, przygotowanie planu korekty jako dry-run oraz wykonanie zmiany dopiero po jawnej akceptacji.

## 3. Docelowi odbiorcy

- Typ firmy: srednie sklepy internetowe, sprzedawcy multi-marketplace, hurtownie i dystrybutorzy sprzedajacy online, fulfillment house obslugujacy wielu sprzedawcow.
- Branza: e-commerce, retail, dystrybucja, fulfillment/logistyka dla e-commerce.
- Skala dzialalnosci: kilkadziesiat do kilku tysiecy zamowien dziennie albo katalog od kilkuset SKU wzwyz.
- Uzywane systemy: BaseLinker/Base.com, marketplace Allegro/Amazon/eBay/eMAG, ERP typu Subiekt/enova365/Comarch Optima lub WMS/CSV, kurierzy typu InPost.
- Dzial odczuwajacy problem: e-commerce operations, magazyn/logistyka, customer support przy opoznieniach i reklamacjach.
- Decydent zakupowy: wlasciciel sklepu, Head of E-commerce, Operations Manager, IT Manager, integrator ERP/e-commerce.

Firmy potwierdzone w obecnym repo marketing jako konkretne leady marketplace/ERP/WMS: brak. Repo potwierdza ogolne segmenty integracji API, audytu i szybkich wdrozen (`docs/SPECYFIKACJA-PROJEKTU-I-KLIENCI.md`, `research/sales-navigator-targeting.md`). Segment marketplace nalezy traktowac jako hipoteze sprzedazowa do walidacji z klientami.

## 4. Zrodla i dowody

- BaseLinker API: oficjalna dokumentacja mowi, ze API sluzy do wymiany informacji z systemem zewnetrznym, uzywa POST do `https://api.baselinker.com/connector.php`, metody i JSON `parameters`, a rekomendowana autoryzacja to naglowek `X-BLToken`: https://api.baselinker.com/
- BaseLinker API limit: oficjalna dokumentacja podaje limit 100 requestow/min: https://api.baselinker.com/
- Zamowienia: `getOrders` pobiera zamowienia, zwraca maksymalnie 100 zamowien na raz i dokumentuje rekomendacje pobierania zamowien potwierdzonych: https://api.baselinker.com/?method=getOrders
- Produkty/stany/ceny: BaseLinker dokumentuje `getInventoryProductsList`, `getInventoryProductsStock`, `updateInventoryProductsStock`, `updateInventoryProductsPrices`: https://api.baselinker.com/index.php?method=getInventoryProductsList i https://api.baselinker.com/index.php
- Base.com opisuje synchronizacje stanow, cen i zamowien jako glowna wartosc systemu e-commerce: https://base.com/pl-PL/integracje/ oraz https://base.com/
- Google Workspace Marketplace opisuje Base.com/BaseLinker jako system multi-channel sales management dla marketplace, sklepow, kurierow i ksiegowosci, z ponad 2000 integracji i ponad 33000 sprzedawcow: https://workspace.google.com/marketplace/app/basecom_ecommerce_integrations/311765025942
- Allegro API oficjalnie umozliwia wymiane informacji z zewnetrznym oprogramowaniem, m.in. warehouse/accounting, i uzywa OAuth: https://help.allegro.com/en/sell//c/allegro-api oraz https://developer.allegro.pl/tutorials/uwierzytelnianie-i-autoryzacja-zlq9e75GdIR
- InPost Shipping/ShipX API sluzy do tworzenia i odczytu przesylek oraz etykiet, z OAuth: https://developers.inpost-group.com/shipping i https://dokumentacja-inpost.atlassian.net/wiki/spaces/PL/pages/622754/API%2BShipX
- Alternatywy rynkowe: Apilo deklaruje integracje marketplace, kurierow, ERP i WMS: https://apilo.com/pl/integracje/; Sellasist deklaruje obsluge marketplace, dokumentow, kurierow, hurtowni i WMS: https://sellasist.pl/

Status problemu: potwierdzony jako kategoria rynkowa przez dokumentacje i komunikaty Base.com/BaseLinker oraz konkurentow. Konkretna lista klientow pozostaje hipoteza wymagajaca walidacji sprzedazowej.

## 5. Proponowana oferta

Kontrola synchronizacji stanow i cen miedzy BaseLinker, ERP/WMS/CSV i marketplace, z walidacja danych, planem korekt dry-run, zatrzymaniem blednej aktualizacji i alertem do operatora.

Zakres uslugi:

- konfiguracja bezpiecznego dostepu do BaseLinker API;
- pobranie zamowien i stanow dla wybranego katalogu/SKU;
- porownanie z eksportem ERP/WMS/CSV lub z drugim connectorem;
- wygenerowanie raportu roznic;
- przygotowanie dry-run korekty stanow/cen;
- opcjonalny alert e-mail/SMS/voice i approval flow przed zapisem.

Rezultat dla klienta: lista konkretnych roznic i ryzyk operacyjnych, mniejsza liczba recznych krokow, audyt decyzji oraz mozliwosc kontrolowanego wdrozenia zmian.

Demo pokazuje: doctor bez sekretow, pobranie zamowien, pobranie produktow/stock, dry-run korekty, reakcje na brak tokenu/timeout/rate limit i plan alertu.

Pilot obejmuje jeden katalog, ograniczona liczbe SKU i dry-run. Pilot nie obejmuje produkcyjnego automatycznego zapisu zmian bez testu na koncie klienta i osobnej zgody.

## 6. Model monetyzacji

- Platne wdrozenie: klient placi za podlaczenie BaseLinker, mapowanie SKU/magazynow i raport roznic.
- Platny pilot: klient placi za krotki proof-of-value na ograniczonej probce zamowien/SKU.
- Abonament: klient placi za monitoring synchronizacji, alerty i utrzymanie connectora.
- Oplata za liczbe operacji: mozliwa przy duzej skali monitoringu lub wielu kontach.
- Dedykowane rozszerzenia: ERP/WMS, kurier, returns, niestandardowe reguly cenowe.
- Partnerstwo z integratorem: connector jako warstwa audytu i approval dla integratorow BaseLinker/ERP.
- White-label: integrator moze oferowac dashboard/audyt pod wlasna marka.

Wartosc dla klienta wynika z ograniczenia ryzyka oversellingu, blednych cen, opoznionej realizacji zamowien i pracy recznej przy diagnozie bledow API.

## 7. Alternatywy dostepne na rynku

Base.com/BaseLinker, Apilo i Sellasist oferuja szerokie integracje marketplace/ERP/WMS/kurier. To potwierdza rynek, ale nie eliminuje potrzeby connectora `urirun`.

Connector ma sens, poniewaz nie konkuruje z panelem e-commerce jako takim. Daje:

- urirun URI workflow dla agentow, CI i lokalnych procesow;
- audytowalne query/command;
- dry-run i preflight przed mutacja;
- mozliwosc approval flow przez `work`/`planfile`;
- alerty przez `email` lub `twilio-voice`;
- integracje z niestandardowym ERP/WMS/CSV bez czekania na gotowa integracje SaaS;
- testy kontraktowe i mozliwosc self-hosted/offline wokol danych pomocniczych.

## 8. Wspolpraca z istniejacymi connectorami

Scenariusz end-to-end:

```text
baselinker://host/orders/query/list
-> baselinker://host/inventory/query/stock
-> sheet:// albo przyszly erp:// do porownania danych
-> planfile:// / task:// do utworzenia zadania korekty
-> work:// do approval flow i blokad
-> baselinker://host/inventory/command/stock-update apply=false
-> email:// lub twilio:// do alertu operatora
-> baselinker://host/inventory/command/stock-update apply=true po akceptacji
```

Istniejace connectory wspierajace pilot: `twilio-voice` dla alertu telefonicznego, `email` dla raportu, `sheet` dla CSV/arkuszy, `work` i `planfile` dla approval/audytu, `http-check`/`watchdog` dla monitoringu endpointow, `invoice`/`ksef` dla pozniejszego watku ksiegowego.

## 9. Minimalny zakres MVP

Wymagane URI:

- `baselinker://host/doctor/query/report`
- `baselinker://host/orders/query/list`
- `baselinker://host/inventory/query/products`
- `baselinker://host/inventory/query/stock`
- `baselinker://host/inventory/command/stock-update`
- `baselinker://host/inventory/command/prices-update`
- `baselinker://host/api/query/request`

Query:

- pobranie zamowien;
- pobranie listy produktow;
- pobranie stanow;
- allowlistowany read-only request API.

Command:

- dry-run i opcjonalny apply aktualizacji stanow;
- dry-run i opcjonalny apply aktualizacji cen.

Autoryzacja: `BASELINKER_API_TOKEN` albo `BASELINKER_API_TOKEN_FILE`; token wysylany jako `X-BLToken`.

Dane wejscia: timestampy zamowien, `inventory_id`, lista produktow, mapa stock/cen, `apply`.

Dane wyjscia: koperta `urirun.ok`/`urirun.fail`, metoda API, count, odpowiedz API lub plan dry-run.

Walidacja: ksztalt tokenu, nazwa metody, allowlista query/mutation, wymagany `inventory_id`, wymagane `products`, timeout w zakresie 1-60 s.

Bledy: brak tokenu, zly token/API error, timeout, HTTP/rate limit, metoda spoza allowlisty, mutacje wylaczone.

Dry-run: domyslny dla mutacji; zapis wymaga `apply=true`, `BASELINKER_APPLY=1` i `AUTONOMY_MUTATIONS_ENABLED=1`.

Logowanie: MVP nie zapisuje osobnego dziennika; audyt ma byc realizowany przez koperty wynikow i zewnetrzny flow `urirun`. Rozszerzenie moze dodac structured event log.

Testy: import, manifest, bindings, compiled registry, poprawne dane, bledne dane, brak tokenu, API error, timeout, rate limit/retry, dry-run, bramka mutacji, brak wycieku sekretu.

## 10. Scenariusz demonstracji

1. Dane wejsciowe: mockowany token, mockowane zamowienie, katalog `inventory_id=307`, produkt `2685`, stan `bl_206=5`.
2. Operacja: uruchom `doctor`, pobierz zamowienia, pobierz produkty/stany.
3. Walidacja: pokaz brak tokenu, bledny `inventory_id`, metoda spoza allowlisty.
4. Wynik: connector zwraca count i uporzadkowana odpowiedz API albo `dry_run=true` z planem korekty.
5. Reakcja na blad: timeout i 429 sa obslugiwane, query retry dla 429/5xx, mutacje bez bramek sa blokowane.
6. Raport lub alert: wynik dry-run moze trafic do `email` lub `twilio-voice` po wykryciu rozjazdu.
7. Korzysc: klient widzi, ktore SKU lub zamowienia wymagaja reakcji, bez ryzyka przypadkowego zapisu.

Demo jest mozliwe bez prawdziwych danych klienta, bo testy mockuja API.

## 11. Kryteria sukcesu

- Connector wykrywa brak tokenu i nie ujawnia sekretow.
- Connector pobiera zamowienia i stany z mockowanego API.
- Connector zatrzymuje mutacje bez `apply=true` i bez bramek env.
- Dry-run generuje pelny plan korekty stock/cen.
- Query ponawia bezpiecznie po 429/5xx.
- Timeout zwraca czytelny blad.
- Bindings i manifest sa serializowalne.
- CI przechodzi na Linux i Windows.
- Pilot ogranicza liczbe recznych krokow w kontroli stanu/ceny do: pobierz, porownaj, zatwierdz, wykonaj.

## 12. Ryzyka i ograniczenia

- BaseLinker API limituje requesty do 100/min, co wymaga batchowania i retry/backoff.
- Brak potwierdzonego klienta w repo marketing; segment trzeba zwalidowac rozmowami.
- Brak testu na prawdziwym koncie lub oficjalnym sandboxie BaseLinker; connector nie jest produkcyjnie potwierdzony.
- Mutacje stanow i cen niosa ryzyko kosztownej pomylki; dlatego MVP jest dry-run-first i fail-closed.
- Mapowanie SKU/magazynow ERP/WMS moze byc bardziej pracochlonne niz samo polaczenie API.
- OAuth/API zmian konkurencyjnych systemow Allegro/InPost wymaga osobnych connectorow i zgody klienta.
- Dane zamowien moga zawierac dane osobowe; pilot musi ograniczac zakres danych i wymagac uzgodnienia RODO/DPA po stronie klienta.

## 13. Decyzja

BUILD NOW.

Uzasadnienie: problem synchronizacji zamowien, stanow i cen jest potwierdzony jako kategoria przez oficjalne komunikaty Base.com/BaseLinker i konkurentow, a BaseLinker API daje szybki zakres MVP. Connector nie zastapi Base.com, ale dodaje wartosc `urirun`: audytowalny workflow, dry-run, approval, alerty i mozliwosc laczenia z niestandardowym ERP/WMS. Zakres jest maly, testowalny mockami i gotowy do demonstracji bez danych klienta.

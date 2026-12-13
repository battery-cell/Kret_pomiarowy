# Kret Pomiarowy V3 — Dokumentacja Przeprojektowania CAD

**Źródła projektu:**
- Arkusz kosztorysu i harmonogramu (*Wschodzący Innowatorzy 2026/2027*, Technikum Infotech w Białymstoku / AquaRD Sp. z o.o., 85 pozycji BOM).
- Model bazowy: `ProbnikV2_HFrame.20261207-224321.FCBak`.
- Wymagania użytkownika: **grubsze koła**, **trapezowe śruby i nakrętki**, **wyższe nadwozie**.

## Pliki wynikowe
- **Model główny FreeCAD:** `Kret_Pomiarowy_V3_Redesign.FCStd` (6 podzespołów `App::Part`, 85 brył `Part::Feature`, pełne kolory i przezroczystość obudów IP65/IP67).
- **Eksport STEP (do produkcji / Politechniki Białostockiej):** `Kret_Pomiarowy_V3_Redesign.step`.
- **Skrypt parametryczny i makro FreeCAD:** `Kret_Pomiarowy_V3_Build.FCMacro` + moduły w `cad_v3/`.
- **Wizualizacje OpenGL z FreeCAD GUI:** `renders_v3/` (`gui_iso.png`, `gui_hero_front_iso.png`, `gui_front.png`, `gui_right.png`, `gui_top.png`, `gui_closeup_zmast.png`, `gui_closeup_cup_drive.png`).

---

## Kluczowe zmiany konstrukcyjne (V2 → V3)

| Obszar | Poprzedni model (`ProbnikV2_HFrame`) | Nowy projekt (`Kret_Pomiarowy_V3_Redesign`) | Pozycje BOM |
|---|---|---|---|
| **Koła („Grubsze koła”)** | Wąskie 4.00-10 (`Ø452.8 × 100 mm`) | **4× ATV 145/70-6** z felgą 6" (**`Ø355 × 145 mm`**, +45% szersze, głęboki bieżnik kostkowy, 3 śruby PCD 76, otwór Ø53) | #57, #58, #59 |
| **Napęd jezdny** | 4× MY1016Z + łańcuchy #410 + zębatki z38 | **Napęd bezpośredni bez łańcuchów:** 4× **Magma 1016WZ/1016LZ** 24 V 250 W 75 RPM + 4× sprzęgło kłowe **GH 28/38** (92 ShA) + 8× **UCF205** + 4× **Taper-Lock SM12** + osie C45 Ø25 | #1, #2, #16–#20 |
| **Nadwozie („Wyższe nadwozie”)** | Rama dolna poniżej osi kół (`-42 mm`), kubek bardzo nisko, otwarte półki | **Podniesiona rama dolna 50×50×3 S355** (`Z = 230..280 mm`, **+52.5 mm nad osią kół → 230 mm prześwitu**) + **wysoka klatka górna 40×40×2 S355** do `Z = 565 mm` (wysokość nadwozia **335 mm**) + 4 zastrzały 45° do `Z = 960 mm` + pełne zderzaki | #53, #54, #55, #56 |
| **Oś Z próbnika (śruba trapezowa)** | Siłownik liniowy 500 mm + łączone szyny 2×300 mm | **NEMA 23 3.0 Nm** + enkoder **AS5048A** + **JM20C 8/10** + **BK12/BF12** + **śruba trapezowa TR20×4** (800 mm) + **brązowa nakrętka z kołnierzem TR20×4** + 2× **TGR15R** (850 mm) + 4× **TGH15CA** + osłony harmonijkowe + rura 304 **60×40×2** z wymiennym grotem | #29–#34, #40–#43, #50, #52, #83, #85 |
| **Napęd tłoczka (śruba trapezowa)** | Siłownik liniowy 12 V 500 N | **NEMA 17** + **AS5048A** + **JM20C 5/8** + 2× **KFL08** + **śruba trapezowa TR8×2** (400 mm) + **mosiężna nakrętka z kołnierzem** + tłoczek POM-C + szczotka listwowa nylonowa | #35, #36, #38, #39, #44, #51, #84, #85 |
| **Przesuw kubka — Oś X (śruba trapezowa)** | Siłownik liniowy 200 mm | **NEMA 17** + **AS5048A** + **JM20C 5/8** + 2× **KFL08** + **śruba trapezowa TR8×4** (300 mm) + **brązowa nakrętka TR8×4** + **MGN12H** (380 mm) + waga **NA27 5 kg** + kubek ASA z membraną 2 mm i serwem **DS3225** + czujnik **7w1 RS485** | #35, #37–#39, #45–#50, #63, #67, #84, #85 |
| **Elektronika napędu i zasilania** | 4× MD30C + 3× BTS7960B | **Pakiet 8S LiFePO4 REPT 54 Ah + JK BMS 100 A** (nisko za masztem) + metalowa obudowa IP65 **300×250×200** z 4× **Cytron MD30C**, **1× DM542**, **2× TMC2209**, Mean Well **SD-150B-12** & **SD-50B-5**, **XL4015**, 5× bezpieczniki MIDI, **Victron 275 A**, grzybek **E-STOP** na górze klatki | #3–#15, #24–#28, #60, #83, #84 |
| **Elektronika IoT i środowiskowa** | Przednia skrzynka IoT | Obudowa tworzywowa **IP67** (brak tłumienia RF) z **Heltec LoRa 32 V3**, **ESP32**, **u-blox NEO-M8N**, **MCP23017**, transoptorami, **MAX485**, zewnętrzną anteną **LoRa 868 MHz**, anteną GPS, przednią kamerą **ESP32-CAM** i 7-płytową **osłoną radiacyjną** (BME280, PMS5003, BH1750) | #21–#23, #61–#62, #64–#65, #70–#78, #82 |

---

## Wyniki weryfikacji geometrycznej i kinematycznej

- **Układ współrzędnych:** `X` szerokość (symetrycznie wokół `0`), `Y` długość (`-Y` tył, `+Y` przód), `Z` wysokość (`Z = 0.0 mm` powierzchnia gruntu).
- **Gabaryty całkowite:** `940.0 mm` (szer.) × `1039.5 mm` (dł.) × `1298.0 mm` (wys., z enkoderem tłoczka).
- **Rozstaw osi / kół:** `680 mm` (rozstaw osi) × `795 mm` (rozstaw kół — proporcja `0.855` optymalna dla napędu różnicowego skid-steer).
- **Prześwit pod ramą dolną:** **`230.0 mm`** (rama dolna `Z = 230..280 mm`).
- **Prześwit pod zamkniętą klapką kubka:** **`165.0 mm`**.
- **Kinematyka osi Z (skok 560 mm):**
  - Pozycja górna (spoczynkowa): ostrze grotu na `Z = +360.0 mm` (**65.0 mm** zapasu nad górną krawędzią kubka `Z = 295.0 mm`).
  - Pełne wbicie (`-560 mm`): ostrze grotu osiąga dokładnie **`Z = -200.0 mm`** (warstwa pomiarowa 0–20 cm), kolizja z ramą dolną = **`0.00 mm³`**.
- **Kinematyka osi X (kubek → czujnik 7w1):**
  - W pozycji poboru (`X = 0`) kubek ma `47.0 mm` zapasu do końcówek 3 igieł czujnika 7w1 (`X = +95 mm`); przejazd w `+X` o `~102 mm` wprowadza igły centralnie przez 2 mm membranę silikonową w środek rdzenia glebowego.
- **Poprawność brył OCCT:** **85 / 85 poprawnych (`0` błędnych)**.
- **Test kolizji między wszystkimi 15 parami podzespołów:** **0 twardych kolizji (`0.00 mm³`)**.

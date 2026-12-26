# Design review

issues · scope save · 19 must change, 1 should, 2 notes

## Must change

- **C1: no manufacturer part number** (bom: C1) 6.8n Capacitor_SMD:C_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **C2: no manufacturer part number** (bom: C2) 6.8u Capacitor_SMD:C_1210_3225Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **C3: no manufacturer part number** (bom: C3) 100n Capacitor_SMD:C_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **C4: no manufacturer part number** (bom: C4) 22u Capacitor_SMD:C_1812_4532Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **D1: no manufacturer part number** (bom: D1) 1N5373B Diode_THT:D_DO-201AD_P15.24mm_Horizontal has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **J1: no manufacturer part number** (bom: J1) VIN Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **J2: no manufacturer part number** (bom: J2) LOAD Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **Q1: no manufacturer part number** (bom: Q1) FDB33N25 Package_TO_SOT_SMD:TO-263-2 has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **Q2: no manufacturer part number** (bom: Q2) FDB3682 Package_TO_SOT_SMD:TO-263-2 has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R1: no manufacturer part number** (bom: R1) 383k Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R2: no manufacturer part number** (bom: R2) 10k Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R3: no manufacturer part number** (bom: R3) 10m Resistor_SMD:R_2512_6332Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R4: no manufacturer part number** (bom: R4) 10 Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R5: no manufacturer part number** (bom: R5) 102k Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R6: no manufacturer part number** (bom: R6) 4.99k Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R7, R8: no manufacturer part number** (bom: R7, R8) 100k Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R9: no manufacturer part number** (bom: R9) 2.2k Resistor_SMD:R_1206_3216Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **R10: no manufacturer part number** (bom: R10) 90.9k Resistor_SMD:R_0805_2012Metric has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.
- **U1: no manufacturer part number** (bom: U1) LTC4364HMS Package_SO:MSOP-16_3x4.039mm_P0.5mm has no MPN field, so it cannot be bought or assembled. Fix: Find the part (prefer the fab's basic or preferred parts: pcbparts jlc_search) and set the symbol's MPN field.

## Should

- **The fab's limits are not in the project's DRC rules** (fab: surge_stopper.kicad_dru) DRC does not check the board against the fab: tracks, holes, rings and clearances the fab cannot make pass unseen. Fix: Call fab_profile with action "drc" (the Fab panel's Write): it writes the fab's section and keeps every rule of the project's own.

## Notes

- **Board setup minimum min_text_height is 0.8 mm, the fab's is 1.0 mm** (fab) Source: https://jlcpcb.com/capabilities/pcb-capabilities, read 2026-12-26. The fab's section in the DRC rules already checks it; raising the board setup's own minimum keeps it if the section is ever removed. Fix: The person applies it from the Fab panel (Apply); an agent names it, never changes the board setup itself.
- **No Gerber and drill files in mfg/ yet** (outputs) A buy thread exports them when it orders; nothing to check before. Fix: Export Gerbers and drill files into mfg/<date>/ (kicad-cli pcb export gerbers / drill).

## Not checked

- Fab options and board size: the board has no fab file (<name>.fab.json) to check
- BOM stock, lifecycle and the fab's library class: no stock data published for this BOM yet
- DRC and ERC: run beside the design (the Checks panel); a full review waits for them fresh
- Agent-judged checks (datasheets against footprints): on demand and before an order

# Four-Layer Mixed-Signal Motor Telemetry PCB

**Revision B | KiCad 9.0.7 | Design verification complete; hardware not fabricated**

This project develops an editable four-layer PCB for a current-limited 12 V brushed DC motor test bench. It combines protected power entry, switching regulation, an integrated H-bridge, high-side current monitoring, temperature and tachometer inputs, and an ESP32-C3 telemetry controller. The objective is a practical instrumentation front end for a future predictive-maintenance experiment.

![KiCad 3D render of the actual PCB design](docs/board.png)

*Figure 1 — CAD render from the committed board file. This is not a photograph of manufactured hardware.*

## Engineering results

| Design parameter | Verified / calculated result |
|---|---:|
| Board size | 96 × 68 mm |
| Copper layers | 4 |
| Electrical components / M3 holes | 41 / 4 |
| Named electrical nets | 25 (plus 3 deliberately unconnected MCU pins) |
| Routed track segments / through vias | 415 / 45 |
| Total routed track length | 718.17 mm |
| KiCad electrical-rule check (ERC) | **0 errors, 0 warnings** |
| KiCad PCB design-rule check (DRC) | **0 violations** |
| Unconnected items | **0** |
| Schematic-to-PCB parity issues | **0** |
| Explicit schematic wires / junctions | 165 / 30 |
| Independently matched logical pins / physical numbered pads | 115 / 138 |
| Nominal supply-current sensing gain | 1.00 V/A |
| Current / temperature RC cutoff | 1.592 kHz |
| H-bridge internal current-trip setting | 1.143 A nominal |
| Planned bench continuous motor current | ≤ 0.8 A; not demonstrated |

The automated results are in [ERC report](results/erc.rpt), [DRC report](results/drc.json), [routing summary](results/routing_summary.json), and [analytical results](results/analysis.json), and [independent layout/netlist audit](results/layout_audit.json). KiCad checked the saved, zone-filled board independently of the custom routing algorithm.

## 1. Functional architecture

![Electrical system block diagram](docs/architecture.png)

The power path passes through a 2 A fuse (F1), series Schottky diode (D1), transient suppressor (D2) and bulk capacitance. A TSR 1-2433 module converts the protected bus to 3.3 V. A 50 mΩ high-side shunt and INA180A1 monitor the motor-stage supply path; the DRV8871 performs PWM drive and winding-current chopping. An ESP32-C3-WROOM-02U handles prospective digital control and acquisition.

**Measurement boundary:** the shunt measures motor-stage **supply current**, not the instantaneous winding current. Recirculation and the post-shunt bulk capacitor change the relationship between these quantities during PWM. The design offers an analog temperature input and a digital tach input; it does not claim vibration measurement, real-world diagnostic accuracy, tested firmware, or operational integration with the separate [Motor-Fault-AI](https://github.com/kottmoh/Motor-Fault-AI) project.

## 2. Electrical schematic and PCB

- [Full wired schematic (PDF, A2)](docs/motor_telemetry.pdf) · [SVG](docs/motor_telemetry.svg)
- [Native KiCad schematic](hardware/motor_telemetry.kicad_sch)
- [Native four-layer PCB](hardware/motor_telemetry.kicad_pcb)
- [KiCad project](hardware/motor_telemetry.kicad_pro)
- [Bill of materials](results/bom.csv)
- [Source design netlist](results/design_netlist.json) · [KiCad-exported schematic netlist (XML)](results/schematic_netlist.xml)

The schematic uses eight explicitly wired functional circuit blocks with junctions and shared rails. Net labels connect distant blocks without long crossing wires. The 165 explicit wire segments and 30 junctions are native KiCad schematic objects, not a picture of connections. The board uses a custom local symbol library and standard KiCad footprints; opening the complete project preserves symbol resolution and footprint references.

![Revision B wired electrical schematic](docs/schematic_preview.png)

*Open the PDF or SVG above for full-resolution pin names and component values.*

![KiCad top view of Revision B](docs/board_top.png)

![Board placement coordinate map](docs/placement.png)

| Copper layer | Design intent |
|---|---|
| F.Cu | Components, motor bus and signal routing |
| In1.Cu | Continuous ground reference plane (subject to clearances) |
| In2.Cu | 3.3 V distribution plane |
| B.Cu | Signal crossovers, ground copper fill |

![Front/rear copper plotted from KiCad](docs/copper.svg)

Individual KiCad copper plots: [front](docs/front_copper.svg) · [inner ground](docs/ground_plane.svg) · [inner 3.3 V](docs/logic_plane.svg) · [bottom](docs/bottom_copper.svg).

The geometry includes 0.20–0.75 mm trace widths; both motor output nets use 0.45 mm pad breakout and 0.50 mm main routing. The driver VM pad is 3.553 mm from C4 (100 nF) and 9.001 mm from C2 (100 µF), measured pad-center to pad-center (not routed path length). All 41 electrical-component reference designators are visible. The board uses nominal 0.65/0.30 mm routing vias, exposed-pad thermal vias provided by the standard footprints, and four M3 mounting holes. The 0.20 mm footprint drill requirement is explicitly accommodated in the project rules. Exact copper weight, dielectric spacing, finished thickness, fabrication capability, EMI and thermal rise require review before manufacturing.

## 3. Engineering analysis

### Current sensing and filtering

With the INA180A1 nominal gain of 20 V/V [2] and the 50 mΩ shunt,

$$V_{I} = I_{supply} R_{shunt} A_v = I_{supply}(0.050)(20) = 1.00 I_{supply}.$$

A 0.8 A supply current ideally produces 0.8 V at the amplifier output. A 100 nF capacitor and 1 kΩ resistor form a first-order low-pass filter:

$$f_c=\frac{1}{2\pi RC}=1591.55\ \mathrm{Hz}.$$

The same nominal RC is used at the temperature input; the tach input uses 1 kΩ and 10 nF (15.915 kHz nominal). These are ideal calculations, not a measured bandwidth, accuracy or ADC calibration.

![Analytical sensor transfer and RC response](docs/sensor_response.png)

### Current limit, power and temperature

The DRV8871 datasheet [1] gives a nominal current-setting constant of 64 kV. With 56 kΩ,

$$I_{TRIP,nom}=\frac{64000}{56000}=1.143\ \mathrm{A}.$$

This is a nominal **winding-current** trip value, not a supply limit or guaranteed continuous drive rating. At 0.8 A the approximate shunt dissipation is 0.032 W; using the DRV8871 typical combined on-resistance of 0.565 Ω, the ideal conduction-loss term is 0.362 W before switching, temperature, and other losses. The external TMP36 [5] nominal relation is V = 0.5 V + 0.01 V/°C × T.

![Ideal conduction losses and TMP36 transfer](docs/loss_and_temperature.png)

### Electrical interfaces

Pin numbering refers to the KiCad connector pad numbers, not a particular external cable assembly.

| Connector | Purpose | Pins in numerical order |
|---|---|---|
| J1 | Isolated, current-limited 12 V DC | VIN_RAW, GND |
| J2 | Brushed DC motor | MOTOR_A, MOTOR_B |
| J3 | 3.3 V UART | GND, MCU TX, MCU RX |
| J4 | External TMP36 | 3V3, GND, TEMP_RAW |
| J5 | 3.3 V open-drain tachometer | 3V3, GND, TACH_RAW |
| J6 | 3.3 V I²C expansion | 3V3, GND, SDA, SCL |

Use only correctly identified **3.3 V logic** for J3–J6. J3 does not supply adapter power. J5 is intended for open-drain tach outputs, not 5 V or 12 V logic.

## 4. Design verification and limitations

| Check | Evidence | Status |
|---|---|---|
| Schematic rules | KiCad ERC report | Pass |
| Copper/spacing, connectivity and mechanical rules | KiCad DRC JSON, zone-filled PCB | Pass |
| Netlist/footprint parity | KiCad DRC with schematic parity | Pass |
| Independent pin/pad cross-check | Exported KiCad XML and actual saved PCB, 115 logical pins and 138 numbered pads | Pass |
| Numerical design equations | Executable Python assertions and exported plots | Pass |
| Real PCB assembly / electrical bring-up | Not performed | Pending |
| ADC calibration, PWM/current measurement, thermal, EMI, regeneration | Not performed | Pending |
| Firmware, motor fault data acquisition | Planned | Pending |

**Not a fabrication or product-safety certification.** ERC/DRC only establish compliance with configured CAD rules, not component suitability, electrical accuracy, or functional safety. The TVS is intended for transients, not sustained motor regeneration. The reverse-polarity diode blocks energy returning to the external supply. Before fabrication, have a qualified engineer check energy management, the complete parts and land patterns (including capacitors, fusing, terminal blocks and the module), the selected stackup, copper current density, component ratings, ERC/DRC settings, antenna placement and thermal design. Do not connect to mains, high-energy battery packs, or unreviewed motors. See [bring-up plan](docs/bringup.md).

## 5. Revision history

| Revision | Engineering change |
|---|---|
| A | Initial CAD prototype; label-only schematic and preliminary routing |
| B | Replaced label-only representation with wired circuit blocks; moved driver bypass and bulk capacitors closer to VM; widened motor output breakouts and routing; improved PGND connection; placed all 41 reference designators; regenerated actual CAD plots and independently audited schematic-to-PCB connectivity |

Revision B checks passed on the saved schematic and zone-filled PCB. This is CAD verification, not physical testing.

## 6. Repository and reproduction

| Folder | Contents |
|---|---|
| hardware/ | Native schematic, PCB, project configuration and local symbols |
| tools/ | Source-of-truth parts/netlist, deterministic schematic/board generator, zone fill, analyses and checks |
| results/ | KiCad verification reports, BOM, netlist, placement and numeric results |
| docs/ | CAD render, schematic and copper plots, analytical plots and bring-up plan |

Install KiCad 9, Python 3 with NumPy and Matplotlib, and the KiCad footprint libraries. Open the project directly with KiCad, or reproduce the artifacts using the commands below. The generators overwrite the hardware sources; work on a copy if editing manually. Track UUIDs and report timestamps can differ across regenerations.

```powershell
# Set paths to your installation.
$env:KICAD9_FOOTPRINT_DIR = "C:\Program Files\KiCad\9.0\share\kicad\footprints"
$kicad = "C:\Program Files\KiCad\9.0\bin"
python tools/generate_schematic.py
& "$kicad\python.exe" tools/generate_board.py
& "$kicad\python.exe" tools/fill_zones.py hardware/motor_telemetry.kicad_pcb
python tools/engineering_analysis.py
Push-Location hardware
& "$kicad\kicad-cli.exe" sch erc --exit-code-violations -o ../results/erc.rpt motor_telemetry.kicad_sch
& "$kicad\kicad-cli.exe" pcb drc --schematic-parity --format json --exit-code-violations -o ../results/drc.json motor_telemetry.kicad_pcb
& "$kicad\kicad-cli.exe" sch export netlist --format kicadxml -o ../results/schematic_netlist.xml motor_telemetry.kicad_sch
Pop-Location
& "$kicad\python.exe" tools/layout_audit.py
python tools/verify_artifacts.py
```

The custom router uses A* on the front and bottom copper layers, controlled trace widths, via placement, pad fanout and inner-layer plane fills. KiCad's checker, rather than the router itself, establishes the recorded final rule-check results.

## 7. References

1. Texas Instruments, [*DRV8871 Brushed DC Motor Driver With Internal Current Sense*](https://www.ti.com/lit/ds/symlink/drv8871.pdf), data sheet — pinout, current-setting relation, on-resistance, thermal-pad and decoupling guidance.
2. Texas Instruments, [*INA180 High- and Low-Side Voltage Output Current-Sense Amplifier*](https://www.ti.com/lit/ds/symlink/ina180.pdf), data sheet — gain, common-mode voltage and pinout.
3. Espressif Systems, [*ESP32-C3-WROOM-02 / ESP32-C3-WROOM-02U Datasheet*](https://documentation.espressif.com/esp32-c3-wroom-02_datasheet_en.pdf) — module pinout and strapping.
4. Espressif Systems, [*ESP32-C3 Hardware Design Guidelines: Schematic Checklist*](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html) — power supply, reset, boot and ADC design guidance.
5. Analog Devices, [*TMP35/TMP36/TMP37 Low Voltage Temperature Sensors*](https://www.analog.com/media/en/technical-documentation/data-sheets/TMP35_36_37.pdf), data sheet — temperature transfer and supply range.
6. TRACO Power, [*TSR 1 Series DC/DC Switching Regulator*](https://www.tracopower.com/sites/default/files/products/datasheets/tsr1_datasheet.pdf), data sheet — input and output ratings.
7. Littelfuse, [*0458002, 458 Series Nano² Fuse*](https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/surface-mount-fuses/nano-2-fuses/458/0458002) — 2 A, 1206 fuse.
8. Littelfuse, [*SMAJ Series TVS Diodes*](https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smaj) — transient suppression selection.
9. KiCad, [*KiCad 9 Command-Line Interface Documentation*](https://docs.kicad.org/9.0/en/cli/cli.html) — electrical, design-rule and export commands.

---

**Portfolio project:** editable design and reproducible CAD/analytical verification. Physical validation remains future work.

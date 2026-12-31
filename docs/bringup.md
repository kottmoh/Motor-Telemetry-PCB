# Proposed bench bring-up plan (not executed)

**Do not fabricate or energize this revision without an independent hardware review.** The following is an engineering verification plan; there are no physical measurements in this repository.

## Review gate

- Confirm specific orderable components and datasheet land patterns against the BOM (including fuse I²t/inrush, capacitor diameter/ESR, terminal wiring, connector pin numbering, thermal via assembly).
- Confirm PCB house supports the stackup, copper weight, 0.20 mm minimum footprint drill, finished thickness, and mask registration; review via tenting / exposed-pad paste and solder escape.
- Review independent overheating and regenerative-energy protection. A unidirectional input diode prevents energy return to the supply; TVS is not a continuous braking sink. Ensure the chosen motor and drive conditions do not exceed VM or INA180 input limits.
- Verify all current-return paths, trace temperature rise, fault current and safe enclosure. No mains or high-energy power sources.
- Verify external UART, TMP36, tach, and I²C pin mapping, ADC attenuation/calibration, and antenna selection. Default operation should keep radio and motor disabled.

## Planned measurements

| Phase | Planned verification | Acceptance / stop condition |
|---|---|---|
| Unpowered | Polarity, short/continuity checks, visual inspection | No unintended shorts; correct orientation and assembly |
| Logic only | Current-limited isolated DC supply, motor detached; observe 3.3 V rail and reset | Within regulator and MCU data-sheet limits; stop for unexpected current or heat |
| Sensor calibration | Known meter/current references, calibrated temperature reference, pulse generator | Determine offset, gain and repeatability; do not assume ideal accuracy |
| PWM unloaded | Observe PWM and DRV8871 output with appropriate differential instrumentation | Correct command states and no unsafe bus rise |
| Low-load motor | Guarded motor, conservative current limits, forward operation | Capture supply current, tach, temperature, VM; stop for unexpected heating or supply rise |
| Thermal and disturbance | Step load only within reviewed envelope; assess temperature and noise | Apply datasheet/engineering limits; stop outside safe operating range |
| Data collection | Timestamped packets with units, operating state and sensor quality | Characterize missing data and calibrations before training or inference |

The planned continuous motor current is no more than 0.8 A and is **not** a validated rating. The DRV8871 nominal internal winding-current trip is 1.14 A. A current-limited isolated supply, guarded motor, suitable instrumentation and competent supervision are prerequisites. Do not exercise braking or reversal until regeneration has been explicitly addressed.

## Planned telemetry interface

An eventual firmware output could use a timestamp, calibrated supply current in A, external sensor temperature in °C, and tach-derived speed in rpm. RPM = 60 × pulse_frequency / pulses_per_revolution. Temperature/current ADC values must be calibrated; supply current cannot substitute directly for winding current. A compatible dataset schema and real acquisition must be implemented before connecting the PCB to the separate AI project.

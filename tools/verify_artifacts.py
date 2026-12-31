"""Independently audit generated artifacts using standard Python only."""
import csv, json, math, re
from pathlib import Path
p=Path(__file__).resolve().parents[1]; r=p/"results"
from design import PARTS, NETS
net=json.loads((r/"design_netlist.json").read_text(encoding="utf-8-sig"))
bom=list(csv.DictReader((r/"bom.csv").open(encoding="utf-8-sig")))
drc=json.loads((r/"drc.json").read_text(encoding="utf-8-sig"))
route=json.loads((r/"routing_summary.json").read_text(encoding="utf-8-sig"))
a=json.loads((r/"analysis.json").read_text(encoding="utf-8-sig"))
erc=(r/"erc.rpt").read_text(encoding="utf-8-sig")
layout=json.loads((r/"layout_audit.json").read_text(encoding="utf-8"))
tests={
    "Independent PCB/XML netlist audit passes":not layout["errors"] and layout["logical_pins_compared"]==115 and layout["physical_numbered_pads_compared"]==138 and layout["drawn_wire_segments"]==165 and layout["junctions"]==30 and layout["visible_reference_designators"]==41,
    "BOM and netlist match 41 parts":len(bom)==len(net)==len(PARTS)==41 and set(net)=={s.ref for s in PARTS} and {x["Reference"] for x in bom}==set(net),
    "25 distinct named nets and verified pin map":len(NETS)==25 and all(net[s.ref]["pins"]==s.pins for s in PARTS),
    "Four copper layers, no router failures":route["copper_layers"]==4 and not route["unrouted_algorithm"],
    "ERC reports zero errors and warnings":bool(re.search(r"ERC messages:\s*0\s+Errors\s+0\s+Warnings\s+0",erc)),
    "DRC reports no violations, unconnected or parity items":all(k in drc and not drc[k] for k in ("violations","unconnected_items","schematic_parity")),
    "Analytical results match formulas":math.isclose(a["current_transfer_V_per_A"],.05*20) and math.isclose(a["current_trip_nominal_A"],64/56) and math.isclose(a["current_filter_fc_Hz"],1/(2*math.pi*.0001)),
    "Native KiCad files and figures available":all((p/f).is_file() and (p/f).stat().st_size>1000 for f in ("hardware/motor_telemetry.kicad_pcb","hardware/motor_telemetry.kicad_sch","hardware/motor_telemetry.kicad_pro","docs/board.png","docs/board_top.png","docs/schematic_preview.png","docs/motor_telemetry.pdf","docs/front_copper.svg","docs/ground_plane.svg","docs/logic_plane.svg","docs/bottom_copper.svg","docs/architecture.png","docs/motor_telemetry.svg","docs/copper.svg","docs/sensor_response.png","docs/loss_and_temperature.png","docs/placement.png")),
}
result={"passed":sum(tests.values()),"total":len(tests),"checks":tests}
(r/"artifact_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
assert all(tests.values())

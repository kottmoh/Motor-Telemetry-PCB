"""Read independently exported KiCad XML and the saved native PCB; fail on any net mismatch."""
from pathlib import Path
from collections import defaultdict
import json, math, re, xml.etree.ElementTree as ET
import pcbnew as k

root = Path(__file__).resolve().parents[1]
results = root / "results"
expected = json.loads((results / "design_netlist.json").read_text(encoding="utf-8"))
route = json.loads((results / "routing_summary.json").read_text(encoding="utf-8"))
xml_path = results / "schematic_netlist.xml"
xml_text = xml_path.read_text(encoding="utf-8")
# Remove only the exporting machine's private absolute path.
xml_text = re.sub(r"<source>[^<]*motor_telemetry\.kicad_sch</source>",
                  "<source>hardware/motor_telemetry.kicad_sch</source>", xml_text, count=1)
xml_path.write_text(xml_text, encoding="utf-8")
xml = ET.fromstring(xml_text)
xml_refs = {c.attrib["ref"] for c in xml.findall("./components/comp")}
xml_pins = {}
for net in xml.findall("./nets/net"):
    for node in net.findall("node"):
        xml_pins[(node.attrib["ref"], node.attrib["pin"])] = net.attrib["name"]
wanted = {(ref,pin): name for ref, data in expected.items() for pin,name in data["pins"].items()}
def matches(name, actual):
    return actual == "/" + name if name is not None else actual.startswith("unconnected-(")
board = k.LoadBoard(str(root / "hardware/motor_telemetry.kicad_pcb"))
fps = {f.GetReference():f for f in board.GetFootprints()}
pcb_pins = defaultdict(list)
for ref,f in fps.items():
    for p in f.Pads():
        if p.GetNumber():
            pcb_pins[(ref,p.GetNumber())].append(p.GetNetname())
errors = []
if xml_refs != set(expected): errors.append("Schematic component set mismatch")
if set(xml_pins) != set(wanted): errors.append("Schematic logical pin set mismatch")
if set(pcb_pins) != set(wanted): errors.append("PCB numbered pad set mismatch")
for key, value in wanted.items():
    if not matches(value, xml_pins.get(key,"")):
        errors.append(f"Schematic {key} expected {value}; got {xml_pins.get(key)}")
    if not pcb_pins.get(key) or any(n != xml_pins.get(key) for n in pcb_pins[key]):
        errors.append(f"PCB {key} expected {xml_pins.get(key)}; got {pcb_pins.get(key)}")
tracks = [t for t in board.GetTracks() if not isinstance(t,k.PCB_VIA)]
vias = [t for t in board.GetTracks() if isinstance(t,k.PCB_VIA)]
length = sum(k.ToMM(t.GetLength()) for t in tracks)
zones = [{"layer":board.GetLayerName(z.GetLayer()),"net":z.GetNetname(),"filled":z.IsFilled()} for z in board.Zones()]
if not all(z["filled"] for z in zones): errors.append("Unfilled zones")
visible = sum(fps[r].Reference().IsVisible() for r in expected)
if visible != len(expected): errors.append("Invisible reference designator")
if board.GetCopperLayerCount() != 4 or set(fps)-set(expected) != {"H1","H2","H3","H4"}: errors.append("Layer/physical footprint mismatch")
if len(tracks)!=route["segments"] or len(vias)!=route["vias"] or not math.isclose(length,route["track_length_mm"],abs_tol=.01): errors.append("Routing statistics mismatch")
motor_widths={n:sorted({round(k.ToMM(t.GetWidth()),3) for t in tracks if t.GetNetname()=="/"+n}) for n in ("MOTOR_A","MOTOR_B")}
if any(not w or min(w)<.45 for w in motor_widths.values()): errors.append("Motor output width below 0.45 mm")
def pos(ref,pin):
    p=next(p for p in fps[ref].Pads() if p.GetNumber()==pin).GetPosition()
    return (k.ToMM(p.x),k.ToMM(p.y))
sch=(root/"hardware/motor_telemetry.kicad_sch").read_text(encoding="utf-8")
audit = {
    "revision":"B", "schematic_components":len(xml_refs), "logical_pins_compared":len(wanted),
    "physical_numbered_pads_compared":sum(len(p) for p in pcb_pins.values()),
    "named_nets":len({n for n in wanted.values() if n is not None}),
    "drawn_wire_segments":len(re.findall(r"\(wire\s+\(pts",sch)),
    "junctions":len(re.findall(r"\(junction\s+\(at",sch)),
    "copper_layers":board.GetCopperLayerCount(),"visible_reference_designators":visible,
    "track_segments":len(tracks),"discrete_routing_vias":len(vias),"track_length_mm":round(length,3),
    "filled_zones":zones,"motor_output_trace_widths_mm":motor_widths,
    "driver_VM_to_C4_positive_pad_center_mm":round(math.dist(pos("U2","5"),pos("C4","1")),3),
    "driver_VM_to_C2_positive_pad_center_mm":round(math.dist(pos("U2","5"),pos("C2","1")),3),
    "errors":errors}
(results/"layout_audit.json").write_text(json.dumps(audit,indent=2)+"\n",encoding="utf-8")
print(json.dumps(audit,indent=2))
assert not errors

"""Generate the editable KiCad 9 schematic and custom symbol library."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import json, math
from design import PARTS, SYMS, NETS
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"hardware"
PROJECT="motor_telemetry"
ROOT_ID=str(uuid5(NAMESPACE_URL,"motor-telemetry-pcb/schematic-v1"))

def uid(s): return str(uuid5(NAMESPACE_URL,"motor-telemetry-pcb/"+s))
def q(s): return json.dumps(str(s),ensure_ascii=False)
def num(x): return str(round(x,4)).rstrip("0").rstrip(".") if isinstance(x,float) else str(x)
def xy(x,y): return f"{num(x)} {num(y)}"
def prop(k,v,x,y,size=1.27,hide=False):
    return f'(property {q(k)} {q(v)} (at {xy(x,y)} 0) (effects (font (size {size} {size}))'+(' (hide yes)' if hide else '')+'))'
def line(x1,y1,x2,y2):
    return f'(polyline (pts (xy {xy(x1,y1)}) (xy {xy(x2,y2)})) (stroke (width 0.254) (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2,fill="none"):
    return f'(rectangle (start {xy(x1,y1)}) (end {xy(x2,y2)}) (stroke (width 0.254) (type default)) (fill (type {fill})))'
def pin_pos(sym):
    pins=SYMS[sym]
    if sym in ("Res","Fuse","Cap","CapPol","Diode","TVS","Switch"):
        xp=5.08
        return [(n,lab,typ,-xp if side=="L" else xp,0,0 if side=="L" else 180,2.54,side) for n,lab,typ,side in pins]
    # Rectangular part bodies with pin rows aligned to 2.54 mm.
    width=7.62 if sym not in ("MCU","Driver","Sense","Buck") else (10.16 if sym=="MCU" else 7.62)
    out=[]
    for side in ["L","R"]:
        pp=[p for p in pins if p[3]==side]
        max_n=max(sum(p[3]=="L" for p in pins),sum(p[3]=="R" for p in pins))
        top=(max_n-1)*1.27
        for i,(n,lab,typ,_) in enumerate(pp):
            out.append((n,lab,typ,-width-2.54 if side=="L" else width+2.54,top-i*2.54,0 if side=="L" else 180,2.54,side))
    return out
def body(sym):
    if sym in ("Res","Fuse"):
        s=rect(-2.54,1.016,2.54,-1.016)
        return s+(line(-2.54,0,2.54,0) if sym=="Fuse" else "")
    if sym in ("Cap","CapPol"):
        return line(-.762,-1.778,-.762,1.778)+line(.762,-1.778,.762,1.778)+line(-2.54,0,-.762,0)+line(.762,0,2.54,0)+(line(-1.8,2.25,-.8,2.25)+line(-1.3,1.75,-1.3,2.75) if sym=="CapPol" else "")
    if sym=="Diode":
        return f'(polyline (pts (xy -2.54 1.778) (xy 1.27 0) (xy -2.54 -1.778) (xy -2.54 1.778)) (stroke (width 0.254) (type default)) (fill (type background)))'+line(1.27,-1.778,1.27,1.778)+line(1.27,0,2.54,0)
    if sym=="TVS":
        return f'(polyline (pts (xy 2.54 1.778) (xy -1.27 0) (xy 2.54 -1.778) (xy 2.54 1.778)) (stroke (width 0.254) (type default)) (fill (type background)))'+line(-1.27,-1.778,-1.27,1.778)+line(-2.54,0,-1.27,0)
    if sym=="Switch": return line(-2.54,0,2.1,1.5)
    if sym=="Flag": return line(7.62,0,1.0,0)+line(1.0,0,2.5,1.5)+line(1.0,0,2.5,-1.5)
    width=10.16 if sym=="MCU" else 7.62
    h=max(sum(p[3]=="L" for p in SYMS[sym]),sum(p[3]=="R" for p in SYMS[sym]))*1.27+1.27
    return rect(-width,h,width,-h,"background")
def library_symbol(sym,qualified=True):
    name=f"MotorTelemetry:{sym}" if qualified else sym
    isflag=sym=="Flag"
    prefix={"Res":"R","Fuse":"F","Cap":"C","CapPol":"C","Diode":"D","TVS":"D","Switch":"SW","Conn2":"J","Conn3":"J","Conn4":"J","Flag":"#FLG"}.get(sym,"U")
    pins=[]
    for n,lab,typ,x,y,ang,length,_ in pin_pos(sym):
        pins.append(f'(pin {typ} line (at {xy(x,y)} {ang}) (length {length}) (name {q(lab)} (effects (font (size 1.016 1.016)))) (number {q(n)} (effects (font (size 1.016 1.016)))))')
    return f'(symbol {q(name)} (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom {"no" if isflag else "yes"}) (on_board {"no" if isflag else "yes"}) {prop("Reference",prefix,0,0)} {prop("Value",sym,0,0)} {prop("Footprint","",0,0,hide=True)} {prop("Datasheet","",0,0,hide=True)} {prop("Description","Motor telemetry schematic symbol",0,0,hide=True)} (symbol {q(sym+"_0_1")} {body(sym)}) (symbol {q(sym+"_1_1")} {" ".join(pins)}))'
def label(net,x,y,side,tag):
    # Label origin at wire end. 180 faces left; 0 faces right.
    angle=180 if side=="L" else 0
    just="right" if side=="L" else "left"
    return f'(label {q(net)} (at {xy(x,y)} {angle}) (effects (font (size 1.0 1.0)) (justify {just} bottom)) (uuid {q(uid(tag+"label"))}))'
def wire(x1,y1,x2,y2,tag):
    return f'(wire (pts (xy {xy(x1,y1)}) (xy {xy(x2,y2)})) (stroke (width 0) (type default)) (uuid {q(uid(tag+"wire"))}))'
def instance(ref,value,sym,fp,pins,sx,sy,url="",note="",flag=False):
    sx,sy=round(sx/1.27)*1.27,round(sy/1.27)*1.27
    spos=pin_pos(sym)
    height=max(abs(p[4]) for p in spos)+2.54
    title_y=sy-height-4.0
    if sym in ("Conn2","Conn3","Conn4"): title_y=sy-height-2.54
    if flag: title_y=sy-3
    pinitems=" ".join(f'(pin {q(p[0])} (uuid {q(uid(ref+"pin"+p[0]))}))' for p in spos)
    s=f'(symbol (lib_id {q("MotorTelemetry:"+sym)}) (at {xy(sx,sy)} 0) (unit 1) (exclude_from_sim no) (in_bom {"no" if flag else "yes"}) (on_board {"no" if flag else "yes"}) (dnp no) (uuid {q(uid(ref))}) {prop("Reference",ref,sx,title_y,1.27,flag)} {prop("Value",value,sx,title_y+1.75,1.1,flag)} {prop("Footprint",fp,sx,sy,hide=True)} {prop("Datasheet",url,sx,sy,hide=True)} {prop("Description",note,sx,sy,hide=True)} {pinitems} (instances (project {q(PROJECT)} (path {q("/"+ROOT_ID)} (reference {q(ref)}) (unit 1)))))'
    more=[s]
    for n,lab,typ,x,y,ang,length,side in spos:
        xx,yy=sx+x,sy-y; net=pins.get(n)
        tag=ref+"-"+n
        if net is None:
            more.append(f'(no_connect (at {xy(xx,yy)}) (uuid {q(uid(tag+"nc"))}))')
        else:
            xx2=xx+(-2.54 if side=="L" else 2.54)
            more.extend([wire(xx,yy,xx2,yy,tag),label(net,xx2,yy,side,tag)])
    return "\n".join(more)
def header(text,x,y,sz=2.0):
    return f'(text {q(text)} (at {xy(x,y)} 0) (effects (font (size {sz} {sz}) (bold yes)) (justify left)) (uuid {q(uid("heading-"+text))}))'

def main():
    HW.mkdir(exist_ok=True)
    libs="\n".join(library_symbol(sym) for sym in SYMS)
    libfile='(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+"\n".join(library_symbol(sym,False) for sym in SYMS)+')\n'
    (HW/"MotorTelemetry.kicad_sym").write_text(libfile,encoding="utf-8")
    (HW/"sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "MotorTelemetry")(type "KiCad")(uri "${KIPRJMOD}/MotorTelemetry.kicad_sym")(options "")(descr "Local design symbols")))\n',encoding="utf-8")
    statements=[header("01  PROTECTED POWER INPUT / 3.3 V CONVERSION",10.16,13.97),header("02  MOTOR DRIVE / CURRENT REGULATION",10.16,58.42),header("03  HIGH-SIDE CURRENT MONITOR",10.16,113.03),header("04  ESP32-C3 PROCESSING / UART / BOOT",10.16,151.13),header("05  SENSOR CONNECTORS AND FILTERS",224.79,113.03)]
    statements += [instance(p.ref,p.value,p.symbol,p.footprint,p.pins,*p.sch,p.url,p.note) for p in PARTS]
    for i,(net,pos) in enumerate([("VIN_RAW",(23,45.72)),("VPROT",(76,45.72)),("VM",(125,45.72)),("GND",(175,45.72))],1):
        statements.append(instance(f"#FLG0{i}","PWR_FLAG","Flag","",{"1":net},*pos,flag=True))
    s=f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid {q(ROOT_ID)}) (paper "A3") (title_block (title "Motor telemetry controller - protected 12 V DC") (date "2026-12-31") (rev "A") (comment 1 "Design-only prototype - no fabricated hardware or measured performance")) (lib_symbols {libs})\n'+"\n".join(statements)+'\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n'
    (HW/f"{PROJECT}.kicad_sch").write_text(s,encoding="utf-8")
    # Deterministic manifest for cross-check and parts planning; this is not a supplier quote.
    import csv
    with (ROOT/"results"/"bom.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["Reference","Value","Footprint","Manufacturer","Suggested MPN","Datasheet","Notes"])
        for p in PARTS: w.writerow([p.ref,p.value,p.footprint,p.manufacturer,p.mpn,p.url,p.note])
    (ROOT/"results"/"design_netlist.json").write_text(json.dumps({p.ref:{"value":p.value,"footprint":p.footprint,"pins":p.pins} for p in PARTS},indent=2),encoding="utf-8")
    print(f"Generated {len(PARTS)} schematic components; {len(NETS)} named nets.")
if __name__=="__main__": main()

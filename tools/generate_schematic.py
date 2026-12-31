"""Generate a native KiCad schematic with explicit wired functional circuits.
Coordinates are on a 1.27 mm grid. Local labels connect blocks only; every component pin
is validated against the wire geometry and source-of-truth net assignments.
"""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
from collections import defaultdict
import json,csv,math
from design import PARTS,SYMS,NETS
ROOT=Path(__file__).resolve().parents[1]; HW=ROOT/"hardware"; PROJECT="motor_telemetry"
ROOT_ID=str(uuid5(NAMESPACE_URL,"motor-telemetry-pcb/schematic-v1"))
G=1.27
def uid(s): return str(uuid5(NAMESPACE_URL,"motor-telemetry-pcb/"+s))
def q(s): return json.dumps(str(s),ensure_ascii=False)
def fmt(v): return f"{float(v):.4f}".rstrip("0").rstrip(".")
def xy(x,y):return f"{fmt(x*G)} {fmt(y*G)}"
def prop(k,v,x,y,size=1.27,hide=False,just=None,angle=0):
    return f'(property {q(k)} {q(v)} (at {xy(x,y)} {angle}) (effects (font (size {size} {size}))'+(f' (justify {just})' if just else '')+(' (hide yes)' if hide else '')+'))'
def line(x1,y1,x2,y2):
    return f'(polyline (pts (xy {xy(x1,y1)}) (xy {xy(x2,y2)})) (stroke (width 0.254) (type default)) (fill (type none)))'
def rect(x1,y1,x2,y2,fill="none"):
    return f'(rectangle (start {xy(x1,y1)}) (end {xy(x2,y2)}) (stroke (width 0.254) (type default)) (fill (type {fill})))'
PASSIVE={"Res","Fuse","Cap","CapPol","Diode","TVS","Switch"}
# Pin direction and position in symbol-local coordinates (y up).
SYMS=dict(SYMS)
SYMS["Conn2L"]=[("1","1","passive","L"),("2","2","passive","L")]
LAYOUT={
 "Conn2":(6,4,{1:(8,1,"R"),2:(8,-1,"R")}),
 "Conn2L":(6,5,{1:(-8,3,"L"),2:(-8,-3,"L")}),
 "Conn3":(6,6,{1:(8,3,"R"),2:(8,0,"R"),3:(8,-3,"R")}),
 "Conn4":(6,7,{1:(8,4,"R"),2:(8,1,"R"),3:(8,-2,"R"),4:(8,-5,"R")}),
 "Buck":(8,6,{1:(-10,0,"L"),2:(0,-8,"B"),3:(10,0,"R")}),
 "Driver":(12,11,{1:(-6,-13,"B"),2:(-14,6,"L"),3:(-14,0,"L"),4:(-14,-6,"L"),5:(0,13,"T"),6:(14,3,"R"),7:(0,-13,"B"),8:(14,-3,"R"),9:(6,-13,"B")}),
 "Sense":(10,7,{1:(12,0,"R"),2:(0,-9,"B"),3:(-12,3,"L"),4:(-12,-3,"L"),5:(0,9,"T")}),
 "MCU":(16,17,{1:(0,19,"T"),2:(-18,12,"L"),3:(18,12,"R"),4:(18,8,"R"),5:(18,4,"R"),6:(18,0,"R"),7:(-18,4,"L"),8:(-18,8,"L"),9:(-6,-19,"B"),10:(18,-4,"R"),11:(18,-8,"R"),12:(18,-12,"R"),13:(-18,-8,"L"),14:(-18,-12,"L"),15:(-18,-16,"L"),16:(-18,0,"L"),17:(-18,-4,"L"),18:(-18,-6,"L"),19:(6,-19,"B")}),
 "Flag":(1,2,{1:(0,-4,"B")})
}
# Use non-overlapping analog pin rows for the MCU.
LAYOUT["MCU"][2][18]=(-18,-7,"L")
LAYOUT["MCU"][2][13]=(-18,-10,"L")
LAYOUT["MCU"][2][14]=(-18,-13,"L")
def pin_pos(sym):
    if sym in PASSIVE:
        return [(n,lab,typ,-4 if side=="L" else 4,0,0 if side=="L" else 180,2,side) for n,lab,typ,side in SYMS[sym]]
    _,_,m=LAYOUT[sym];out=[]
    for n,lab,typ,_ in SYMS[sym]:
        x,y,side=m[int(n)];out.append((n,lab,typ,x,y,{"L":0,"R":180,"T":270,"B":90}[side],2,side))
    return out
def body(sym):
    if sym=="Res":return rect(-2,.75,2,-.75)
    if sym=="Fuse":return rect(-2,.75,2,-.75)+line(-2,0,2,0)
    if sym in {"Cap","CapPol"}:
        s=line(-.6,-1.6,-.6,1.6)+line(.6,-1.6,.6,1.6)+line(-2,0,-.6,0)+line(.6,0,2,0)
        return s+(line(-1.8,2,-.8,2)+line(-1.3,1.5,-1.3,2.5) if sym=="CapPol" else "")
    if sym=="Diode":
        return f'(polyline (pts (xy {xy(-2,1.4)}) (xy {xy(1,0)}) (xy {xy(-2,-1.4)}) (xy {xy(-2,1.4)})) (stroke (width 0.254) (type default)) (fill (type background)))'+line(1,-1.4,1,1.4)+line(1,0,2,0)+line(1,1.4,.5,1.4)+line(1,-1.4,1.5,-1.4)
    if sym=="TVS":
        return f'(polyline (pts (xy {xy(2,1.4)}) (xy {xy(-1,0)}) (xy {xy(2,-1.4)}) (xy {xy(2,1.4)})) (stroke (width 0.254) (type default)) (fill (type background)))'+line(-1,-1.4,-1,1.4)+line(-2,0,-1,0)+line(-1,1.4,-.5,1.4)+line(-1,-1.4,-1.5,-1.4)
    if sym=="Switch":return line(-2,0,1.6,1.3)+line(1.5,0,2,0)
    if sym=="Flag":return line(0,-2,0,1)+line(0,1,1.4,2.1)+line(1.4,2.1,0,3.2)+line(0,3.2,-1.4,2.1)+line(-1.4,2.1,0,1)
    w,h,_=LAYOUT[sym]
    return rect(-w,h,w,-h,"background")
def library_symbol(sym,qualified=True):
    name=f"MotorTelemetry:{sym}" if qualified else sym
    flag=sym=="Flag"
    prefix={"Res":"R","Fuse":"F","Cap":"C","CapPol":"C","Diode":"D","TVS":"D","Switch":"SW","Conn2":"J","Conn2L":"J","Conn3":"J","Conn4":"J","Flag":"#FLG"}.get(sym,"U")
    pins=[]
    for n,lab,typ,x,y,ang,length,side in pin_pos(sym):
        # IC pin names/numbers are shown; passive pin names are blank.
        pins.append(f'(pin {typ} line (at {xy(x,y)} {ang}) (length {fmt(length*G)}) (name {q(lab)} (effects (font (size 1.016 1.016)))) (number {q(n)} (effects (font (size 1.016 1.016)))))')
    hide_names=" (pin_names (offset 0.508))" if sym not in PASSIVE else " (pin_names (offset 0.508) (hide yes))"
    return f'(symbol {q(name)}{hide_names} (exclude_from_sim no) (in_bom {"no" if flag else "yes"}) (on_board {"no" if flag else "yes"}) {prop("Reference",prefix,0,0)} {prop("Value",sym,0,0)} {prop("Footprint","",0,0,hide=True)} {prop("Datasheet","",0,0,hide=True)} {prop("Description","Motor telemetry schematic symbol",0,0,hide=True)} (symbol {q(sym+"_0_1")} {body(sym)}) (symbol {q(sym+"_1_1")} {" ".join(pins)}))'
def label(net,p,side="R",tag=""):
    angle=180 if side=="L" else 0; just="right" if side=="L" else "left"
    return f'(label {q(net)} (at {xy(*p)} {angle}) (effects (font (size 1.15 1.15)) (justify {just} bottom)) (uuid {q(uid("label-"+net+str(p)+tag))}))'
def wire(a,b,tag):
    return f'(wire (pts (xy {xy(*a)}) (xy {xy(*b)})) (stroke (width 0) (type default)) (uuid {q(uid(tag))}))'
def text(s,x,y,sz=1.4,bold=False):
    return f'(text {q(s)} (at {xy(x,y)} 0) (effects (font (size {sz} {sz})'+(" (bold yes)" if bold else "")+f') (justify left)) (uuid {q(uid("text-"+s+str(x)+str(y)))}))'
def header(s,x,y):return text(s,x,y,2.15,True)
specs={p.ref:p for p in PARTS}; placed={}; pinmap={}; statements=[]; segs=defaultdict(list); labs=defaultdict(list)
def pin(ref,n):return pinmap[(ref,str(n))][1]
def place(ref,x,y,angle=0,sym=None,flagnet=None):
    flag=flagnet is not None
    p=None if flag else specs[ref];sym=sym or ("Flag" if flag else p.symbol)
    pins={"1":flagnet} if flag else p.pins;value="PWR_FLAG" if flag else p.value
    fp="" if flag else p.footprint;url="" if flag else p.url;note="" if flag else p.note
    pp=pin_pos(sym); byname={a[0]:a for a in pp}
    assert set(pins)==set(byname),ref
    if sym in PASSIVE:
        if angle in (90,270):
            rx,ry=x+2.5,y-1.5;vx,vy=x+2.5,y+.4;just="left"
        else:
            rx,ry=x,y-3.8;vx,vy=x,y-2;just=None
    elif flag:rx,ry=x,y-4;vx,vy=x,y-4;just=None
    else:
        _,h,_=LAYOUT[sym];rx,ry=x,y-h-3.8;vx,vy=x,y-h-2;just=None
        if sym in ("Driver","Sense","MCU"):rx,ry=x+(12 if sym=="MCU" else 6),y-h-3.8;vx,vy=x+(12 if sym=="MCU" else 6),y-h-2
    pinitems=" ".join(f'(pin {q(z[0])} (uuid {q(uid(ref+"pin"+z[0]))}))' for z in pp)
    statements.append(f'(symbol (lib_id {q("MotorTelemetry:"+sym)}) (at {xy(x,y)} {angle}) (unit 1) (exclude_from_sim no) (in_bom {"no" if flag else "yes"}) (on_board {"no" if flag else "yes"}) (dnp no) (uuid {q(uid(ref))}) {prop("Reference",ref,rx,ry,1.27,flag,just,90 if angle in (90,270) else 0)} {prop("Value",value,vx,vy,1.15,flag,just,90 if angle in (90,270) else 0)} {prop("Footprint",fp,x,y,hide=True)} {prop("Datasheet",url,x,y,hide=True)} {prop("Description",note,x,y,hide=True)} {pinitems} (instances (project {q(PROJECT)} (path {q("/"+ROOT_ID)} (reference {q(ref)}) (unit 1)))))')
    for n,lab,typ,px,py,ang,length,side in pp:
        # Symbol-local y is up; schematic y is down.
        ca,sa=round(math.cos(math.radians(angle))),round(math.sin(math.radians(angle)))
        dx,dy=ca*px-sa*py,sa*px+ca*py;pt=(x+dx,y-dy)
        pinmap[(ref,n)]=(pins[n],pt)
        if pins[n] is None:statements.append(f'(no_connect (at {xy(*pt)}) (uuid {q(uid(ref+n+"nc"))}))')
    placed[ref]=(x,y,sym,angle)
def W(n,*pts):
    for a,b in zip(pts,pts[1:]):
        assert a!=b and (a[0]==b[0] or a[1]==b[1]),(n,a,b)
        segs[n].append((a,b))
def L(n,p,side="R"):labs[n].append((p,side))
def stub(ref,n,p,side="R"):
    net,a=pinmap[(ref,str(n))];W(net,a,p);L(net,p,side)
def vert(ref,x,y):place(ref,x,y,270)
def flag(ref,net,x,y,rail_y):
    place(ref,x,y,flagnet=net);W(net,pin(ref,1),(x,rail_y))
# 01. Main power path and protective shunt, visibly wired.
statements.append(header("01   PROTECTED 12 V INPUT / SUPPLY-CURRENT SHUNT",12,13))
place("J1",17,26);place("F1",39,25);place("D1",58,25);vert("D2",75,38);vert("C1",96,38);place("R1",119,25)
W("VIN_RAW",pin("J1",1),pin("F1",1));L("VIN_RAW",(28,25))
W("VIN_FUSED",pin("F1",2),pin("D1",2));L("VIN_FUSED",(45,25))
W("VPROT",pin("D1",1),pin("R1",1));W("VPROT",(75,25),pin("D2",1));W("VPROT",(96,25),pin("C1",1));L("VPROT",(82,25))
W("VM",pin("R1",2),(143,25));L("VM",(143,25))
W("GND",pin("J1",2),(28,27),(28,51),(96,51));W("GND",pin("D2",2),(75,51));W("GND",pin("C1",2),(96,51));L("GND",(96,51))
flag("#FLG01","VIN_RAW",30,20,25);flag("#FLG02","VPROT",82,20,25);flag("#FLG03","VM",135,20,25)
# GND flag on rail at a clear branch.
place("#FLG04",49,42,flagnet="GND");W("GND",pin("#FLG04",1),(49,51))
statements.append(text("R1 senses supply current; the winding-current limit is inside U2.",12,57,1.4))
# 02. 3.3 V regulation
statements.append(header("02   3.3 V REGULATION",12,68))
place("U1",57,83);vert("C3",83,94);vert("C7",108,94)
stub("U1",1,(33,83),"L")
W("+3V3",pin("U1",3),(132,83));W("+3V3",(83,83),pin("C3",1));W("+3V3",(108,83),pin("C7",1));L("+3V3",(132,83))
W("GND",pin("U1",2),(57,106),(108,106));W("GND",pin("C3",2),(83,106));W("GND",pin("C7",2),(108,106));L("GND",(108,106))
# 03. Motor driver and bypass. PWM pull-downs wired to each input.
statements.append(header("03   BRUSHED DC MOTOR DRIVER",157,13))
place("U2",242,43);place("J2",295,43,sym="Conn2L")
vert("R6",179,57);vert("R5",198,57);vert("R2",217,57)
vert("C2",274,23);vert("C4",292,23)
# Power rail and local bypass ground
W("VM",(228,17),(292,17));L("VM",(228,17),"L");W("VM",(242,17),pin("U2",5));W("VM",(274,17),pin("C2",1));W("VM",(292,17),pin("C4",1))
W("GND",pin("C2",2),(274,33),(305,33));W("GND",pin("C4",2),(292,33));L("GND",(305,33))
# Drivers PWM left and ILIM pull-to-ground.
W("PWM_B",(161,37),pin("U2",2));L("PWM_B",(161,37),"L");W("PWM_B",(179,37),pin("R6",1))
W("PWM_A",(161,43),pin("U2",3));L("PWM_A",(161,43),"L");W("PWM_A",(198,43),pin("R5",1))
W("ILIM",pin("U2",4),(217,49),pin("R2",1));L("ILIM",(223,49),"L")
W("GND",pin("R6",2),(179,70),(248,70));W("GND",pin("R5",2),(198,70));W("GND",pin("R2",2),(217,70))
for n in [1,7,9]:W("GND",pin("U2",n),(pin("U2",n)[0],70))
L("GND",(248,70))
W("MOTOR_A",pin("U2",6),pin("J2",1));L("MOTOR_A",(265,40))
W("MOTOR_B",pin("U2",8),pin("J2",2));L("MOTOR_B",(265,46))
statements.append(text("Nominal ILIM setting: 1.14 A winding-current trip.  External motor only.",157,78,1.4))
# 04. Current amplifier and RC low-pass.
statements.append(header("04   SUPPLY-CURRENT SENSE + ADC FILTER",320,13))
place("U3",370,40);vert("C6",403,24);place("R3",409,40);vert("C5",435,53)
stub("U3",3,(333,37),"L");stub("U3",4,(333,43),"L")
W("+3V3",(370,17),(403,17));W("+3V3",(370,17),pin("U3",5));W("+3V3",(403,17),pin("C6",1));L("+3V3",(370,17))
W("GND",pin("C6",2),(403,32),(421,32));L("GND",(421,32))
W("I_RAW",pin("U3",1),pin("R3",1));L("I_RAW",(391,40))
W("I_ADC",pin("R3",2),(444,40));W("I_ADC",(435,40),pin("C5",1));L("I_ADC",(444,40))
W("GND",pin("U3",2),(370,64),(435,64));W("GND",pin("C5",2),(435,64));L("GND",(435,64))
statements.append(text("20 V/V x 50 mOhm = 1 V/A ideal.  RC cutoff = 1.592 kHz.",320,72,1.4))
# 05. Controller and local supply bypass. Inter-sheet labels preserve readability.
statements.append(header("05   ESP32-C3 CONTROLLER AND LOCAL BYPASS",157,95))
place("U4",238,150);vert("C8",270,121);vert("C9",293,121)
W("+3V3",(238,111),(293,111));W("+3V3",(238,111),pin("U4",1));W("+3V3",(270,111),pin("C8",1));W("+3V3",(293,111),pin("C9",1));L("+3V3",(238,111))
W("GND",pin("C8",2),(270,130),(293,130));W("GND",pin("C9",2),(293,130));L("GND",(293,130))
for n in [2,7,8,16,17,18]:
    _,a=pinmap[("U4",str(n))];stub("U4",n,(a[0]-18,a[1]),"L")
for n in [3,4,5,6,10,11,12]:
    _,a=pinmap[("U4",str(n))];stub("U4",n,(a[0]+18,a[1]))
W("GND",pin("U4",9),(232,178),(244,178),pin("U4",19));L("GND",(244,178))
statements.append(text("Radio module uses a certified external antenna if RF is enabled.",157,188,1.4))
# 06. Reset, boot and strapping: common 3V3/GND each subcircuit.
statements.append(header("06   RESET / BOOT / STRAPPING",12,122))
# Reset/enable node
vert("R7",27,144);vert("C10",53,160);vert("SW1",78,160)
W("+3V3",(27,134),pin("R7",1));L("+3V3",(27,134))
W("EN",pin("R7",2),(27,152),(95,152));W("EN",(53,152),pin("C10",1));W("EN",(78,152),pin("SW1",1));L("EN",(95,152))
W("GND",pin("C10",2),(53,172),(78,172),pin("SW1",2));L("GND",(78,172))
# Boot and strap shared logic rail
vert("R8",27,193);vert("R9",70,193);vert("R10",111,193);vert("SW2",44,211)
W("+3V3",(27,183),(111,183));W("+3V3",(27,183),pin("R8",1));W("+3V3",(70,183),pin("R9",1));W("+3V3",(111,183),pin("R10",1));L("+3V3",(27,183))
W("BOOT",pin("R8",2),(27,203),(44,203),pin("SW2",1));L("BOOT",(27,203))
W("GND",pin("SW2",2),(44,222));L("GND",(44,222))
stub("R9",2,(70,210));stub("R10",2,(111,210))
# 07. External analog temperature and tach.
statements.append(header("07   EXTERNAL SENSORS / SIGNAL CONDITIONING",320,95))
place("J4",334,115);place("R11",386,118);vert("C11",424,130)
stub("J4",1,(354,112));stub("J4",2,(354,115))
W("TEMP_RAW",pin("J4",3),pin("R11",1));L("TEMP_RAW",(362,118))
W("TEMP_ADC",pin("R11",2),(438,118));W("TEMP_ADC",(424,118),pin("C11",1));L("TEMP_ADC",(438,118))
W("GND",pin("C11",2),(424,140));L("GND",(424,140))
# Tach rail and pull-up
place("J5",334,166);vert("R12",366,151);place("R13",391,169);vert("C12",429,181)
stub("J5",1,(354,163));stub("J5",2,(354,166))
W("+3V3",(366,141),pin("R12",1));L("+3V3",(366,141))
W("TACH_RAW",pin("J5",3),pin("R13",1));W("TACH_RAW",pin("R12",2),(366,169));L("TACH_RAW",(371,169))
W("TACH",pin("R13",2),(444,169));W("TACH",(429,169),pin("C12",1));L("TACH",(444,169))
W("GND",pin("C12",2),(429,191));L("GND",(429,191))
statements.append(text("External TMP36 and 3.3 V open-drain tach only.",320,200,1.4))
# 08. UART/I2C: pullups wired to bus lines and header.
statements.append(header("08   UART AND I2C EXPANSION",157,215))
place("J3",173,235);stub("J3",1,(203,232));stub("J3",2,(203,235));stub("J3",3,(203,238))
place("J6",250,248);vert("R14",284,231);vert("R15",312,231)
W("+3V3",pin("J6",1),(268,244),(268,222),(312,222));W("+3V3",(284,222),pin("R14",1));W("+3V3",(312,222),pin("R15",1));L("+3V3",(295,222))
stub("J6",2,(272,247))
W("SDA",pin("J6",3),(290,250));W("SDA",pin("R14",2),(284,250));L("SDA",(290,250))
W("SCL",pin("J6",4),(322,253));W("SCL",pin("R15",2),(312,253));L("SCL",(322,253))
statements.append(text("3.3 V logic only; UART header does not provide power.",157,264,1.4))
# Notes in otherwise unused bottom-left space.
statements.append(header("DESIGN REVIEW NOTES",12,241))
statements.append(text("1. Labelled nets interconnect the explicitly wired functional blocks.",12,252,1.4))
statements.append(text("2. VM bypass capacitors located adjacent to motor-driver supply path.",12,258,1.4))
statements.append(text("3. CAD verification only; check transient energy, thermal rise and ADC calibration before fabrication.",12,264,1.4))
# Verify segment geometry and generate proper junctions.
def on(p,a,b):
    return min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]) and ((a[0]==b[0]==p[0]) or (a[1]==b[1]==p[1]))
def cross(a,b,c,d):
    if a[0]==b[0] and c[1]==d[1]:
        p=(a[0],c[1]);return p if on(p,a,b) and on(p,c,d) else None
    if a[1]==b[1] and c[0]==d[0]:return cross(c,d,a,b)
    return None
for ref,p in specs.items():assert ref in placed,ref
assert set(segs)==set(NETS),(set(NETS)-set(segs),set(segs)-set(NETS))
for (ref,n),(net,p) in pinmap.items():
    matches={s for s,ss in segs.items() if any(on(p,*z) for z in ss)}
    assert matches==({net} if net else set()),("pin wire",ref,n,p,net,matches)
# Distinct networks may cross only in the interior of both orthogonal wire segments.
entries=[(n,a,b) for n,ss in segs.items() for a,b in ss]
for i,(n,a,b) in enumerate(entries):
    for m,c,d in entries[i+1:]:
        if n==m:continue
        if any(on(p,c,d) for p in (a,b)) or any(on(p,a,b) for p in (c,d)):
            raise ValueError(("nets touch",n,a,b,m,c,d))
for n,ss in segs.items():
    points={p for a,b in ss for p in (a,b)}
    points.update(p for p,_ in labs[n])
    points.update(p for (net,p) in pinmap.values() if net==n)
    for i,(a,b) in enumerate(ss):
        for c,d in ss[i+1:]:
            p=cross(a,b,c,d)
            if p:points.add(p)
    edges=set()
    for a,b in ss:
        pp=sorted((p for p in points if on(p,a,b)),key=lambda p:(p[0],p[1]))
        for c,d in zip(pp,pp[1:]):
            if c!=d:edges.add((c,d))
    degree=defaultdict(int); adj=defaultdict(set)
    for a,b in sorted(edges):
        statements.append(wire(a,b,f"wire-{n}-{a}-{b}"));degree[a]+=1;degree[b]+=1;adj[a].add(b);adj[b].add(a)
    for p,deg in degree.items():
        if deg>=3:statements.append(f'(junction (at {xy(*p)}) (diameter 0) (color 0 0 0 0) (uuid {q(uid(n+"junction"+str(p)))}))')
    for p,side in labs[n]:
        assert p in degree,("label not wired",n,p)
        statements.append(label(n,p,side))
    # Each local disconnected wire island must have the common named label.
    seen=set()
    for p in degree:
        if p in seen:continue
        group=set();todo=[p]
        while todo:
            x=todo.pop()
            if x in group:continue
            group.add(x);todo.extend(adj[x]-group)
        seen|=group
        assert any(l in group for l,_ in labs[n]),("unlabelled island",n,sorted(group))
def main():
    HW.mkdir(exist_ok=True)
    libs="\n".join(library_symbol(sym) for sym in SYMS)
    (HW/"MotorTelemetry.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+"\n".join(library_symbol(sym,False) for sym in SYMS)+')\n',encoding="utf-8")
    (HW/"sym-lib-table").write_text('(sym_lib_table (version 7) (lib (name "MotorTelemetry")(type "KiCad")(uri "${KIPRJMOD}/MotorTelemetry.kicad_sym")(options "")(descr "Local circuit symbols")))\n',encoding="utf-8")
    s=f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid {q(ROOT_ID)}) (paper "A2") (title_block (title "Motor telemetry controller - wired electrical schematic") (date "2026-12-31") (rev "B") (comment 1 "CAD-verified prototype; not fabricated or bench tested")) (lib_symbols {libs})\n'+"\n".join(statements)+'\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n'
    (HW/f"{PROJECT}.kicad_sch").write_text(s,encoding="utf-8")
    with (ROOT/"results"/"bom.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(["Reference","Value","Footprint","Manufacturer","Suggested MPN","Datasheet","Notes"])
        for p in PARTS:w.writerow([p.ref,p.value,p.footprint,p.manufacturer,p.mpn,p.url,p.note])
    (ROOT/"results"/"design_netlist.json").write_text(json.dumps({p.ref:{"value":p.value,"footprint":p.footprint,"pins":p.pins} for p in PARTS},indent=2),encoding="utf-8")
    print(f"Generated {len(PARTS)} wired schematic components and {len(NETS)} named nets; all geometry checks passed.")
if __name__=="__main__":main()



"""Generate and route the editable four-layer KiCad PCB.
Run with KiCad 9's bundled Python (pcbnew + numpy). The grid router is deterministic.
The generated board must still pass KiCad DRC and independent engineering review.
"""
from pathlib import Path
import os, math, heapq, json, csv, sys
import numpy as np
import pcbnew as k
from design import PARTS, NETS, BOARD

from generate_schematic import ROOT_ID, uid
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/"hardware"; OUT=ROOT/"results"
LIB=Path(os.environ.get("KICAD9_FOOTPRINT_DIR",r"C:\Program Files\KiCad\9.0\share\kicad\footprints" if os.name=="nt" else "/usr/share/kicad/footprints"))
ORIGIN=(100,60); W,H=BOARD; STEP=.25
NX,NY=int(W/STEP)+1,int(H/STEP)+1
F,B=k.F_Cu,k.B_Cu
LC=[F,B]; CLR=.20; VIA_D=.65; VIA_DRILL=.30; SIGNAL=.25; POWER=.75
def iu(x):return k.FromMM(float(x))
def vec(xy):return k.VECTOR2I(iu(xy[0]+ORIGIN[0]),iu(xy[1]+ORIGIN[1]))
def pos(v):return (k.ToMM(v.x)-ORIGIN[0],k.ToMM(v.y)-ORIGIN[1])
def grid(p):return (round(p[0]/STEP),round(p[1]/STEP))
def mm(x,y):return (x*STEP,y*STEP)
b=k.BOARD(); b.SetCopperLayerCount(4)
settings=b.GetDesignSettings();settings.m_MinClearance=iu(.20);settings.m_TrackMinWidth=iu(.20);settings.m_ViasMinSize=iu(.60);settings.m_CopperEdgeClearance=iu(.35);settings.m_HoleClearance=iu(.25);settings.m_MinThroughDrill=iu(.20)
nets={}
for n in NETS:
    item=k.NETINFO_ITEM(b,"/"+n)
    b.Add(item);nets[n]=item
# Map both symbol and physical pad identities. Footprint-local KiCad net ties are absent.
pads=[]; by={}; fplist={}
for spec in PARTS:
    lib,name=spec.footprint.split(":",1)
    fp=k.FootprintLoad(str(LIB/(lib+".pretty")),name)
    if fp is None: raise RuntimeError(spec.footprint)
    fp.SetFPIDAsString(spec.footprint)
    fp.SetReference(spec.ref);fp.SetValue(spec.value);fp.SetPosition(vec(spec.xy));fp.SetOrientationDegrees(spec.rotation)
    path=k.KIID_PATH();path.push_back(k.KIID(ROOT_ID));path.push_back(k.KIID(uid(spec.ref)));fp.SetPath(path)
    b.Add(fp);fplist[spec.ref]=fp
    seen=set()
    for p in fp.Pads():
        num=p.GetNumber()
        if not num: continue
        if num not in spec.pins: raise RuntimeError(f"{spec.ref} unexpected pad {num}")
        seen.add(num);net=spec.pins[num]
        if net: p.SetNet(nets[net])
        else:
            name="unconnected-(U4-"+{"13":"IO18","14":"IO19","15":"IO3"}[num]+"-Pad"+num+")"; item=k.NETINFO_ITEM(b,name);b.Add(item);p.SetNet(item)
        cp=pos(p.GetPosition()); bb=p.GetBoundingBox(); x0,y0=pos(bb.GetOrigin()); x1,y1=pos(bb.GetEnd())
        ls=[i for i,l in enumerate(LC) if p.IsOnLayer(l)]
        d={"ref":spec.ref,"pin":num,"net":net or f"NC_{spec.ref}_{num}","p":cp,"bbox":(x0,y0,x1,y1),"layers":ls,"pth":p.GetAttribute()==k.PAD_ATTRIB_PTH}
        if ls:
            pads.append(d);by.setdefault((spec.ref,num),[]).append(d)
    if seen!=set(spec.pins):raise RuntimeError(f"{spec.ref} missing schematic pins {set(spec.pins)-seen}")
# Outline, four M3 mounting holes (board-only mechanical elements).
for p,q in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
    line=k.PCB_SHAPE();line.SetShape(k.SHAPE_T_SEGMENT);line.SetStart(vec(p));line.SetEnd(vec(q));line.SetLayer(k.Edge_Cuts);line.SetWidth(iu(.05));b.Add(line)
for i,xy in enumerate([(4,4),(W-4,4),(4,H-4),(W-4,H-4)],1):
    fp=k.FootprintLoad(str(LIB/"MountingHole.pretty"),"MountingHole_3.2mm_M3")
    fp.SetFPIDAsString("MountingHole:MountingHole_3.2mm_M3");fp.SetReference(f"H{i}");fp.SetValue("M3 NPTH")
    fp.SetPosition(vec(xy));fp.SetAttributes(fp.GetAttributes() | k.FP_BOARD_ONLY);fp.Reference().SetVisible(False);b.Add(fp)
    pads.append({"ref":f"H{i}","pin":"1","net":"MECH"+str(i),"p":xy,"bbox":(xy[0]-3.2,xy[1]-3.2,xy[0]+3.2,xy[1]+3.2),"layers":[0,1],"pth":True})
# Keep the signal return plane continuous. In2.Cu is the 3.3-V distribution plane.
def zone(layer,net,points,prio=0):
    z=k.ZONE(b);z.SetLayer(layer);z.SetNet(nets[net]);z.SetAssignedPriority(prio);z.SetLocalClearance(iu(.22));z.SetThermalReliefGap(iu(.25));z.SetThermalReliefSpokeWidth(iu(.35));z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
    outline=z.Outline();outline.NewOutline()
    for xy in points:
        p=vec(xy);outline.Append(p.x,p.y)
    b.Add(z);return z
contour=[(.5,.5),(W-.5,.5),(W-.5,H-.5),(.5,H-.5)]
zone(k.In1_Cu,"GND",contour)
zone(k.In2_Cu,"+3V3",contour)
zone(k.B_Cu,"GND",contour)
# Routing geometry. Bounding-box inflation is conservative for rounded pads.
segments=[]; vias=[]; fail=[]
def markbox(a,bbox,margin):
    x0,y0,x1,y1=bbox
    xa=max(0,math.ceil((x0-margin)/STEP)); xb=min(NX-1,math.floor((x1+margin)/STEP))
    ya=max(0,math.ceil((y0-margin)/STEP)); yb=min(NY-1,math.floor((y1+margin)/STEP))
    if xa<=xb and ya<=yb:a[ya:yb+1,xa:xb+1]=True
def markseg(a,p,q,rad):
    x0,y0=p;x1,y1=q
    xa=max(0,math.floor((min(x0,x1)-rad)/STEP));xb=min(NX-1,math.ceil((max(x0,x1)+rad)/STEP))
    ya=max(0,math.floor((min(y0,y1)-rad)/STEP));yb=min(NY-1,math.ceil((max(y0,y1)+rad)/STEP))
    if xa>xb or ya>yb:return
    xx=np.arange(xa,xb+1)[None,:]*STEP; yy=np.arange(ya,yb+1)[:,None]*STEP
    d=(x1-x0)**2+(y1-y0)**2
    t=np.clip(((xx-x0)*(x1-x0)+(yy-y0)*(y1-y0))/d,0,1) if d>0 else 0
    mask=(xx-(x0+(x1-x0)*t))**2+(yy-(y0+(y1-y0)*t))**2 <= rad**2
    a[ya:yb+1,xa:xb+1]|=mask
def make_masks(net,width):
    mask=np.zeros((2,NY,NX),bool); vm=np.zeros((NY,NX),bool)
    edge=math.ceil((.40+width/2)/STEP)
    mask[:,:,:edge]=True;mask[:,:,-edge:]=True;mask[:,:edge,:]=True;mask[:,-edge:,:]=True
    ve=math.ceil((.40+VIA_D/2)/STEP)
    vm[:,:ve]=True;vm[:,-ve:]=True;vm[:ve,:]=True;vm[-ve:,:]=True
    for d in pads:
        # For vias, avoid all pad copper and drills including same-net pads.
        markbox(vm,d["bbox"],CLR+VIA_D/2+.07)
        if d["net"]==net:continue
        for l in d["layers"]:markbox(mask[l],d["bbox"],CLR+width/2+.03)
    for d in segments:
        if d["net"]==net:continue
        markseg(mask[d["l"]],d["p"],d["q"],d["w"]/2+width/2+CLR+.04)
        markseg(vm,d["p"],d["q"],d["w"]/2+VIA_D/2+CLR+.04)
    for d in vias:
        markseg(vm,d["p"],d["p"],VIA_D+CLR+.05)
        if d["net"]!=net:
            for l in range(2):markseg(mask[l],d["p"],d["p"],VIA_D/2+width/2+CLR+.04)
    return mask,vm
def add_track(net,l,p,q,w):
    if math.dist(p,q)<.002:return
    t=k.PCB_TRACK(b);t.SetStart(vec(p));t.SetEnd(vec(q));t.SetWidth(iu(w));t.SetLayer(LC[l]);t.SetNet(nets[net]);b.Add(t)
    segments.append(dict(net=net,l=l,p=p,q=q,w=w))
def add_via(net,xy):
    if any(v["net"]==net and math.dist(v["p"],xy)<.002 for v in vias):return
    v=k.PCB_VIA(b);v.SetPosition(vec(xy));v.SetViaType(k.VIATYPE_THROUGH);v.SetLayerPair(F,B);v.SetWidth(iu(VIA_D));v.SetDrill(iu(VIA_DRILL));v.SetNet(nets[net]);b.Add(v);vias.append(dict(net=net,p=xy))
# 8-direction A* search. Every corner transition checks the orthogonal edges.
NEIGH=[(1,0,1.),(-1,0,1.),(0,1,1.),(0,-1,1.),(1,1,1.414),(-1,1,1.414),(1,-1,1.414),(-1,-1,1.414)]
def astar(mask,vm,start,end,allow_via=True):
    goals=set(end); gx,gy,gl=next(iter(goals))
    def h(s):
        x,y,l=s; dx,dy=abs(x-gx),abs(y-gy)
        return max(dx,dy)+.414*min(dx,dy)+(0 if l in {g[2] for g in goals} else 15)
    dist={s:0 for s in start}; par={}; heap=[(h(s),0,s) for s in start]
    heapq.heapify(heap);g=None
    while heap:
        _,cost,s=heapq.heappop(heap)
        if cost!=dist.get(s):continue
        if s in goals:g=s;break
        x,y,l=s
        for dx,dy,dc in NEIGH:
            xx,yy=x+dx,y+dy
            if not(0<=xx<NX and 0<=yy<NY) or mask[l,yy,xx]:continue
            if dx and dy and (mask[l,y,xx] or mask[l,yy,x]):continue
            ns=(xx,yy,l); nc=cost+dc
            if nc<dist.get(ns,1e9):dist[ns]=nc;par[ns]=s;heapq.heappush(heap,(nc+h(ns),nc,ns))
        if allow_via and not vm[y,x] and not mask[1-l,y,x]:
            ns=(x,y,1-l);nc=cost+17
            if nc<dist.get(ns,1e9):dist[ns]=nc;par[ns]=s;heapq.heappush(heap,(nc+h(ns),nc,ns))
    if g is None:return None
    arr=[g]
    while arr[-1] in par:arr.append(par[arr[-1]])
    return list(reversed(arr))
def emit_path(net,nodes,w,startp,endp):
    first,last=nodes[0],nodes[-1]
    add_track(net,first[2],startp,mm(*first[:2]),w)
    # Compress collinear steps.
    a=nodes[0]; prev=a; direction=None
    for cur in nodes[1:]:
        if cur[2]!=prev[2]:
            add_track(net,a[2],mm(*a[:2]),mm(*prev[:2]),w)
            add_via(net,mm(*cur[:2]));a=cur;direction=None
        else:
            d=(cur[0]-prev[0],cur[1]-prev[1])
            if direction is not None and d!=direction:
                add_track(net,a[2],mm(*a[:2]),mm(*prev[:2]),w);a=prev
            direction=d
        prev=cur
    add_track(net,a[2],mm(*a[:2]),mm(*prev[:2]),w)
    add_track(net,last[2],mm(*last[:2]),endp,w)
def route(net,p,q,w=SIGNAL,allow_via=True):
    mask,vm=make_masks(net,w)
    a=grid(p["p"]);c=grid(q["p"])
    starts=[(*a,l) for l in p["layers"] if not mask[l,a[1],a[0]]]
    ends=[(*c,l) for l in q["layers"] if not mask[l,c[1],c[0]]]
    if not starts or not ends:
        print("BLOCKED",net,p["ref"],p["pin"],p["p"],q["ref"],q["pin"],q["p"],"STARTS",starts,"ENDS",ends,flush=True);return False
    arr=astar(mask,vm,starts,ends,allow_via)
    if arr is None:return False
    emit_path(net,arr,w,p["p"],q["p"])
    return True
def group_pad(ref,pin):
    candidates=by[(ref,str(pin))]
    return next((x for x in candidates if x["pth"]),candidates[0])
def connect(net,ref1,p1,ref2,p2,w=SIGNAL):
    a,c=group_pad(ref1,p1),group_pad(ref2,p2)
    # Power paths prefer top-only; fall back to two copper layers if necessary.
    ok=route(net,a,c,w,allow_via=False) or route(net,a,c,w,allow_via=True)
    if not ok:fail.append([net,ref1,p1,ref2,p2,w]);print("UNROUTED",fail[-1],flush=True)
    return ok
# Primary current path, and independent skinny sense traces directly from R1 pads.
jobs=[
("VIN_RAW","J1",1,"F1",1,POWER),("VIN_FUSED","F1",2,"D1",2,POWER),
("VPROT","D1",1,"D2",1,POWER),("VPROT","D2",1,"C1",1,POWER),
("VPROT","C1",1,"R1",1,POWER),("VPROT","C1",1,"U1",1,.60),
("VM","R1",2,"C2",1,POWER),("VM","C2",1,"C4",1,.50),
("VM","C4",1,"U2",5,.50),("MOTOR_A","U2",6,"J2",1,.50),("MOTOR_B","U2",8,"J2",2,.50),
("VPROT","R1",1,"U3",3,SIGNAL),("VM","R1",2,"U3",4,SIGNAL)]
connected=set();breakout_vias=[]
for pin in [2,3,4,5,6,8]:
    p=group_pad("U2",pin); xy=p["p"]; target=(round((xy[0]+(-1.75 if pin<=4 else 1.75))/STEP)*STEP,round(xy[1]/STEP)*STEP); add_track(p["net"],0,xy,target,.45 if pin in [5,6,8] else .20); p["p"]=target
    if pin in [2,3,4,6,8]:
        add_via(p["net"],target);p["layers"]=[0,1];breakout_vias.append((p["net"],target))
connect("GND","U2",1,"U2",9,.20);connect("GND","U2",7,"U2",9,.35)
p=group_pad("U2",7);xy=p["p"];target=(round((xy[0]+1.75)/STEP)*STEP,round(xy[1]/STEP)*STEP);add_track("GND",0,xy,target,.45);add_via("GND",target)
for job in jobs:
    print("Routing",job[:5],flush=True);connect(*job); connected.add(job[0])
# Plane fanout for SMT pads. All PTH pads inherently reach both inner planes.
for net in ["GND","+3V3"]:
    for key,group in by.items():
        if group[0]["net"]!=net:continue
        if any(x["pth"] for x in group):continue
        if key in [("U2","1"),("U2","7")]:continue
        p=group[0]; mask,vm=make_masks(net,SIGNAL);a=grid(p["p"])
        candidates=[]
        for x in range(max(1,a[0]-15),min(NX-1,a[0]+16)):
            for y in range(max(1,a[1]-15),min(NY-1,a[1]+16)):
                if not vm[y,x] and not mask[0,y,x]:
                    candidates.append((math.dist((x,y),a),x,y))
        candidates.sort();ok=False
        for _,x,y in candidates[:32]:
            arr=astar(mask,vm,[(*a,0)],[(x,y,0)],False)
            if arr:
                vxy=mm(x,y);emit_path(net,arr,SIGNAL,p["p"],vxy);add_via(net,vxy);ok=True;break
        if not ok:fail.append([net,key[0],key[1],"plane fanout"]);print("UNROUTED plane",key,net,flush=True)
# Other nets: minimum-spanning tree across pad centers, nearest pairs first.
for net in sorted(NETS,key=lambda n:sum(1 for g in by.values() if g[0]["net"]==n)):
    if net in connected or net in ["GND","+3V3"]:continue
    gg=[g[0] for g in by.values() if g[0]["net"]==net]
    if len(gg)<2:continue
    used=[gg.pop(0)]
    while gg:
        _,i,j=min((math.dist(p["p"],q["p"]),i,j) for i,p in enumerate(used) for j,q in enumerate(gg))
        a,c=used[i],gg.pop(j);print("Routing",net,a["ref"],c["ref"],flush=True)
        if not(route(net,a,c) or route(net,a,c,.20)):fail.append([net,a["ref"],a["pin"],c["ref"],c["pin"]]);print("UNROUTED",fail[-1],flush=True)
        used.append(c)
for key,g in by.items():
    if key[0] in ("SW1","SW2") and key[1]=="1":
        for p in g[1:]:
            if not route(g[0]["net"],g[0],p,.25):fail.append([g[0]["net"],key[0],"duplicate pad"])
# Remove redundant pre-positioned signal vias when the net routed entirely on F.Cu.
for net,xy in breakout_vias:
    used=any(t["net"]==net and t["l"]==1 and (math.dist(t["p"],xy)<.002 or math.dist(t["q"],xy)<.002) for t in segments)
    if not used:
        for t in list(b.GetTracks()):
            if isinstance(t,k.PCB_VIA) and t.GetNetname()=="/"+net and math.dist(pos(t.GetPosition()),xy)<.002:b.Remove(t)
        vias[:]=[d for d in vias if not(d["net"]==net and math.dist(d["p"],xy)<.002)]
# Identifiable silk legend; deliberately omit marketing claims.
def silk(s,x,y,sz=1.2):
    t=k.PCB_TEXT(b);t.SetText(s);t.SetPosition(vec((x,y)));t.SetTextSize(k.VECTOR2I(iu(sz),iu(sz)));t.SetTextThickness(iu(.18));t.SetLayer(k.F_SilkS);b.Add(t)
silk("MOTOR TELEMETRY / REV B",40,62,1.15)
silk("12V DC ONLY",8,31);silk("H-BRIDGE",68,31);silk("UART 3V3",76,40,.95);silk("TMP36",87,39,.95);silk("TACH",87,49,.95);silk("I2C",87,59,.95);silk("NO MAINS",18,64,1.1)
# Position reference text at footprint defaults. Explicitly hide on-board value text.
# Place readable reference designators outside actual front courtyard rectangles.
def bbox_mm(item):
    z=item.GetBoundingBox();a=pos(z.GetOrigin());c=pos(z.GetEnd());return (a[0],a[1],c[0],c[1])
def merge(bb):return (min(z[0] for z in bb),min(z[1] for z in bb),max(z[2] for z in bb),max(z[3] for z in bb))
def collision(a,c,m=.28):return not(a[2]+m<c[0] or c[2]+m<a[0] or a[3]+m<c[1] or c[3]+m<a[1])
courts={}
for fp in b.GetFootprints():
    z=[bbox_mm(d) for d in fp.GraphicalItems() if d.GetLayer()==k.F_CrtYd]
    courts[fp.GetReference()]=merge(z or [bbox_mm(p) for p in fp.Pads()])
reserved=[bbox_mm(item) for item in b.GetDrawings() if isinstance(item,k.PCB_TEXT)]
not_labelled=[]
for fp in sorted(fplist.values(),key=lambda f:f.GetReference()):
    fp.Value().SetVisible(False);ref=fp.Reference();ref.SetVisible(False)
    x0,y0,x1,y1=courts[fp.GetReference()];cx,cy=(x0+x1)/2,(y0+y1)/2
    size=.8;ww=len(fp.GetReference())*.74+.5;hh=1.2
    choices=[]
    for e in [.70,1.3,2.0,3.0,4.0]:
        for shift in [0,-1.5,1.5,-3,3]:
            choices.extend([(cx+shift,y0-e-hh/2),(cx+shift,y1+e+hh/2),(x0-e-ww/2,cy+shift),(x1+e+ww/2,cy+shift)])
    for x,y in choices:
        bb=(x-ww/2,y-hh/2,x+ww/2,y+hh/2)
        if bb[0]<.65 or bb[1]<.65 or bb[2]>W-.65 or bb[3]>H-.65:continue
        if any(collision(bb,c) for c in list(courts.values())+reserved):continue
        ref.SetPosition(vec((x,y)));ref.SetTextSize(k.VECTOR2I(iu(size),iu(size)));ref.SetTextThickness(iu(.13));ref.SetTextAngle(k.EDA_ANGLE(0,k.DEGREES_T));ref.SetLayer(k.F_SilkS);ref.SetVisible(True)
        reserved.append(bb);break
    else:not_labelled.append(fp.GetReference())
print("Reference labels not placed:",not_labelled,flush=True)
print("Saving routed board without fill",flush=True)
filename=HW/"motor_telemetry.kicad_pcb"
k.SaveBoard(str(filename),b)
report={"components":len(PARTS),"mounting_holes":4,"copper_layers":4,"nets":len(NETS),"segments":len(segments),"vias":len(vias),"unrouted_algorithm":fail,
        "track_length_mm":sum(math.dist(d["p"],d["q"]) for d in segments),"widths_mm":sorted({d["w"] for d in segments})}
(OUT/"routing_summary.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report,indent=2),flush=True)
with (OUT/"placement.csv").open("w",newline="",encoding="utf-8") as fh:
    wri=csv.writer(fh);wri.writerow(["reference","x_mm_from_left","y_mm_from_top","rotation_deg","value"])
    for p in PARTS:wri.writerow([p.ref,*p.xy,p.rotation,p.value])
if fail:sys.exit(2)










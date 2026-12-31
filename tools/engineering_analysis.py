"""Generate traceable analytical figures; no experimental data are assumed."""
from pathlib import Path
import csv, json, math
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
from design import PARTS, BOARD

ROOT=Path(__file__).resolve().parents[1]; DOC=ROOT/"docs"; OUT=ROOT/"results"
DOC.mkdir(exist_ok=True)
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,"axes.labelcolor":"#27374b","text.color":"#172b42","axes.titleweight":"bold","figure.facecolor":"white"})
# Signal-flow diagram, distinction between power and sensing.
fig,ax=plt.subplots(figsize=(13,6.5)); ax.set(xlim=(0,13),ylim=(0,7));ax.axis("off")
def box(x,y,w,h,title,body,color):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=0.10,rounding_size=.13",facecolor=color,edgecolor="#c3d1df",linewidth=1.2))
    ax.text(x+.15,y+h-.30,title,fontsize=11,fontweight="bold",va="top")
    ax.text(x+.15,y+h-.77,body,fontsize=9,va="top",linespacing=1.35)
def arrow(a,b,c="#2d526d",label=None):
    ax.annotate("",b,a,arrowprops=dict(arrowstyle="-|>",lw=1.7,color=c,shrinkA=2,shrinkB=2))
    if label: ax.text((a[0]+b[0])/2+.26,(a[1]+b[1])/2,label,ha="left",va="center",fontsize=8,color=c,backgroundcolor="white")
ax.text(.1,6.65,"Motor telemetry board | electrical architecture",fontsize=18,fontweight="bold")
ax.text(.1,6.25,"12 V bench supply  •  protected motor drive  •  separated power and measurement paths",fontsize=10,color="#526b80")
box(.2,4.35,2.35,1.45,"DC input","Fuse + Schottky\nTVS + bulk capacitor","#fff1df")
box(3.1,4.35,2.25,1.45,"50 mΩ shunt","High-side supply\ncurrent measurement","#fff1df")
box(6,4.35,2.5,1.45,"DRV8871 H-bridge","PWM inputs, 56 kΩ ILIM\n100 µF local bulk","#fff1df")
box(9.2,4.35,2.85,1.45,"Brushed DC motor","External motor\nCurrent-limited bench test","#fff1df")
box(.2,2,2.35,1.4,"3.3 V regulator","TSR 1-2433\n1 A module","#e6f3f2")
box(3.1,2,2.25,1.4,"INA180A1","20 V/V + RC filter\n1 V/A nominal","#e4eefb")
box(6,1.75,2.5,1.9,"ESP32-C3","ADC: current, temperature\nGPIO: PWM, tach, I²C\nUART: export telemetry","#e4eefb")
box(9.2,1.65,2.85,1.9,"External interfaces","TMP36 • open-drain tach\nI²C • 3.3 V UART\nNo integrated vibration sensor","#e4eefb")
for a,b in [((2.55,5.1),(3.1,5.1)),((5.35,5.1),(6,5.1)),((8.5,5.1),(9.2,5.1)),((1.4,4.35),(1.4,3.4))]: arrow(a,b,"#bc7124")
arrow((4.2,4.35),(4.2,3.4),"#3467a1")
arrow((5.35,2.7),(6,2.7),"#3467a1")
arrow((7.2,3.65),(7.2,4.35),"#3467a1","PWM")
arrow((9.2,2.7),(8.5,2.7),"#3467a1")
ax.plot([2.55,2.78,2.78,7.2],[2.35,2.35,1.2,1.2],color="#2c8b81",lw=1.7)
arrow((7.2,1.2),(7.2,1.75),"#2c8b81","3.3 V")
ax.text(.2,.35,"Power path",color="#bc7124",fontweight="bold");ax.text(2.0,.35,"Signal path",color="#3467a1",fontweight="bold");ax.text(3.8,.35,"Logic supply",color="#2c8b81",fontweight="bold")
fig.savefig(DOC/"architecture.png",dpi=170,bbox_inches="tight");plt.close(fig)
# Transfer and frequency characteristics.
rs=.05; gain=20; r=1000.; c=100e-9; fc=1/(2*math.pi*r*c); i=np.linspace(0,1.5,301); f=np.logspace(1,5,501); mag=-10*np.log10(1+(f/fc)**2)
fig,axs=plt.subplots(1,2,figsize=(12,4.6),constrained_layout=True)
a=axs[0];a.plot(i,i*rs*gain,color="#2262a1",lw=2.5);a.axvspan(0,.8,color="#9ad2a7",alpha=.24,label="illustrative supply-current range");a.set(title="High-side current transfer",xlabel="Supply current (A)",ylabel="Ideal amplifier output (V)");a.grid(alpha=.15);a.legend(loc="upper left",fontsize=8)
a=axs[1];a.semilogx(f,mag,color="#2262a1",lw=2.5);a.axvline(fc,color="#bc7124",ls="--",label=f"−3 dB: {fc/1000:.2f} kHz");a.scatter([fc],[-3.0103],color="#bc7124");a.set(title="Current / temperature RC response",xlabel="Frequency (Hz)",ylabel="Magnitude (dB)");a.grid(alpha=.18,which="both");a.legend(fontsize=9)
fig.suptitle("Analytical sensor response | ideal components",fontsize=16,fontweight="bold")
fig.text(.025,-.045,"The shunt measures supply current; the driver regulates winding current. No measured sensor performance is claimed.",fontsize=9)
fig.savefig(DOC/"sensor_response.png",dpi=170,bbox_inches="tight");plt.close(fig)
fig,axs=plt.subplots(1,2,figsize=(12,4.6),constrained_layout=True)
a=axs[0];a.plot(i,i*i*.05,label="Shunt (supply current)",lw=2.4);a.plot(i,i*i*.565,label="H-bridge (winding current)",lw=2.4);a.axvline(.8,ls="--",color="#60788d");a.set(title="Nominal conduction-loss estimates",xlabel="Current (A)",ylabel="I²R loss (W)");a.grid(alpha=.18);a.legend(fontsize=9)
a=axs[1];t=np.linspace(-20,80,101);a.plot(t,.5+.01*t,color="#1e8177",lw=2.4);a.scatter([0,25,80],[.5,.75,1.3],color="#1e8177");a.set(title="TMP36 nominal output",xlabel="Sensor temperature (°C)",ylabel="Sensor voltage (V)");a.grid(alpha=.18)
fig.suptitle("Design estimates | not measurement or thermal validation",fontsize=16,fontweight="bold")
fig.savefig(DOC/"loss_and_temperature.png",dpi=170,bbox_inches="tight");plt.close(fig)
# Board placement diagram (position data from the actual source model).
fig,ax=plt.subplots(figsize=(12,8.5));ax.set_xlim(-2,98);ax.set_ylim(70,-2);ax.set_aspect("equal");ax.set_facecolor("#f2f7f8");ax.add_patch(Rectangle((0,0),96,68,facecolor="#e1eeea",edgecolor="#26465a",lw=2))
for x,y in [(4,4),(92,4),(4,64),(92,64)]:ax.add_patch(Circle((x,y),1.6,facecolor="white",edgecolor="#526b80"))
for x,y,w,h,lab,col in [(4,4,47,26,"POWER ENTRY","#eac89f"),(48,4,43,26,"CURRENT + MOTOR DRIVE","#eab7a3"),(20,30,40,28,"MCU + RESET","#a9d4da"),(60,32,34,32,"SENSORS + UART","#bbd6ef")]:
    ax.add_patch(Rectangle((x,y),w,h,facecolor=col,alpha=.35,edgecolor="none"));ax.text(x+1, (y-0.6 if lab in ("POWER ENTRY","CURRENT + MOTOR DRIVE") else y+h-1.2 if lab=="MCU + RESET" else y+2.4),lab,fontsize=9,fontweight="bold",color="#445b68")
for p in PARTS:
    x,y=p.xy; ax.plot(x,y,"o",color="#23596c",ms=4);ax.text(x+.6,y-.5,p.ref,fontsize=7.8,weight="bold")
ax.set(title="Placement map | coordinates from KiCad design source",xlabel="Distance from left edge (mm)",ylabel="Distance from top edge (mm)");ax.grid(alpha=.15)
fig.savefig(DOC/"placement.png",dpi=170,bbox_inches="tight");plt.close(fig)
# Numerical summary and independent basic checks of the design equations.
m={"current_transfer_V_per_A":rs*gain,"current_trip_nominal_A":64/56,"current_filter_fc_Hz":fc,"tach_filter_fc_Hz":1/(2*math.pi*1000*10e-9),"shunt_loss_at_0p8A_W":.8**2*rs,"driver_typical_conduction_loss_at_0p8A_W":.8**2*.565,"TMP36_nominal_output_25C_V":.5+.01*25,"board_width_mm":BOARD[0],"board_height_mm":BOARD[1]}
assert abs(m["current_transfer_V_per_A"]-1)<1e-12
assert 1500<fc<1700 and 1.1<m["current_trip_nominal_A"]<1.2
assert m["shunt_loss_at_0p8A_W"]<.04 and abs(m["TMP36_nominal_output_25C_V"]-.75)<1e-12
(OUT/"analysis.json").write_text(json.dumps(m,indent=2)+"\n")
print(json.dumps(m,indent=2))


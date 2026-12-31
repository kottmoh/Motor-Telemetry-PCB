"""Motor telemetry board: single source of truth for nets, parts, and placement.
Coordinates are in mm relative to the 96 x 68 mm board outline.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Part:
    ref: str
    value: str
    symbol: str
    footprint: str
    pins: dict
    xy: tuple
    sch: tuple
    rotation: int = 0
    manufacturer: str = ""
    mpn: str = ""
    url: str = ""
    note: str = ""

R0805="Resistor_SMD:R_0805_2012Metric"
R2512="Resistor_SMD:R_2512_6332Metric"
C0805="Capacitor_SMD:C_0805_2012Metric"
C1206="Capacitor_SMD:C_1206_3216Metric"
CP="Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
TERM="TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
def hdr(n): return f"Connector_PinHeader_2.54mm:PinHeader_1x{n:02d}_P2.54mm_Vertical"
def P(ref,value,sym,fp,pins,xy,sch,rot=0,mfr="",mpn="",url="",note=""):
    return Part(ref,value,sym,fp,{str(i+1):n for i,n in enumerate(pins)} if isinstance(pins,list) else pins,xy,sch,rot,mfr,mpn,url,note)
TI_DRV="https://www.ti.com/lit/ds/symlink/drv8871.pdf"
TI_INA="https://www.ti.com/lit/ds/symlink/ina180.pdf"
ESP="https://documentation.espressif.com/esp32-c3-wroom-02_datasheet_en.pdf"
TRACO="https://www.tracopower.com/sites/default/files/products/datasheets/tsr1_datasheet.pdf"
PARTS=[
 P("J1","12V INPUT","Conn2",TERM,["VIN_RAW","GND"],(11,11),(24.13,29.21),0,note="Current-limited isolated 12 V DC supply only"),
 P("F1","2A 75V fuse","Fuse","Fuse:Fuse_1206_3216Metric",["VIN_RAW","VIN_FUSED"],(22,7),(73.66,29.21),0,"Littelfuse","0458002","https://www.littelfuse.com/products/fuses-overcurrent-protection/fuses/surface-mount-fuses/nano-2-fuses/458/0458002",note="Verify time-current curve and inrush before fabrication"),
 P("D1","SS34","Diode","Diode_SMD:D_SMB",["VPROT","VIN_FUSED"],(30,7),(123.19,29.21),180,"Vishay","SS34-E3/57T",note="Series reverse-polarity protection; cathode toward load"),
 P("D2","SMAJ15A","TVS","Diode_SMD:D_SMA",["VPROT","GND"],(37,13),(173.99,29.21),0,"Littelfuse","SMAJ15A",note="Transient clamp; not continuous regenerative-energy sink"),
 P("C1","47uF 35V","CapPol",CP,["VPROT","GND"],(44,7),(224.79,29.21),0,note="Input bulk capacitor"),
 P("U1","TSR 1-2433","Buck","Converter_DCDC:Converter_DCDC_TRACO_TSR-1_THT",["VPROT","GND","+3V3"],(16,24),(285.75,29.21),0,"TRACO Power","TSR 1-2433",TRACO,"1A 3.3V buck module; no custom inductor layout"),
 P("C3","22uF 10V","Cap",C1206,["+3V3","GND"],(27,24),(342.9,29.21)),
 P("C7","100nF 16V","Cap",C0805,["+3V3","GND"],(29,27),(389.89,29.21)),
 P("R1","50mR 1% 1W","Res",R2512,["VPROT","VM"],(55,8),(24.13,78.74),0,"Vishay","WSL2512R0500FEA",note="2-terminal Kelvin pickup at pad edges; supply current, not winding current"),
 P("C2","100uF 35V","CapPol",CP,["VM","GND"],(78,30.5),(73.66,78.74),0,note="Motor-stage bulk; regenerative energy must be managed"),
 P("C4","100nF 50V","Cap",C0805,["VM","GND"],(76,25.5),(123.19,78.74)),
 P("U2","DRV8871DDA","Driver","Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias",["GND","PWM_B","PWM_A","ILIM","VM","MOTOR_A","GND","MOTOR_B","GND"],(69,22),(191.77,91.44),0,"Texas Instruments","DRV8871DDAR",TI_DRV,"Integrated H-bridge and current chopping"),
 P("J2","MOTOR OUT","Conn2",TERM,["MOTOR_A","MOTOR_B"],(86,16),(266.7,78.74)),
 P("R2","56k 1%","Res",R0805,["ILIM","GND"],(60,28),(315.0,78.74)),
 P("R5","47k","Res",R0805,["PWM_A","GND"],(59,23),(364.49,78.74)),
 P("R6","47k","Res",R0805,["PWM_B","GND"],(59,19),(364.49,100.33)),
 P("U3","INA180A1","Sense","Package_TO_SOT_SMD:SOT-23-5",["I_RAW","GND","VPROT","VM","+3V3"],(53,18),(27.94,132.08),0,"Texas Instruments","INA180A1IDBVR",TI_INA,"Gain 20 V/V, high-side input on protected bus"),
 P("C6","100nF 16V","Cap",C0805,["+3V3","GND"],(48,19),(82.55,127.00)),
 P("R3","1k","Res",R0805,["I_RAW","I_ADC"],(54,23),(132.08,127.00)),
 P("C5","100nF 16V","Cap",C0805,["I_ADC","GND"],(55,27),(182.88,127.00)),
 P("U4","ESP32-C3-WROOM-02U","MCU","RF_Module:ESP32-C3-WROOM-02U",["+3V3","EN","SCL","SDA","PWM_A","PWM_B","STRAP8","BOOT","GND","TACH","UART_RX","UART_TX",None,None,None,"STRAP2","TEMP_ADC","I_ADC","GND"],(43,43),(64.77,207.01),0,"Espressif","ESP32-C3-WROOM-02U-N4",ESP,"External-antenna module; UART only by default, attach approved antenna before RF"),
 P("C8","10uF 10V","Cap",C1206,["+3V3","GND"],(29,32),(132.08,170.18)),
 P("C9","100nF 16V","Cap",C0805,["+3V3","GND"],(35,33),(184.15,170.18)),
 P("R7","10k","Res",R0805,["+3V3","EN"],(28,37),(132.08,191.77)),
 P("C10","1uF 10V","Cap",C0805,["EN","GND"],(27,41),(184.15,191.77)),
 P("R8","10k","Res",R0805,["+3V3","BOOT"],(28,51),(132.08,213.36)),
 P("R9","10k","Res",R0805,["+3V3","STRAP8"],(28,47),(184.15,213.36)),
 P("R10","10k","Res",R0805,["+3V3","STRAP2"],(57,39),(132.08,234.95)),
 P("SW1","RESET","Switch","Button_Switch_THT:SW_PUSH_6mm",["EN","GND"],(12,40),(184.15,234.95)),
 P("SW2","BOOT","Switch","Button_Switch_THT:SW_PUSH_6mm",["BOOT","GND"],(12,54),(184.15,256.54)),
 P("J3","3.3V UART","Conn3",hdr(3),["GND","UART_TX","UART_RX"],(73,37),(132.08,256.54),90,note="3.3 V logic; external USB-TTL adapter, no VCC pin"),
 P("J4","TMP36 EXT","Conn3",hdr(3),["+3V3","GND","TEMP_RAW"],(86,43),(241.3,132.08),90,note="External TMP36 3-pin sensor; cable pin order as labeled"),
 P("R11","1k","Res",R0805,["TEMP_RAW","TEMP_ADC"],(76,44),(293.37,132.08)),
 P("C11","100nF 16V","Cap",C0805,["TEMP_ADC","GND"],(71,46),(344.17,132.08)),
 P("J5","TACH EXT","Conn3",hdr(3),["+3V3","GND","TACH_RAW"],(86,54),(241.3,175.26),90,note="3.3 V open-drain tach input ONLY"),
 P("R12","10k","Res",R0805,["+3V3","TACH_RAW"],(79,53),(293.37,175.26)),
 P("R13","1k","Res",R0805,["TACH_RAW","TACH"],(73,54),(344.17,175.26)),
 P("C12","10nF 16V","Cap",C0805,["TACH","GND"],(68,56),(390,175.26)),
 P("J6","I2C EXT","Conn4",hdr(4),["+3V3","GND","SDA","SCL"],(78,62),(241.3,215.9),90,note="3.3 V I2C expansion, optional external sensor"),
 P("R14","4.7k","Res",R0805,["+3V3","SDA"],(62,60),(293.37,215.9)),
 P("R15","4.7k","Res",R0805,["+3V3","SCL"],(70,60),(344.17,215.9)),
]
# Each key: (pin number, name, electrical type, side). All pin endpoints on 2.54 mm grid.
SYMS={
 "Res":[("1","~","passive","L"),("2","~","passive","R")],
 "Fuse":[("1","~","passive","L"),("2","~","passive","R")],
 "Cap":[("1","~","passive","L"),("2","~","passive","R")],
 "CapPol":[("1","+","passive","L"),("2","-","passive","R")],
 "Diode":[("1","K","passive","R"),("2","A","passive","L")],
 "TVS":[("1","K","passive","L"),("2","A","passive","R")],
 "Switch":[("1","~","passive","L"),("2","~","passive","R")],
 "Conn2":[("1","1","passive","R"),("2","2","passive","R")],
 "Conn3":[("1","1","passive","R"),("2","2","passive","R"),("3","3","passive","R")],
 "Conn4":[("1","1","passive","R"),("2","2","passive","R"),("3","3","passive","R"),("4","4","passive","R")],
 "Buck":[("1","VIN","power_in","L"),("2","GND","power_in","L"),("3","VOUT","power_out","R")],
 "Driver":[("1","GND","power_in","L"),("2","IN2","input","L"),("3","IN1","input","L"),("4","ILIM","passive","L"),("5","VM","power_in","R"),("6","OUT1","output","R"),("7","PGND","power_in","R"),("8","OUT2","output","R"),("9","EPAD","power_in","L")],
 "Sense":[("1","OUT","output","R"),("2","GND","power_in","R"),("3","IN+","input","L"),("4","IN-","input","L"),("5","VS","power_in","R")],
 "MCU":[("1","3V3","power_in","L"),("2","EN","input","L"),("3","IO4","bidirectional","L"),("4","IO5","bidirectional","L"),("5","IO6","bidirectional","L"),("6","IO7","bidirectional","L"),("7","IO8","bidirectional","L"),("8","IO9","bidirectional","L"),("9","GND","power_in","L"),("10","IO10","bidirectional","R"),("11","RXD","input","R"),("12","TXD","output","R"),("13","IO18","bidirectional","R"),("14","IO19","bidirectional","R"),("15","IO3","bidirectional","R"),("16","IO2","bidirectional","R"),("17","IO1","bidirectional","R"),("18","IO0","bidirectional","R"),("19","EPAD","power_in","L")],
 "Flag":[("1","~","power_out","R")]
}
# Net names as used on schematic and PCB
NETS=sorted({n for p in PARTS for n in p.pins.values() if n})
BOARD=(96,68)






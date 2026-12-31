from kgen import *
import csv,json
R4='Resistor_SMD:R_0402_1005Metric';C4='Capacitor_SMD:C_0402_1005Metric';C6='Capacitor_SMD:C_0603_1608Metric';C8='Capacitor_SMD:C_0805_2012Metric';L4='Inductor_SMD:L_0402_1005Metric'
def dfix(s):
    t,p,h,x=s.lib['D']; t=t.replace('(number "1"','(number "X"').replace('(number "2"','(number "1"').replace('(number "X"','(number "2"').replace('(name "1"','(name "A"').replace('(name "2"','(name "K"')
    s.lib['D']=(t,{'2':p['1'],'1':p['2']},h,x)
class B(Sch):
    cnt=None
    def ref(s,p):
        s.cnt=s.cnt or {}; s.cnt[p]=s.cnt.get(p,0)+1; return f'{p}{s.cnt[p]}'
    def grid(s,x,y,cols=2,dx=48,dy=7.62): s.gx,s.gy,s.gc,s.gdx,s.gdy,s.gi=x,y,cols,dx,dy,0
    MPN={'20n':'LQW15AN20NG00D','6.8uH 2.2A':'SRN6028-6R8M','120R 3A':'BLM21PG121SN1D','600R':'BLM18AG601SN1D','2A slow 1206':'0468002.NRHF','10V zener':'BZX384-C10','SMAJ15A':'SMAJ15A','BAS16H':'BAS16H','10k NTC 0603':'NCP18XH103F03RB'}
    def p(s,kind,val,a,b,fp=None,mpn=''):
        mpn=mpn or s.MPN.get(val,'')
        x=s.gx+(s.gi%s.gc)*s.gdx; y=s.gy+(s.gi//s.gc)*s.gdy; s.gi+=1
        fp=fp or {'R':R4,'C':C4,'L':L4,'FB':'Inductor_SMD:L_0603_1608Metric','D':'Diode_SMD:D_0402_1005Metric','TL':'','F':'Fuse:Fuse_1206_3216Metric'}[kind]
        n={'2':a,'1':b} if kind=='D' else [a,b]
        s.add(kind,s.ref({'TL':'TL'}.get(kind,kind)),val,fp,n,x,y,mpn)
    def ldo(s,x,y,out,en,val,title):
        s.text(title,x-14,y-9,1.6); s.add('LDO_SOT23-5',s.ref('U'),val,'Package_TO_SOT_SMD:SOT-23-5',{'1':'V5P6','2':'GND','3':en,'4':None,'5':out},x,y,val+'PDBVR')
        s.grid(x+42,y-3.8,1); s.p('C','1u 16V','V5P6','GND',C6); s.p('C','4.7u 10V',out,'GND',C6)
HDR=[]  # shared inter-board connector pin map
# J1: supply and control (16 way). J4: receiver signals and receiver supply (24 way).
SIG={'J1':['V5P6']*4+['GND']*3+['SYN_CLK','GND','SYN_DATA','SYN_LE','SYN_CE','SYN_MUX','GND','TX_EN','RX_EN'],
     'J4':['V5P6']*3+['GND']*3+[x for n in (1,2,3,4) for c in 'IQ' for x in (f'IF_{c}{n}','GND')]+['RX_EN','GND']}
# The cable connectors face each other (the digitizer is stacked behind the radio board) and a flat same-side-contact
# cable joins pin k to pin N+1-k. The RF board therefore uses the reversed list.
def hdr(s,x,y,ref,rev=False):
    pins=SIG[ref][::-1] if rev else SIG[ref]; n=len(pins); m=dict(zip(map(str,range(1,n+1)),pins))
    if ref=='J4' and rev: m={k:(v+'X' if v[:3]=='IF_' and v[-1] in '123' else v) for k,v in m.items()}
    s.sym_ic(f'FFC_{n}',[(i,str(i)) for i in range(1,n+1,2)],[(i,str(i)) for i in range(2,n+1,2)],w=5.08,prefix='J')
    s.add(f'FFC_{n}',ref,f'{n}-way 0.5 mm FFC',f'Connector_FFC-FPC:Hirose_FH12-{n}S-0.5SH_1x{n}-1MP_P0.50mm_Horizontal',m,x,y,f'FH12-{n}S-0.5SH(55)')
# ============ RF BOARD ============
r=B('rf_frontend','10.525 GHz CW radar - RF front end (RO4350B 0.508 mm)','User 760 520'); std(r); dfix(r)
P='passive';I='input';O='output';W='power_in'
r.sym_ic('ADF5355',[(1,'CLK',I),(2,'DATA',I),(3,'LE',I),(4,'CE',I),(26,'PDBRF',I),(30,'MUXOUT',O),None,(29,'REFINA',I),(28,'REFINB',I),None,(7,'CPOUT',O),(20,'VTUNE',I),(22,'RSET',P),(23,'VREF',P),(24,'VBIAS',P),(25,'CREG1',P),(32,'CREG2',P)],
 [(14,'RFOUTB',O),(11,'RFOUTA+',O),(12,'RFOUTA-',O),(5,'AVDD',W),(16,'AVDD',W),(27,'DVDD',W),(10,'VRF',W),(6,'VP',W),(17,'VVCO',W),(19,'VREGVCO',P),(8,'CPGND',W),(9,'AGND',W),(13,'AGNDRF',W),(15,'AGNDRF',W),(18,'AGNDVCO',W),(21,'AGNDVCO',W),(31,'SDGND',W),(33,'EP',W)],w=12.7)
r.sym_ic('LDO_SOT23-5',[(1,'IN',W),(3,'EN',I),(2,'GND',W)],[(5,'OUT','power_out'),(4,'NC','no_connect')])
r.sym_ic('PMA2-123LN+',[(3,'RF_IN',I),(1,'NC',P),(2,'NC',P),(4,'NC',P)],[(6,'RF_OUT+DC',O),(5,'NC',P),(7,'NC',P),(8,'NC',P),(9,'PAD',W)])
r.sym_ic('HMC441LP3E',[(2,'RFIN',I),(6,'Vgg1',P),(7,'Vgg2',P)]+[(i,'NC',P) for i in (1,3,4,5,8)],[(11,'RFOUT',O),(15,'Vdd',W)]+[(i,'NC',P) for i in (9,10,12,13,14,16)]+[(17,'PAD',W)])
r.sym_ic('HFCN-8400+',[(1,'IN',P),(2,'GND',W),(4,'GND',W)],[(3,'OUT',P),(5,'GND',W),(6,'GND',W)],prefix='FL')
r.sym_ic('TCXO_25MHz',[(4,'VDD',W),(1,'EN/NC',P)],[(3,'OUT',O),(2,'GND',W)],prefix='Y')
r.sym_ic('WILKINSON_printed',[(1,'IN',P)],[(2,'OUT_A',P),(3,'OUT_B',P)],prefix='PW')
r.sym_ic('RATRACE_printed',[(1,'RF (sum)',P),(2,'LO (diff)',P)],[(3,'A',P),(4,'B',P),(5,'DC_RTN stub',P)],prefix='PM')
r.sym_ic('ANT_PIN',[(1,'FEED',P)],[(2,'GND',W)],w=5.08,prefix='ANT')
r.text('1. SYNTHESIZER  ADF5355: VCO 5262.5 MHz, RFOUTB 10525 MHz, integer-N',20,28,3)
gn='GND'
r.add('ADF5355','U1','ADF5355BCPZ','Package_CSP:LFCSP-32-1EP_5x5mm_P0.5mm_EP3.6x3.6mm_ThermalVias',{'1':'SYN_CLK','2':'SYN_DATA','3':'SYN_LE','4':'SYN_CE','26':gn,'30':'SYN_MUX','29':'REF_A','28':'REF_B','7':'CP','20':'VTUNE','22':None,'23':'VREF','24':'VBIAS','25':'CREG1','32':'CREG2','14':'SYN_10G5','11':None,'12':None,'5':'3V3_SYN','16':'3V3_SYN','27':'3V3_DIG','10':'3V3_SYN','6':'5V_VCO','17':'5V_VCO','19':'5V_VCO','8':gn,'9':gn,'13':gn,'15':gn,'18':gn,'21':gn,'31':gn,'33':gn},60,62,'ADF5355BCPZ'); r.cnt={'U':1}
r.grid(125,42,2)
for a in (('C','100n','CREG1',gn),('C','100n','CREG2',gn),('C','100n','VBIAS',gn),('C','1u','VREF',gn,C6),('R','4.7k','CP','LF1'),('C','4.7n C0G','LF1',gn,C6),('C','680p C0G','CP',gn),('R','2.2k','CP','VTUNE'),('C','100p C0G','VTUNE',gn),('C','1n','TCXO','REF_A'),('C','1n','REF_B',gn),('R','DNF (51R)','TCXO',gn),
 ('C','10p C0G','3V3_SYN',gn),('C','100n','3V3_SYN',gn),('C','10p C0G','3V3_SYN',gn),('C','100n','3V3_SYN',gn),('C','10p C0G','5V_VCO',gn),('C','100n','5V_VCO',gn),('C','10u','5V_VCO',gn,C8),('C','100n','3V3_DIG',gn),('FB','600R','3V3_SYN','3V3_DIG'),('R','10k','SYN_CE',gn)): r.p(*a)
r.add('TCXO_25MHz','Y1','25 MHz TCXO 2.5 ppm','Oscillator:Oscillator_SMD_SeikoEpson_SG8002CE-4Pin_3.2x2.5mm',{'4':'3V3_DIG','1':None,'3':'TCXO','2':gn},60,98,'ECS-TXO-3225-250-TR')
r.box(16,30,222,138)
r.text('2. DRIVER, FILTERS AND TX / LO POWER AMPS  (two HFCN-8400D+ remove the 5.26 GHz VCO leak)',240,28,3)
def hf(ref,a,b,x,y): r.add('HFCN-8400+',ref,'HFCN-8400D+','Filter:Filter_Mini-Circuits_FV1206-1',{'1':a,'3':b,'2':gn,'4':gn,'5':gn,'6':gn},x,y,'HFCN-8400D+')
def pma(a,b,x,y): r.add('PMA2-123LN+',r.ref('U'),'PMA2-123LN+','radar:MiniCircuits_MC1631-1',{'3':a,'6':b,'9':gn,**{str(i):gn for i in (1,2,4,5,7,8)}},x,y,'PMA2-123LN+')
def hmc(a,b,v,x,y): r.add('HMC441LP3E',r.ref('U'),'HMC441LP3E','Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm_ThermalVias',{'2':a,'11':b,'15':v,'6':None,'7':None,'17':gn,**{str(i):gn for i in (1,3,4,5,8,9,10,12,13,14,16)}},x,y,'HMC441LP3E')
def wilk(a,b,c,x,y): r.add('WILKINSON_printed',r.ref('PW'),'Wilkinson 70.7R printed','',{'1':a,'2':b,'3':c},x,y)
hf('FL1','SYN_10G5','DRV_A',270,42); pma('DRV_IN','DRV_OUT',330,45); hf('FL2','DRV_B','DRV_C',390,42); wilk('DRV_C','TXA_IN','LOA_IN',450,42)
hmc('TXA_IN','TXA_OUT','5V_TX',270,80); hmc('LOA_IN','LO_ROOT','5V_LO',340,80)
r.grid(400,62,2)
for a in (('C','1p C0G','DRV_A','DRV_IN'),('C','1p C0G','DRV_OUT','DRV_B'),('L','20n','5V_LO','DRV_OUT'),('C','10n','5V_LO',gn),('R','100','TXA_IN','LOA_IN'),('C','100p','5V_TX',gn),('C','4.7u','5V_TX',gn,C6),('C','100p','5V_LO',gn),('C','4.7u','5V_LO',gn,C6),
 ('TL','open stubs, 2nd + 3rd harmonic','TXA_OUT','TXA_OUT_OPEN1'),('R','430 (2 dB pad)','TXA_OUT',gn),('R','11 (2 dB pad)','TXA_OUT','TX_ANT'),('R','430 (2 dB pad)','TX_ANT',gn)): r.p(*a)
r.add('ANT_PIN','ANT0','TX antenna pin','',{'1':'TX_ANT','2':gn},300,112)
r.box(236,30,510,138)
r.text('3. LOCAL OSCILLATOR TREE  (+18 dBm in, about +7 dBm at each of 8 mixers)',530,28,3)
wilk('LO_ROOT','LO_23','LO_14',560,42); wilk('LO_23','LO_CH2','LO_CH3',560,60); wilk('LO_14','LO_CH1','LO_CH4',560,78)
r.grid(630,40,2)
for a in (('R','100','LO_23','LO_14'),('R','100','LO_CH2','LO_CH3'),('R','100','LO_CH1','LO_CH4')): r.p(*a)
r.box(526,30,740,138)
r.text('4. RECEIVE CHANNELS  (31 dB of gain ahead of the mixers so diode flicker noise does not set the noise floor)',20,154,3)
for n in (1,2,3,4):
    X=20+(n-1)*182; Y=168; q=f'_{n}'; v={1:'5V_RX13X',2:'5V_RX2X',3:'5V_RX13X',4:'5V_RX4'}[n]
    r.text(f'RX{n}',X,Y-4,2.5); r.box(X-4,Y-10,X+176,Y+182)
    r.add('ANT_PIN',f'ANT{n}',f'RX{n} antenna pin','',{'1':'ANT'+q,'2':gn},X+22,Y+6)
    pma('LNA1_IN'+q,'LNA1_OUT'+q,X+34,Y+26); pma('LNA2_IN'+q,'LNA2_OUT'+q,X+118,Y+26)
    wilk('RF'+q,'RF_I'+q,'RF_Q'+q,X+34,Y+48); wilk(f'LO_CH{n}','LO_I'+q,'LO_Q0'+q,X+118,Y+48)
    for k,ch in enumerate('IQ'):
        lo='LO_I'+q if ch=='I' else 'LO_Q'+q
        r.add('RATRACE_printed',r.ref('PM'),'Rat-race 70.7R printed','',{'1':f'RF_{ch}{q}','2':lo,'3':f'M{ch}A{q}','4':f'M{ch}B{q}','5':None},X+(34 if ch=='I' else 118),Y+68)
    # adjustable pad: 6 dB on RX4, which gets the strongest transmitter leak; 0 dB elsewhere until measured
    sh,se=('150 (6 dB pad)','37.4 (6 dB pad)') if n==4 else ('DNF (pad)','0R (pad)')
    r.grid(X+76,Y+44,1); r.p('R',sh,'PAD'+q,gn); r.p('R',se,'PAD'+q,'RF'+q); r.p('R',sh,'RF'+q,gn)
    r.grid(X+34,Y+88,2,dx=84)
    for a in (('C','1p C0G','ANT'+q,'LNA1_IN'+q),('TL','shorted 90deg stub (ESD)','ANT'+q,gn),('L','20n','5V_L1'+q,'LNA1_OUT'+q),('C','10n','5V_L1'+q,gn),('C','1p C0G','LNA1_OUT'+q,'LNA2_IN'+q),('C','1p C0G','LNA2_OUT'+q,'PAD'+q),('L','20n','5V_L2'+q,'LNA2_OUT'+q),('C','10n','5V_L2'+q,gn),
      ('R','100','RF_I'+q,'RF_Q'+q),('R','100','LO_I'+q,'LO_Q0'+q),('TL','90deg 50R line','LO_Q0'+q,'LO_Q'+q),('C','10n','5V_S1'+q,gn),('TL','shorted 90deg stub, DC return','RF_I'+q,gn),('TL','shorted 90deg stub, DC return','RF_Q'+q,gn)): r.p(*a)
    for ch in 'IQ':
        m=f'IF_{ch}{n}'; M='BAT15-02EL'
        mb=f'IFB_{ch}{n}'; r.p('D',M,f'M{ch}A{q}',m,mpn='BAT1502ELE6327'); r.p('D',M,mb,f'M{ch}B{q}',mpn='BAT1502ELE6327'); r.p('R','0R 1206',m,mb,'Resistor_SMD:R_1206_3216Metric'); r.p('C','4.7p C0G',m,gn); r.p('TL','open 90deg 30R stub',m,m+'_OPEN'); r.p('TL','open 90deg 30R stub',mb,mb+'_OPEN')
r.grid(610,376,2)
for q_ in ('IF_I1','IF_Q1','IF_I2','IF_Q2','IF_I3','IF_Q3','5V_RX13','5V_RX2'): r.p('R','0R 1206',q_,q_+'X','Resistor_SMD:R_1206_3216Metric')
r.text('5. REGULATORS AND BOARD CONNECTORS (flat cables to digitizer, pin order reversed)',20,362,3)
for i,(o,e,v,t) in enumerate((('5V_RX13','RX_EN','TPS7A2050','LNAs RX1+RX3, 204 mA'),('5V_RX2','RX_EN','TPS7A2050','LNAs RX2, 102 mA'),('5V_RX4','RX_EN','TPS7A2050','LNAs RX4, 102 mA'),('5V_LO','RX_EN','TPS7A2050','LO amp + driver, 166 mA'),('5V_TX','TX_EN','TPS7A2050','TX amp, 115 mA, switched'),('5V_VCO','RX_EN','TPS7A2050','VCO + charge pump, 80 mA'),('3V3_SYN','RX_EN','TPS7A2033','Synthesizer 3.3 V, 80 mA'))):
    r.ldo(45+(i%4)*85,380+(i//4)*32,o,e,v,t)
hdr(r,385,378,'J1',rev=True); hdr(r,440,378,'J4',rev=True)
r.grid(500,376,2)
for a in (('C','10u','V5P6',gn,C8),('C','10u','V5P6',gn,C8),('R','100k','TX_EN',gn),('R','100k','RX_EN',gn)): r.p(*a)
# single-ended open nets are intentional (printed stubs)
# ============ DIGITIZER BOARD ============
r.text('6. LNA FEED DAMPING: each amplifier has its own 4.7R and 10n, and the shared 5 V trace is damped with 47R + 10n at both ends, so the second LNA cannot feed the first through the supply',20,440,3); r.grid(30,452,5,dx=70)
for n in (1,2,3,4):
    v={1:'5V_RX13X',2:'5V_RX2X',3:'5V_RX13X',4:'5V_RX4'}[n]
    for k in (1,2): r.p('R','4.7',v,f'5V_L{k}_{n}'); r.p('R','47',v,f'5V_S{k}_{n}')
    r.p('C','10n',f'5V_S2_{n}',gn)
d=B('digitizer','10.525 GHz CW radar - IF, ADC, power and control (FR4, 4 layer)','User 834 420'); std(d); dfix(d)
d.sym_ic('LDO_SOT23-5',[(1,'IN',W),(3,'EN',I),(2,'GND',W)],[(5,'OUT','power_out'),(4,'NC','no_connect')])
d.sym_ic('AP63200WU',[(3,'IN',W),(2,'EN',I),(4,'GND',W)],[(5,'SW',O),(6,'BST',P),(1,'FB',I)])
d.sym_ic('PMOS_SOT23',[(2,'S',P),(1,'G',I)],[(3,'D',P)],w=5.08,prefix='Q')
d.sym_ic('SCREW_2P',[(1,'+',P),(2,'-',P)],[],w=5.08,prefix='J')
d.sym_ic('OPA1678',[(3,'+INA',I),(2,'-INA',I),(5,'+INB',I),(6,'-INB',I)],[(1,'OUTA',O),(7,'OUTB',O),(8,'V+',W),(4,'V-',W)])
d.sym_ic('ADS131M08',[x for c,(p_,n_) in enumerate(((29,30),(32,31),(1,2),(4,3),(5,6),(8,7),(9,10),(12,11))) for x in ((p_,f'AIN{c}P',I),(n_,f'AIN{c}N',I))],
 [(15,'AVDD',W),(26,'DVDD',W),(24,'CAP',P),(14,'REFIN',P),(13,'AGND',W),(28,'AGND',W),(25,'DGND',W),(27,'NC',P),(23,'CLKIN',I),(22,'XTAL2',P),(16,'SYNC/RST',I),(17,'CS',I),(18,'DRDY',O),(19,'SCLK',I),(20,'DOUT',O),(21,'DIN',I)],w=12.7)
d.sym_ic('XO_8M192',[(4,'VDD',W),(1,'OE',I)],[(3,'OUT',O),(2,'GND',W)],prefix='Y')
pn=['GP0','GP1','GND','GP2','GP3','GP4','GP5','GND','GP6','GP7','GP8','GP9','GND','GP10','GP11','GP12','GP13','GND','GP14','GP15','GP16','GP17','GND','GP18','GP19','GP20','GP21','GND','GP22','RUN','GP26','GP27','GND','GP28','ADC_VREF','3V3','3V3_EN','GND','VSYS','VBUS']
d.sym_ic('PICO2',[(i+1,pn[i]) for i in range(20)],[(40-i,pn[39-i]) for i in range(20)],w=12.7)
d.sym_ic('HDR_1x10',[(i,str(i)) for i in range(1,11)],[],w=5.08,prefix='J')
d.text('1. POWER INPUT  9 to 12.6 V in, 5.6 V rail out',20,28,3); d.box(16,30,250,120)
d.add('SCREW_2P','J2','9-12.6 V in','Connector_JST:JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal',{'1':'VIN_RAW','2':gn},40,42,'SM02B-GHS-TB(LF)(SN)')
d.add('PMOS_SOT23','Q1','AO3407A','Package_TO_SOT_SMD:SOT-23',{'2':'VIN','1':'PG','3':'VIN_F'},40,60,'AO3407A')
d.add('AP63200WU','U1','AP63200WU-7','Package_TO_SOT_SMD:TSOT-23-6',{'3':'VIN','2':'VIN','4':gn,'5':'SW','6':'BST','1':'FB56'},45,84,'AP63200WU-7'); d.cnt={'U':1}
d.grid(110,40,3,dx=50)
for a in (('F','2A slow 1206','VIN_RAW','VIN_F'),('R','10k','PG',gn),('D','10V zener','PG','VIN','Diode_SMD:D_SOD-323'),('D','SMAJ15A','GND','VIN_F','Diode_SMD:D_SMA'),('C','10u 25V','VIN',gn,C8),('C','10u 25V','VIN',gn,C8),('C','100n','BST','SW'),('L','6.8uH 2.2A','SW','V56_PRE','Inductor_SMD:L_Bourns-SRN6028'),('C','22u 10V','V56_PRE',gn,C8),('C','22u 10V','V56_PRE',gn,C8),('R','60.4k 1%','V56_PRE','FB56'),('R','10k 1%','FB56',gn),('FB','120R 3A','V56_PRE','V5P6','Inductor_SMD:L_0805_2012Metric'),('C','22u 10V','V5P6',gn,C8),('C','100n','V5P6',gn)): d.p(*a)
d.text('2. ANALOG SUPPLIES AND 1.5 V MIDPOINT',264,28,3); d.box(260,30,500,120)
d.ldo(285,46,'5V_A','V5P6','TPS7A2050','Op-amp supply'); d.ldo(395,46,'3V3_A','V5P6','TPS7A2033','ADC supply')
def opa(n,x,y): d.add('OPA1678',d.ref('U'),'OPA1678IDR','Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',n,x,y,'OPA1678IDR')
opa({'3':'VMID_DIV','2':'VMID','1':'VMID','5':'VMID','6':'VMID_B','7':'VMID_B','8':'5V_A','4':gn},285,88)
d.grid(340,76,3,dx=50)
for a in (('R','12k 1%','3V3_A','VMID_DIV'),('R','10k 1%','VMID_DIV',gn),('C','10u','VMID_DIV',gn,C8),('R','10','VMID','VMID_ADC'),('C','10u','VMID_ADC',gn,C8),('C','100n','5V_A',gn)): d.p(*a)
d.text('3. ADC  ADS131M08, 8.192 MHz clock, 16 or 32 kSPS',514,28,3); d.box(510,30,820,120)
ch=[f'{c}{n}' for n in (1,2,3,4) for c in 'IQ']; an={}
for c,(p_,n_) in enumerate(((29,30),(32,31),(1,2),(4,3),(5,6),(8,7),(9,10),(12,11))): an[str(p_)]='ADC_'+ch[c]; an[str(n_)]='VMID_ADC'
d.add('ADS131M08',d.ref('U'),'ADS131M08IPBS','radar:TQFP-32_5x5mm_P0.5mm',{**an,'15':'3V3_A','26':'3V3_D','24':'ADCCAP','14':gn,'13':gn,'28':gn,'25':gn,'27':gn,'23':'CLK8M','22':None,'16':'ADC_RST','17':'ADC_CS','18':'ADC_DRDY','19':'ADC_SCK','20':'ADC_MISO','21':'ADC_MOSI'},565,72,'ADS131M08IPBS')
d.add('XO_8M192','Y1','8.192 MHz XO','Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm',{'4':'3V3_D','1':'3V3_D','3':'XO_OUT','2':gn},640,46,'ASE-8.192MHZ-LC-T')
d.grid(695,42,3,dx=48)
for a in (('C','1u','3V3_A',gn,C6),('C','100n','3V3_A',gn),('C','1u','3V3_D',gn,C6),('C','100n','3V3_D',gn),('C','220n','ADCCAP',gn),('FB','600R','3V3_A','3V3_D'),('R','33','XO_OUT','CLK8M'),('C','100n','3V3_D',gn),('R','10k','ADC_RST',gn)): d.p(*a)
d.text('4. IF AMPLIFIERS  8 identical channels: gain x20.6 (26 dB), 48 Hz high-pass, about 16 kHz low-pass',20,136,3)
for k in range(4):
    a,b=ch[2*k],ch[2*k+1]; X=20+k*200; Y=150; d.box(X-4,Y-10,X+190,Y+112)
    d.text(f'RX{k+1} I and Q',X,Y-4,2.5)
    opa({'3':'P_'+a,'2':'N_'+a,'1':'O_'+a,'5':'P_'+b,'6':'N_'+b,'7':'O_'+b,'8':'5V_A','4':gn},X+30,Y+10); d.grid(X+94,Y+2,1); d.p('C','100n','5V_A',gn)
    d.grid(X+30,Y+34,2,dx=84)
    for j in range(8):
        for c in (a,b):
            d.p(*(('R','200',f'IF_{c}',gn),('C','330n',f'IF_{c}','P_'+c,C6),('R','10k','P_'+c,'VMID'),('R','510 1%','N_'+c,'G_'+c),('C','10u','G_'+c,gn,C8),('R','10k 1%','O_'+c,'N_'+c),('C','1n C0G','O_'+c,'N_'+c),('R','1k','O_'+c,'ADC_'+c))[j])
    for c in (a,b): d.p('C','2.2n C0G','ADC_'+c,'VMID_ADC')
d.text('5. CONTROL AND DATA  Raspberry Pi Pico 2 buffers ADC blocks, then sends them to the Pi 5 by USB or SPI',20,276,3); d.box(16,280,480,360)
g=lambda i:pn[i-1]
pm={'GP2':'SYN_CLK','GP3':'SYN_DATA','GP4':'SYN_LE','GP5':'SYN_CE','GP6':'SYN_MUX','GP7':'TX_EN','GP8':'PI_MOSI','GP9':'PI_CS','GP10':'PI_SCK','GP11':'PI_MISO','GP12':'PI_READY','GP13':'RX_EN','GP14':'TRIG_IN','GP16':'ADC_MISO','GP17':'ADC_CS','GP18':'ADC_SCK','GP19':'ADC_MOSI','GP20':'ADC_DRDY','GP21':'ADC_RST','GP22':'LED','GP26':'NTC','GND':gn,'VSYS':'VSYS','ADC_VREF':None,'3V3':'3V3_PICO'}
d.add('PICO2','A1','Raspberry Pi Pico 2 (module)','radar:RaspberryPi_Pico2_SMD',{str(i):pm.get(g(i)) for i in range(1,41)},60,315,'SC1631')
d.add('HDR_1x10','J3','To Pi 5 SPI + trigger','Connector_JST:JST_GH_SM10B-GHS-TB_1x10-1MP_P1.25mm_Horizontal',{'1':gn,'2':'PI_SCK','3':gn,'4':'PI_MOSI','5':'PI_MISO','6':'PI_CS','7':'PI_READY','8':'TRIG_IN','9':gn,'10':gn},150,305,'SM10B-GHS-TB(LF)(SN)')
d.grid(210,295,3,dx=54)
for a in (('D','BAS16H','V5P6','VSYS','Diode_SMD:D_SOD-123F'),('C','10u','VSYS',gn,C8),('R','10k 1%','3V3_PICO','NTC'),('R','10k NTC 0603','NTC',gn,'Resistor_SMD:R_0603_1608Metric'),('R','1k','LED','LED_A'),('D','LED green','LED_A',gn,'LED_SMD:LED_0603_1608Metric'),('R','100k','TX_EN',gn),('R','10k','TRIG_IN',gn),('R','47k','ADC_CS','3V3_D')): d.p(*a)
d.text('6. BOARD CONNECTORS (flat cables to RF board J1 and J4)',510,276,3); hdr(d,560,310,'J1'); hdr(d,630,310,'J4')
OPEN_OK=lambda n:n.endswith('_OPEN')  or n in('TXA_OUT_OPEN1','VMID_B')
if __name__=='__main__':
    import os,collections
    out='/mnt/project-files/radar-10ghz-small/schematics'; os.makedirs(out,exist_ok=True)
    for s in (r,d):
        os.makedirs(f'/tmp/w2/sch/{s.name}',exist_ok=True); s.write(f'/tmp/w2/sch/{s.name}/{s.name}.kicad_sch')
        open(f'/tmp/w2/sch/{s.name}/{s.name}.kicad_pro','w').write('{"meta":{"filename":"%s.kicad_pro","version":1}}'%s.name)
        refs=[p['ref'] for p in s.parts]; assert len(refs)==len(set(refs)),[k for k,v in collections.Counter(refs).items() if v>1]
        print(s.name,len(s.parts),'parts',len(s.nets),'nets; single-pin nets:',[n for n,v in s.nets.items() if len(v)<2 and not OPEN_OK(n)])
        json.dump({n:sorted(v) for n,v in s.nets.items()},open(f'/tmp/w2/sch/{s.name}.nets.json','w'))
        g=collections.defaultdict(list)
        for p in s.parts:
            if p['sym'] in('TL','WILKINSON_printed','RATRACE_printed','ANT_PIN'): continue
            g[(p['val'],p['mpn'],p['fp'])].append(p['ref'])
        with open(f'/tmp/w2/sch/{s.name}_bom.csv','w',newline='') as f:
            w=csv.writer(f); w.writerow(['Qty','Value','MPN','Footprint','Refs'])
            for (v,m,fp),rf in sorted(g.items(),key=lambda t:t[1][0]): w.writerow([len(rf),v,m,fp,' '.join(rf)])

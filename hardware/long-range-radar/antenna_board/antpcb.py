import pcbnew as pn, sys, json, math
sys.path.insert(0,'/tmp/w2/pcb')
mm=pn.FromMM; V=lambda x,y:pn.VECTOR2I(mm(x),mm(y))
L,W,S,dx=6.92,9.3,8.6,19.5; w100,w70,wl,w50,yb1,lq=.40,1.3,1.0,1.66,-3.0,4.45
def boxes():
    b=[];a=w100/2
    for c in (-1.5,-.5,.5,1.5):
        x=c*dx; b+=[(x-W/2,0,x+W/2,L),(x-wl/2,L,x+wl/2,L+S),(x-W/2,L+S,x+W/2,2*L+S),(x-a,yb1-a,x+a,0)]
    for s in (-1,1):
        xc=s*dx; b+=[(xc-dx/2-a,yb1-a,xc+dx/2+a,yb1+a),(xc-w70/2,yb1-a-lq,xc+w70/2,yb1-a)]
    y2=yb1-a-lq; b+=[(-dx-a,y2-2*a,dx+a,y2)]; yp=y2-a; b.append((-w50/2,yp-w50/2,w50/2,yp+w50/2)); return b,yp
D,d=float(sys.argv[1]),float(sys.argv[2]); out=sys.argv[3]
B,yp=boxes(); pos=json.load(open('/tmp/w2/pcb/best.json')); cy=7.0; BW,BH=210,130; OX,OY=33,33
T=lambda x,y:V(OX+BW/2+x,OY+BH/2-y)      # seen from the front (radiating) side, z up
b=pn.CreateEmptyBoard(); ds=b.GetDesignSettings(); ds.SetBoardThickness(mm(.832)); b.SetCopperLayerCount(2)
ds.m_TrackMinWidth=mm(.15); ds.m_MinClearance=mm(.15); ds.m_CopperEdgeClearance=mm(.4)
tb=b.GetTitleBlock(); tb.SetTitle('10.525 GHz antenna board: 1 TX + 4 RX, 4x2 patches each'); tb.SetRevision('0.2 small'); tb.SetDate('2026-12-26'); tb.SetComment(0,'RO4350B 0.762 mm (30 mil), 1 oz, 2 layer. Dk design value 3.66'); tb.SetComment(1,'SIMULATED, NOT MEASURED. Tuned for 2 mm ASA cover, 4 mm air gap')
gnd=pn.NETINFO_ITEM(b,'GND'); b.Add(gnd); names=['TX','RX1','RX2','RX3','RX4']; info=[]
def rect(x0,y0,x1,y1,layer,w=.1):
    s=pn.PCB_SHAPE(b,pn.SHAPE_T_RECT); s.SetStart(T(x0,y0)); s.SetEnd(T(x1,y1)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)
rect(-BW/2,-BH/2,BW/2,BH/2,pn.Edge_Cuts)
holes=[]
for n,q in zip(names,pos):
    net=pn.NETINFO_ITEM(b,'FEED_'+n); b.Add(net)
    fp=pn.FOOTPRINT(b); fp.SetReference('ANT_'+n); fp.SetValue('4x2 patch array'); c=(q[0],q[1]-cy+yp); fp.SetPosition(T(*c)); fp.SetAttributes(pn.FP_EXCLUDE_FROM_BOM|pn.FP_EXCLUDE_FROM_POS_FILES)
    p=pn.PAD(fp); p.SetNumber('1'); p.SetAttribute(pn.PAD_ATTRIB_PTH); p.SetShape(pn.PAD_SHAPE_CIRCLE); p.SetSize(V(1.1,1.1)); p.SetDrillSize(V(d,d)); ls=pn.LSET.AllCuMask(); ls.AddLayer(pn.F_Mask); ls.AddLayer(pn.B_Mask); p.SetLayerSet(ls); p.SetPosition(T(*c)); p.SetNet(net); p.SetLocalClearance(mm((D-1.1)/2)); fp.Add(p)
    m=pn.PAD(fp); m.SetNumber('1'); m.SetAttribute(pn.PAD_ATTRIB_SMD); m.SetShape(pn.PAD_SHAPE_CUSTOM); m.SetAnchorPadShape(pn.PAD_SHAPE_CIRCLE); m.SetSize(V(.5,.5)); l2=pn.LSET(pn.F_Cu); l2.AddLayer(pn.F_Mask); m.SetLayerSet(l2); m.SetPosition(T(*c)); m.SetNet(net)
    u=pn.SHAPE_POLY_SET()
    for x0,y0,x1,y1 in B:
        ch=pn.SHAPE_LINE_CHAIN()
        for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)): ch.Append(mm(round(x,4)),mm(round(-(y-yp),4)))
        ch.SetClosed(True); u.AddOutline(ch)
    u.Simplify(pn.SHAPE_POLY_SET.PM_FAST); assert u.OutlineCount()==1
    m.AddPrimitivePoly(u,0,True); fp.Add(m)
    fp.Reference().SetLayer(pn.F_Fab); fp.Value().SetLayer(pn.F_Fab); b.Add(fp)
    info.append((n,q,[round(v,2) for v in c]))
    holes+=[(c[0],c[1]+sy*6.11) for sy in (-1,1)]   # 12.22 mm apart: fits a two-hole flange SMA connector
    t=pn.PCB_TEXT(b); t.SetText(n); t.SetLayer(pn.F_SilkS); t.SetPosition(T(c[0]+12,c[1]-4)); t.SetTextSize(V(2,2)); b.Add(t)
POSTS=[(-85.6,60),(100,60),(-100,-60),(100,-60)]; holes+=POSTS
holes+=[(-100,21.5),(-28,9.6),(-100,-50),(-25.4,-36.5)]   # digitizer posts
# keep holes off array metal
met=[(x0+q[0],y0+q[1]-cy,x1+q[0],y1+q[1]-cy) for q in pos for x0,y0,x1,y1 in B]
for i,(x,y) in enumerate(holes):
    dist=min(math.hypot(max(x0-x,0,x-x1),max(y0-y,0,y-y1)) for x0,y0,x1,y1 in met); assert dist>2.6,(i,x,y,dist); assert abs(x)<BW/2-3 and abs(y)<BH/2-2.9,(x,y)
    fp=pn.FOOTPRINT(b); fp.SetReference(f'H{i+1}'); fp.SetValue('M2.5'); fp.SetPosition(T(x,y)); fp.SetAttributes(pn.FP_EXCLUDE_FROM_BOM|pn.FP_EXCLUDE_FROM_POS_FILES)
    p=pn.PAD(fp); p.SetNumber('1'); p.SetAttribute(pn.PAD_ATTRIB_PTH); p.SetShape(pn.PAD_SHAPE_CIRCLE); p.SetSize(V(4.4,4.4)); p.SetDrillSize(V(2.7,2.7)); ls=pn.LSET.AllCuMask(); ls.AddLayer(pn.F_Mask); ls.AddLayer(pn.B_Mask); p.SetLayerSet(ls); p.SetPosition(T(x,y)); p.SetNet(gnd); p.SetZoneConnection(pn.ZONE_CONNECTION_FULL); fp.Add(p); fp.Reference().SetLayer(pn.F_Fab); fp.Value().SetLayer(pn.F_Fab); b.Add(fp)
z=pn.ZONE(b); z.SetLayer(pn.B_Cu); z.SetNet(gnd); o=z.Outline(); o.NewOutline()
for x,y in ((-1,-1),(1,-1),(1,1),(-1,1)): o.Append(T(x*(BW/2-.5),y*(BH/2-.5)))
z.SetLocalClearance(mm(.2)); z.SetMinThickness(mm(.2)); z.SetPadConnection(pn.ZONE_CONNECTION_FULL); b.Add(z)
# bare ground on the back (mates with RF board ground)
bm=pn.PCB_SHAPE(b,pn.SHAPE_T_RECT); bm.SetStart(T(-BW/2+.5,-BH/2+.5)); bm.SetEnd(T(BW/2-.5,BH/2-.5)); bm.SetFilled(True); bm.SetLayer(pn.B_Mask); bm.SetWidth(0); b.Add(bm)
for i,s in enumerate(('FRONT, THIS SIDE TO TARGET, THIS EDGE UP','10.525 GHz ANT rev0.2 small  RO4350B 0.762 mm')):
    t=pn.PCB_TEXT(b); t.SetText(s); t.SetLayer(pn.F_SilkS); t.SetPosition(T(*((66,48),(-68,-61.5))[i])); t.SetTextSize(V(1.2,1.2)); b.Add(t)
b.Save(out); b=pn.LoadBoard(out); b.BuildConnectivity(); pn.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out); pn.WriteDRCReport(b,out.replace('.kicad_pcb','_drc.txt'),pn.EDA_UNITS_MILLIMETRES,True)
json.dump(info,open('/tmp/w2/pcb/pos.json','w')); print(info)
q=open(out).read(); open(out,'w').write(q.replace('(paper "A4")','(paper "A3")'))
json.dump([[round(x,2),round(y,2)] for x,y in holes],open('/tmp/w2/pcb/holes.json','w'))

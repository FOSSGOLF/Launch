import uuid,math
U=lambda:str(uuid.uuid4()); G=1.27
def eff(sz=1.27,just=None,hide=False): return f'(effects (font (size {sz} {sz})){" (justify "+just+")" if just else ""}{" hide" if hide else ""})'
class Sch:
    def __init__(s,name,title,paper='A1',rev='0.1'):
        s.name=name;s.title=title;s.paper=paper;s.rev=rev;s.lib={};s.items=[];s.root=U();s.parts=[];s.nets={}
    def sym_ic(s,name,left,right,w=10.16,prefix='U'):
        n=max(len(left),len(right)); h=(n+1)*2.54/2; g=[f'(symbol "radar:{name}" (pin_names (offset 0.5)) (in_bom yes) (on_board yes)',
         f'(property "Reference" "{prefix}" (at 0 {h+1.27:.2f} 0) {eff()})',f'(property "Value" "{name}" (at 0 {-h-1.27:.2f} 0) {eff()})',f'(property "Footprint" "" (at 0 0 0) {eff(hide=True)})',f'(property "Datasheet" "" (at 0 0 0) {eff(hide=True)})',
         f'(symbol "{name}_0_1" (rectangle (start {-w:.2f} {h:.2f}) (end {w:.2f} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',f'(symbol "{name}_1_1"']
        pos={}
        for side,pins in (('L',left),('R',right)):
            for i,p in enumerate(pins):
                if p is None: continue
                num,nm,ty=p if len(p)==3 else (*p,'passive'); y=(n-1)*1.27-i*2.54; x=-(w+2.54) if side=='L' else w+2.54
                g.append(f'(pin {ty} line (at {x:.2f} {y:.2f} {0 if side=="L" else 180}) (length 2.54) (name "{nm}" {eff()}) (number "{num}" {eff()}))'); pos[str(num)]=(x,-y,side)
        g.append('))'); s.lib[name]=('\n'.join(g),pos,h,prefix)
    def sym_2(s,name,prefix,art):
        g=[f'(symbol "radar:{name}" (pin_numbers hide) (pin_names (offset 0) hide) (in_bom yes) (on_board yes)',f'(property "Reference" "{prefix}" (at 0 2.03 0) {eff()})',f'(property "Value" "{name}" (at 0 -2.03 0) {eff()})',f'(property "Footprint" "" (at 0 0 0) {eff(hide=True)})',f'(property "Datasheet" "" (at 0 0 0) {eff(hide=True)})',
          f'(symbol "{name}_0_1" {art})',f'(symbol "{name}_1_1" (pin passive line (at -3.81 0 0) (length 1.27) (name "1" {eff()}) (number "1" {eff()})) (pin passive line (at 3.81 0 180) (length 1.27) (name "2" {eff()}) (number "2" {eff()}))))']
        s.lib[name]=('\n'.join(g),{'1':(-3.81,0,'L'),'2':(3.81,0,'R')},1,prefix)
    def add(s,sym,ref,val,fp,nets,x,y,mpn='',nc=()):
        x=round(x/G)*G;y=round(y/G)*G; txt,pos,h,_=s.lib[sym]; small=len(pos)==2 and h==1
        s.parts.append(dict(ref=ref,val=val,fp=fp,mpn=mpn,sym=sym))
        dy=(1.9 if small else h+1.27)
        o=[f'(symbol (lib_id "radar:{sym}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {U()})',f'(property "Reference" "{ref}" (at {x:.2f} {y-dy:.2f} 0) {eff(1.1 if small else 1.27)})',f'(property "Value" "{val}" (at {x:.2f} {y+dy:.2f} 0) {eff(1.0 if small else 1.27)})',f'(property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) {eff(hide=True)})',f'(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {eff(hide=True)})',f'(property "MPN" "{mpn}" (at {x:.2f} {y:.2f} 0) {eff(hide=True)})']
        o+=[f'(pin "{n}" (uuid {U()}))' for n in pos]; o.append(f'(instances (project "{s.name}" (path "/{s.root}" (reference "{ref}") (unit 1)))))'); s.items.append('\n'.join(o))
        for n,(px,py,side) in pos.items():
            net=nets.get(n) if isinstance(nets,dict) else nets[int(n)-1]
            X,Y=x+px,y+py
            if net is None:
                assert n in nc or (isinstance(nets,dict) and n in nets),(ref,n,'unassigned'); s.items.append(f'(no_connect (at {X:.2f} {Y:.2f}) (uuid {U()}))'); continue
            s.nets.setdefault(net,[]).append((ref,n)); d=-2.54 if side=='L' else 2.54
            s.items.append(f'(wire (pts (xy {X:.2f} {Y:.2f}) (xy {X+d:.2f} {Y:.2f})) (stroke (width 0) (type default)) (uuid {U()}))')
            s.items.append(f'(global_label "{net}" (shape passive) (at {X+d:.2f} {Y:.2f} {180 if side=="L" else 0}) {eff(1.1,"right" if side=="L" else "left")} (uuid {U()}))')
    def text(s,t,x,y,sz=2.5): s.items.append(f'(text "{t}" (at {x:.2f} {y:.2f} 0) {eff(sz,"left bottom")} (uuid {U()}))')
    def box(s,x0,y0,x1,y1): s.items.append(f'(rectangle (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {U()}))')
    def write(s,path):
        body='\n'.join(s.items); lib='\n'.join(v[0] for v in s.lib.values())
        open(path,'w').write(f'(kicad_sch (version 20230121) (generator radar_gen)\n(uuid {s.root})\n(paper {("\"User\" "+s.paper[5:]) if s.paper.startswith("User") else chr(34)+s.paper+chr(34)})\n(title_block (title "{s.title}") (date "2026-12-26") (rev "{s.rev}") (comment 1 "UNTESTED DESIGN - review before fabrication"))\n(lib_symbols\n{lib}\n)\n{body}\n(sheet_instances (path "/" (page "1")))\n)\n')
def std(s):
    st='(stroke (width 0.254) (type default)) (fill (type none))'
    s.sym_2('R','R',f'(rectangle (start -2.54 0.76) (end 2.54 -0.76) {st})')
    s.sym_2('C','C',f'(polyline (pts (xy -0.5 1.3) (xy -0.5 -1.3)) {st}) (polyline (pts (xy 0.5 1.3) (xy 0.5 -1.3)) {st}) (polyline (pts (xy -2.54 0) (xy -0.5 0)) {st}) (polyline (pts (xy 0.5 0) (xy 2.54 0)) {st})')
    s.sym_2('L','L',f'(arc (start -2.54 0) (mid -1.69 0.85) (end -0.85 0) {st}) (arc (start -0.85 0) (mid 0 0.85) (end 0.85 0) {st}) (arc (start 0.85 0) (mid 1.69 0.85) (end 2.54 0) {st})')
    s.sym_2('FB','FB',f'(rectangle (start -2.54 0.9) (end 2.54 -0.9) (stroke (width 0.254) (type default)) (fill (type background)))')
    s.sym_2('D','D',f'(polyline (pts (xy -1.27 1.1) (xy -1.27 -1.1) (xy 1.27 0) (xy -1.27 1.1)) {st}) (polyline (pts (xy 1.27 1.1) (xy 1.27 -1.1)) {st}) (polyline (pts (xy -2.54 0) (xy 2.54 0)) {st})')
    s.sym_2('TL','TL',f'(polyline (pts (xy -2.54 0.5) (xy 2.54 0.5)) {st}) (polyline (pts (xy -2.54 -0.5) (xy 2.54 -0.5)) {st})')
    s.sym_2('F','F',f'(rectangle (start -2.54 0.76) (end 2.54 -0.76) {st}) (polyline (pts (xy -2.54 0) (xy 2.54 0)) {st})')

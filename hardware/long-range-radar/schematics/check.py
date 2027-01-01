import re,json,sys
for b in ('rf_frontend','digitizer'):
    t=open(f'/tmp/w2/sch/{b}.net').read(); want=json.load(open(f'/tmp/w2/sch/{b}.nets.json')); got={}
    for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\n    \(net |\Z)',t,re.S):
        got[m[1]]=sorted(re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)',m[2]))
    bad=[n for n in want if sorted(map(tuple,want[n]))!=got.get(n)]
    extra=[n for n in got if n not in want and not n.startswith('unconnected')]
    print(b,len(want),'nets, KiCad mismatch:',bad[:5],'extra:',extra[:5],'NC pins',sum(n.startswith('unconnected') for n in got))

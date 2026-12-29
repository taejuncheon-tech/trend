import re,sys,ast
L=open(sys.argv[1]).read().split('## ')[1:]
for b in L:
    if 'Blender' in b.split(chr(10))[1]: continue
    k,v=b.split('\n',1); it=[x.split(':',1) for x in v.strip().splitlines()[0].split(' | ')]; it=[(float(a),ast.literal_eval(b)) for a,b in it]
    if 'hInLeg' in k or 'ftInPel' in k: bad=[(t,x) for t,x in it if x[0]>1.5]
    elif 'hInHead' in k: bad=[(t,x) for t,x in it if x>1]
    elif 'bodyMinz' in k: bad=[(t,x) for t,x in it if x<-1.0]
    elif k=='Yhead': bad=[(t,x) for t,x in it if x[0]<3 or x[1]>97]
    else: continue
    print(k,'OK' if not bad else 'FAIL',bad[:4])

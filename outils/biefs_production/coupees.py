import sys,json,glob,os
for f in sorted(glob.glob(sys.argv[1]+'/lieu/*/meta.js')):
    t=open(f).read(); m=json.loads(t[t.index('{'):t.rindex(';')]); m=m.get('meta',m); F=json.load(open('/home/claude/travail/biefs/prep/'+m['id']+'.json'))
    print(m['id'], len(F['fosses'] or []), 'fosses, coupées :', m.get('coupees','PAS REFAIT'), sum(1 for q in F['fosses'] or [] if q['coupee']))

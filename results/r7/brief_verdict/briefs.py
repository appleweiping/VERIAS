import sys
B='/home/user/Netlist2Schematic/runs/r7_594528a4/dev/'
def brief_text(arm,p):
    t=open(f'{B}{arm}/{p}/draft_request.txt').read()
    if '# Analysis brief\n' not in t: return None
    s=t.split('# Analysis brief\n',1)[1]
    ends=[i for i in (s.find('\n# Hints:'),s.find('\n# Arrangement of'),s.find('\n# Exemplars'),s.find('\n# Other similar'),s.find('\nWrite the schematic.')) if i>=0]
    return s[:min(ends)]
if __name__=='__main__':
    for p in sys.argv[2:]:
        print('=====',p, sys.argv[1]); print(brief_text(sys.argv[1],p))

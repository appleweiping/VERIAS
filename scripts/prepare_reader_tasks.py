"""Small source-checked reading tasks; no participant results or readability claim.

Run with the fixed ALIGN input directory and a directory of final saved drawings.
Answers come from audited device terminals, never from a model interpretation.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT)]
from scripts.run_align_deepseek import load_item


TASKS={
 'five_transistor_ota':[
  ('structure','指出共享尾节点的输入差分管及其两个输入端。',
   {'devices':['mn2','mn3'],'nets':['vin','vip','tail']},
   [('mn2','g','vin'),('mn3','g','vip'),('mn2','s','tail'),('mn3','s','tail')]),
  ('signal_trace','从尾节点 tail 追踪到 VSS，经过哪只管？其栅极由什么控制？',
   {'devices':['mn1'],'nets':['tail','vss','vbias']},
   [('mn1','d','tail'),('mn1','s','vss'),('mn1','g','vbias')]),
  ('feedback_connection','哪只 PMOS 栅漏短接？这个节点还接到哪些 MOS 引脚？',
   {'devices':['mp5','mp4','mn3'],'nets':['vop']},
   [('mp5','g','vop'),('mp5','d','vop'),('mp4','g','vop'),('mn3','d','vop')])],
 'ring_oscillator':[
  ('feedback_loop','沿每级输出到下一级栅极，写出闭合的五级反馈路径。',
   {'path':['vo','xi0','n1','xi1','n2','xi2','n3','xi3','n4','xi4','vo']},
   [(f'xi{i}/{mos}','g',('vo','n1','n2','n3','n4')[i]) for i in range(5) for mos in ('mp0','mn0')]+
   [(f'xi{i}/{mos}','d',('n1','n2','n3','n4','vo')[i]) for i in range(5) for mos in ('mp0','mn0')]),
  ('power_domain','vctl 与 vccx 在 PMOS 中分别连接哪个引脚？',
   {'vctl':'PMOS source','vccx':'PMOS bulk'},
   [(f'xi{i}/mp0','s','vctl') for i in range(5)]+[(f'xi{i}/mp0','b','vccx') for i in range(5)]),
  ('structure','选择同一级的 PMOS/NMOS，并指出其共享栅极和共享漏极。',
   {'example':'xi2/mp0 + xi2/mn0','gate':'n2','drain':'n3'},
   [('xi2/mp0','g','n2'),('xi2/mn0','g','n2'),('xi2/mp0','d','n3'),('xi2/mn0','d','n3')])],
 'linear_equalizer':[
  ('signal_trace','从 vin1 与 vin2 分别追踪输入晶体管堆叠到输出。',
   {'vin1':'xi1/mn0, xi1/mn1; vout_ctle1','vin2':'xi0/mn0, xi0/mn1; vout_ctle2'},
   [('xi1/mn0','g','vin1'),('xi1/mn1','g','vin1'),('xi1/mn0','d','vout_ctle1'),
    ('xi0/mn0','g','vin2'),('xi0/mn1','g','vin2'),('xi0/mn0','d','vout_ctle2')]),
  ('control','哪只 MOS 受 s0_ctle 控制，哪只受 s3_ctle 控制？',
   {'s0_ctle':'mn6','s3_ctle':'mn9'},[('mn6','g','s0_ctle'),('mn9','g','s3_ctle')]),
  ('hierarchy','xi0 与 xi1 都引用哪个子单元？每个实例内有多少只串联 MOS？',
   {'cell':'nfet2x','MOS_per_instance':2,'local_net':'n1 is scoped per instance'},
   [('xi0/mn0','s','xi0/n1'),('xi0/mn1','d','xi0/n1'),
    ('xi1/mn0','s','xi1/n1'),('xi1/mn1','d','xi1/n1')])]
}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs',type=Path,required=True)
    ap.add_argument('--drawings',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    records=[];questions=['# 导师读图核对任务','',
        '尚未开展人员实验。请记录每题用时、答案和歧义；不以这些任务的存在证明可读性提高。',
        '可先看图作答，再查看答案文件。任务只要求源网表可直接确认的连接关系。','']
    for name,tasks in TASKS.items():
        item=load_item(a.inputs/f'{name}.sp')
        devs={d.name.casefold():d for d in item['circuit'].devices}
        drawings=sorted(a.drawings.rglob(f'*{name}*s0*.display.drawio'))
        if not drawings:
            drawings=sorted(a.drawings.rglob(f'{name}.display.drawio'))
        if not drawings:
            raise ValueError(f'No saved diagram for {name}')
        drawing=next((p for p in drawings if 'twinE' in p.name),drawings[0])
        questions += [f'## {name}', '', f'图文件：`{drawing.name}`','']
        for index,(kind,question,answer,pins) in enumerate(tasks,1):
            facts=[]
            for device,role,net in pins:
                got=devs[device.casefold()].pins[role]
                if got.casefold()!=net.casefold():
                    raise AssertionError((name,device,role,got,net))
                facts.append({'device':device,'pin':role,'net':got})
            questions.append(f'{index}. {question}')
            records.append({'case':name,'task':index,'kind':kind,'question':question,'answer':answer,
                            'source_checked_terminals':facts,'input_sha256':item['sha256'],
                            'drawing':str(drawing.resolve()),
                            'drawing_sha256':hashlib.sha256(drawing.read_bytes()).hexdigest()})
        questions.append('')
    (a.out/'questions.md').write_text('\n'.join(questions),encoding='utf-8')
    (a.out/'answer_key.json').write_text(json.dumps({'human_study_run':False,'tasks':records},
                                                  ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(records)} tasks with source-checked terminal facts')


if __name__=='__main__':main()

#!/usr/bin/env python3
"""Offline installer tests against a stateful fake Multica CLI, not a live server."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from catalog import SKILLS
from prepare import skill_files

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'install_multica.py'
FAKE = r'''#!/usr/bin/env python3
import copy,json,os,pathlib,re,sys
p=pathlib.Path(os.environ['FAKE_DB'])
d=json.loads(p.read_text()) if p.exists() else {'skills':[], 'agents':[], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}
a=sys.argv[1:]
ver=os.getenv('FAKE_VERSION','multica 0.13.0')
is_legacy=ver.startswith('multica 0.7.')
omit_v13=bool(os.getenv('OMIT_V13_FIELDS'))
if a == ['version']: print(ver); sys.exit(0)
if a[:1] == ['--profile']: a=a[2:]
if a[:1] != ['--workspace-id'] or a[1] != 'workspace-1': sys.exit(8)
a=a[2:]
if '--allow-external-file' in a: sys.exit(5)
def val(flag): return a[a.index(flag)+1]
def read_content_file():
 if '--content' in a: return val('--content')
 rel=pathlib.Path(val('--content-file'))
 if rel.is_absolute() or '..' in rel.parts or '\\' in str(rel): sys.exit(5)
 cwd=pathlib.Path.cwd().resolve()
 full=(cwd/rel).resolve()
 try: full.relative_to(cwd)
 except ValueError: sys.exit(5)
 text=full.read_bytes().decode('utf-8')
 if not text.strip(): sys.exit(5)
 return text
def next_file_id():
 nums=[int(f['id'].split('-')[-1]) for s in d['skills'] for f in s.get('files',[]) if isinstance(f.get('id'),str) and f['id'].startswith('file-') and f['id'].split('-')[-1].isdigit()]
 return 'file-'+str(max(nums+[0])+1)
def log_skill_op(op):
 sp=os.getenv('FAKE_SKILL_LOG')
 if not sp: return
 lp=pathlib.Path(sp)
 items=json.loads(lp.read_text()) if lp.exists() else []
 items.append({'op':op,'args':list(a),'base_revision':int(val('--base-revision')) if '--base-revision' in a else None})
 lp.write_text(json.dumps(items))
def check_base_rev(skill, op):
 bump_op=os.getenv('CONCURRENT_BUMP_ON_OP')
 marker=os.getenv('CONCURRENT_BUMP_MARKER')
 if bump_op and marker and f"{skill['name']}:{op}" == bump_op and not pathlib.Path(marker).exists():
  pathlib.Path(marker).write_text('1')
  skill['revision']=skill.get('revision',1)+1
  skill['description']='mid-sync concurrent edit'
 if '--base-revision' in a:
  if is_legacy: sys.exit(5)
  br=int(val('--base-revision'))
  if br<=0: sys.exit(5)
  cur=skill.get('revision',1)
  if br != cur:
   p.write_text(json.dumps(d))
   sys.stderr.write(f'{op}: the skill changed since revision {br}, so nothing was written (revision_conflict)\n')
   sys.exit(9)
def created(kind, obj):
 number=max([int(x['id'].split('-')[-1]) for x in d[kind+'s'] if x['id'].startswith(kind+'-') and x['id'].split('-')[-1].isdigit()]+[0])+1
 obj['id']=kind+'-'+str(number); d[kind+'s'].append(obj); return obj
write = any(a[:2]==x for x in [['skill','create'],['skill','update'],['agent','create'],['agent','update'],['squad','create'],['squad','update'],['runtime','concurrency']]) or a[:3] in [['skill','files','upsert'],['skill','files','delete'],['agent','skills','add'],['agent','skills','set'],['squad','member','add'],['squad','member','remove'],['squad','member','set-role']]
if write:
 d['writes']+=1
 if os.getenv('FAIL_AT') == str(d['writes']): p.write_text(json.dumps(d)); sys.exit(7)
if a[:2] == ['runtime','list']: out=d['runtimes']
elif a[:2] == ['runtime','concurrency']:
 if is_legacy or len(a) != 6 or a[4:] != ['--output','json']: sys.exit(5)
 out=next((x for x in d['runtimes'] if x['id']==a[2]), None)
 if out is None: sys.exit(5)
 lim=a[3]
 if lim.lower()=='none':
  out.pop('max_concurrent_tasks',None)
 else:
  n=int(lim)
  if not 1<=n<=50: sys.exit(5)
  if not omit_v13: out['max_concurrent_tasks']=n
elif a[:2] in [['skill','list'],['agent','list'],['squad','list']]: out=d[a[0]+'s']
elif a[:2] == ['skill','create']:
 if a[-2:] != ['--output','json'] or '--base-revision' in a: sys.exit(5)
 name=val('--name')
 if any(x['name'].casefold()==name.casefold() for x in d['skills']): sys.exit(9)
 content=read_content_file()
 base={'name':name,'content':content,'files':[]}
 if '--description' in a: base['description']=val('--description')
 if not omit_v13: base['revision']=1
 log_skill_op('create')
 out=created('skill', base)
elif a[:2] == ['skill','update']:
 if a[-2:] != ['--output','json']: sys.exit(5)
 skill=next(x for x in d['skills'] if x['id']==a[2])
 log_skill_op('update')
 check_base_rev(skill, 'update')
 if '--name' in a: skill['name']=val('--name')
 if '--description' in a: skill['description']=val('--description')
 if '--content-file' in a or '--content' in a: skill['content']=read_content_file()
 if not omit_v13: skill['revision']=skill.get('revision',1)+1
 out=skill
elif a[:3] == ['skill','files','upsert']:
 if a[-2:] != ['--output','json']: sys.exit(5)
 skill=next(x for x in d['skills'] if x['id']==a[3])
 rel=val('--path')
 if not rel or rel.startswith('/') or '..' in pathlib.PurePosixPath(rel).parts or '\\' in rel or rel.lower()=='skill.md': sys.exit(5)
 content=read_content_file()
 log_skill_op('upsert')
 check_base_rev(skill, 'upsert')
 existing_f=next((f for f in skill.setdefault('files',[]) if f['path']==rel), None)
 if existing_f is not None:
  existing_f['content']=content
  f_out=existing_f
 else:
  f_out={'id':next_file_id(),'skill_id':skill['id'],'path':rel,'content':content}
  skill['files'].append(f_out)
 if not omit_v13: skill['revision']=skill.get('revision',1)+1
 out={k:v for k,v in f_out.items()}
elif a[:3] == ['skill','files','delete']:
 if '--output' in a or len(a) not in (5,7): sys.exit(5)
 skill=next(x for x in d['skills'] if x['id']==a[3])
 file_id=a[4]
 log_skill_op('delete')
 check_base_rev(skill, 'delete')
 before_len=len(skill.get('files',[]))
 skill['files']=[f for f in skill.get('files',[]) if f.get('id')!=file_id]
 if len(skill['files'])==before_len: sys.exit(5)
 if not omit_v13: skill['revision']=skill.get('revision',1)+1
 p.write_text(json.dumps(d))
 print(f'Skill file deleted: {file_id}')
 sys.exit(0)
elif a[:2] == ['skill','get']:
 skill=next(x for x in d['skills'] if x['id']==a[2])
 snap=copy.deepcopy(skill)
 if '--with-content' not in a:
  snap.pop('content', None)
  snap['files']=[{k:v for k,v in f.items() if k!='content'} for f in snap.get('files',[])]
 out=snap
 bump_after_get=os.getenv('CONCURRENT_BUMP_AFTER_GET')
 marker=os.getenv('CONCURRENT_BUMP_MARKER')
 if bump_after_get and marker and skill['name']==bump_after_get and not pathlib.Path(marker).exists():
  pathlib.Path(marker).write_text('1')
  skill['revision']=skill.get('revision',1)+1
  skill['description']='concurrent remote edit'
  skill['content']='---\nname: '+skill['name']+'\ndescription: concurrent remote edit\n---\n# Concurrent edit\n'
  p.write_text(json.dumps(d))
elif a[:2] == ['agent','create']:
 if is_legacy and any(f in a for f in ('--permission-mode','--public-to-workspace','--model','--thinking-level','--max-concurrent-tasks')): sys.exit(5)
 pm=val('--permission-mode') if '--permission-mode' in a else 'private'
 if pm not in ('private','public_to'): sys.exit(5)
 ptw='--public-to-workspace' in a
 if ptw and ('--permission-mode' not in a or pm != 'public_to'): sys.exit(5)
 base={'name':val('--name'),'runtime_id':val('--runtime-id'),'description':val('--description'),'instructions':val('--instructions'),'skills':[]}
 if not omit_v13:
  base['permission_mode']=pm
  base['invocation_targets']=[{'target_type':'workspace'}] if ptw else []
  base['max_concurrent_tasks']=6
 if '--model' in a:
  m=val('--model')
  if not m or any(c.isspace() for c in m): sys.exit(5)
  if not omit_v13: base['model']=m
 if '--thinking-level' in a:
  tl=val('--thinking-level')
  if tl and not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', tl): sys.exit(5)
  if tl and not omit_v13: base['thinking_level']=tl
 if '--max-concurrent-tasks' in a:
  mct=int(val('--max-concurrent-tasks'))
  if not 1<=mct<=50: sys.exit(5)
  if not omit_v13: base['max_concurrent_tasks']=mct
 out=created('agent',base)
elif a[:2] == ['agent','get']: out=next(x for x in d['agents'] if x['id']==a[2])
elif a[:2] == ['agent','update']:
 if is_legacy and any(f in a for f in ('--permission-mode','--public-to-workspace','--model','--thinking-level','--max-concurrent-tasks')): sys.exit(5)
 out=next(x for x in d['agents'] if x['id']==a[2])
 for flag,key in [('--name','name'),('--runtime-id','runtime_id'),('--description','description'),('--instructions','instructions')]:
  if flag in a: out[key]=val(flag)
 if '--model' in a:
  m=val('--model')
  if m and any(c.isspace() for c in m): sys.exit(5)
  if not omit_v13:
   if m=='': out.pop('model',None)
   else: out['model']=m
 if '--thinking-level' in a:
  tl=val('--thinking-level')
  if tl and not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,63}', tl): sys.exit(5)
  if not omit_v13:
   if tl=='': out.pop('thinking_level',None)
   else: out['thinking_level']=tl
 if '--max-concurrent-tasks' in a:
  mct=int(val('--max-concurrent-tasks'))
  if not 1<=mct<=50: sys.exit(5)
  if not omit_v13: out['max_concurrent_tasks']=mct
 if '--permission-mode' in a or '--public-to-workspace' in a:
  if '--permission-mode' not in a: sys.exit(5)
  pm=val('--permission-mode')
  if pm not in ('private','public_to'): sys.exit(5)
  ptw='--public-to-workspace' in a
  if ptw and pm != 'public_to': sys.exit(5)
  if not omit_v13:
   out['permission_mode']=pm
   out['invocation_targets']=[{'target_type':'workspace'}] if ptw else ([] if pm=='private' else out.get('invocation_targets',[]))
elif a[:3] == ['agent','skills','add']:
 out=next(x for x in d['agents'] if x['id']==a[3]); out['skills']=list(dict.fromkeys(out['skills']+val('--skill-ids').split(',')))
elif a[:3] == ['agent','skills','set']:
 out=next(x for x in d['agents'] if x['id']==a[3]); out['skills']=val('--skill-ids').split(',')
elif a[:3] == ['agent','skills','list']:
 out=[{'id':x} for x in next(x for x in d['agents'] if x['id']==a[3])['skills']]
elif a[:2] == ['squad','create']:
 if '--handoff-mode' in a: sys.exit(5)
 base={'name':val('--name'),'leader_id':val('--leader'),'members':[]}
 if not omit_v13: base['handoff_mode']='leader'
 out=created('squad',base)
elif a[:2] == ['squad','update']:
 if is_legacy and '--handoff-mode' in a: sys.exit(5)
 out=next(x for x in d['squads'] if x['id']==a[2])
 for flag,key in [('--name','name'),('--leader','leader_id'),('--instructions','instructions')]:
  if flag in a: out[key]=val(flag)
 if '--handoff-mode' in a:
  hm=val('--handoff-mode')
  if hm not in ('leader','direct'): sys.exit(5)
  if not omit_v13: out['handoff_mode']=hm
elif a[:3] == ['squad','member','add']:
 out=next(x for x in d['squads'] if x['id']==a[3]); out['members'].append({'member_id':val('--member-id'),'member_type':'agent','role':val('--role')})
elif a[:3] == ['squad','member','remove']:
 out=next(x for x in d['squads'] if x['id']==a[3]); out['members']=[m for m in out['members'] if not (m['member_id']==val('--member-id') and m['member_type']==val('--type'))]
elif a[:3] == ['squad','member','set-role']:
 out=next(x for x in d['squads'] if x['id']==a[3]); next(m for m in out['members'] if m['member_id']==val('--member-id') and m['member_type']==val('--member-type'))['role']=val('--role')
elif a[:3] == ['squad','member','list']: out=next(x for x in d['squads'] if x['id']==a[3])['members']
elif a[:2] == ['squad','get']: out=next(x for x in d['squads'] if x['id']==a[2])
else: sys.exit(6)
if os.getenv('MALFORMED_LIST') and a[:2] == ['skill','list']: out={'next_cursor':'next','skills':out}
if not write and os.getenv('FAKE_READ_LOG'):
 rp=pathlib.Path(os.environ['FAKE_READ_LOG'])
 rl=json.loads(rp.read_text()) if rp.exists() else {'reads':0,'read_calls':{},'read_fail_count':0}
 rl['reads']+=1
 key=' '.join(a[:3] if a[:3]==['agent','skills','list'] else a[:2])
 rl['read_calls'][key]=rl['read_calls'].get(key,0)+1
 fail_cmd=os.getenv('FAIL_READ_CMD')
 if fail_cmd and key==fail_cmd and rl['read_fail_count']<int(os.getenv('FAIL_READ_TIMES','0')):
  rl['read_fail_count']+=1; rp.write_text(json.dumps(rl)); sys.exit(2)
 rp.write_text(json.dumps(rl))
if os.getenv('TAMPER_SKILL') and a[:2] == ['skill','get']: out={**out,'content':'wrong'}
if os.getenv('TAMPER_AGENT') and a[:2] == ['agent','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')): out={**out,'description':'wrong'}
if os.getenv('TAMPER_PERMISSION') and a[:2] == ['agent','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')):
 tp=os.getenv('TAMPER_PERMISSION')
 out={**out,'permission_mode':'private','invocation_targets':[]} if tp=='private' else {**out,'permission_mode':'public_to','invocation_targets':[{'target_type':'member','target_id':'user-1'}]}
if os.getenv('TAMPER_MODEL') and a[:2] == ['agent','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')): out={**out,'model':os.getenv('TAMPER_MODEL')}
if os.getenv('TAMPER_THINKING') and a[:2] == ['agent','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')): out={**out,'thinking_level':os.getenv('TAMPER_THINKING')}
if os.getenv('TAMPER_MAX_TASKS') and a[:2] == ['agent','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')): out={**out,'max_concurrent_tasks':int(os.getenv('TAMPER_MAX_TASKS'))}
if os.getenv('TAMPER_RUNTIME_CONCURRENCY') and a[:2] == ['runtime','list'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')):
 trc=os.getenv('TAMPER_RUNTIME_CONCURRENCY')
 out=[{k:v for k,v in r.items() if k!='max_concurrent_tasks'} if trc=='omit' else {**r,'max_concurrent_tasks':int(trc)} for r in out]
if os.getenv('TAMPER_SQUAD') and a[:2] == ['squad','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')): out={**out,'leader_id':'wrong'}
if os.getenv('TAMPER_HANDOFF') and a[:2] == ['squad','get'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')): out={**out,'handoff_mode':os.getenv('TAMPER_HANDOFF')}
if os.getenv('TAMPER_HUMAN') and a[:3] == ['squad','member','list'] and d['writes'] > int(os.getenv('TAMPER_AFTER', '0')):
 if os.getenv('TAMPER_HUMAN') == 'remove': out=[m for m in out if m['member_type'] != 'member']
 else: out=[{**m,'role':'changed'} if m['member_type'] == 'member' else m for m in out]
p.write_text(json.dumps(d))
print(json.dumps(out))
'''


class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        fake = self.folder / 'multica'
        fake.write_text(FAKE, encoding='utf-8')
        fake.chmod(0o755)
        self.db = self.folder / 'db.json'
        self.env = {**os.environ, 'PATH': str(self.folder) + os.pathsep + os.environ['PATH'], 'FAKE_DB': str(self.db)}

    def run_installer(self, *args, **env):
        return subprocess.run([sys.executable, '-B', str(SCRIPT), '--workspace-id', 'workspace-1', '--runtime-id', 'runtime-1', *args], cwd=ROOT, env={**self.env, **env}, text=True, capture_output=True)

    def state(self):
        return json.loads(self.db.read_text())

    def test_preview_is_read_only(self):
        result = self.run_installer()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Preview only', result.stdout)
        self.assertIn('Agents: Lead, Scout, Paper Reviewer, Analyst, Systems Engineer, Software Engineer, Test & Code Review Engineer, Verifier, Product Manager, Advisor', result.stdout)
        self.assertIn('Product Manager (optional dispatch)', result.stdout)
        self.assertEqual(self.state()['writes'], 0)

    def test_install_and_readback(self):
        result = self.run_installer('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('read-back passed', result.stdout)
        db = self.state()
        self.assertEqual((len(db['skills']), len(db['agents']), len(db['squads'])), (len(SKILLS), 10, 1))
        self.assertEqual([agent['name'] for agent in db['agents']], ['Lead', 'Scout', 'Paper Reviewer', 'Analyst', 'Systems Engineer', 'Software Engineer', 'Test & Code Review Engineer', 'Verifier', 'Product Manager', 'Advisor'])
        self.assertEqual(len(db['squads'][0]['members']), 9)
        planner_id = next(s['id'] for s in db['skills'] if s['name'] == 'plan-work')
        self.assertEqual([a['name'] for a in db['agents'] if planner_id in a['skills']], ['Lead', 'Advisor'])
        memory_id, = [s['id'] for s in db['skills'] if s['name'] == 'team-memory']
        for agent in db['agents']:
            self.assertEqual(agent['skills'].count(memory_id), 1, agent['name'])
        self.assertTrue(all(s['content'] for s in db['skills']))

    def test_second_squad_reuses_pool_and_preserves_additional_bindings(self):
        first = self.run_installer('--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        initial = self.state()
        engineer = next(a for a in initial['agents'] if a['name'] == 'Software Engineer')
        engineer['skills'].append('custom-method')
        self.db.write_text(json.dumps(initial))
        preview = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(self.state(), initial)
        result = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        final = self.state()
        self.assertEqual(final['agents'], initial['agents'])
        self.assertEqual(final['skills'], initial['skills'])
        self.assertEqual(len(final['squads']), 2)
        squad = final['squads'][1]
        self.assertEqual(squad['name'], 'Software Delivery Squad')
        ids = {a['name']: a['id'] for a in final['agents']}
        self.assertEqual(squad['leader_id'], ids['Lead'])
        self.assertEqual({m['member_id'] for m in squad['members']}, {ids['Software Engineer'], ids['Test & Code Review Engineer'], ids['Systems Engineer'], ids['Verifier'], ids['Product Manager']})
        self.assertEqual(squad['instructions'], (ROOT / 'build/multica/squads/software-delivery.md').read_text())

    def test_selected_squad_profiles_use_correct_members(self):
        expected = {
            'open-research': {'Scout', 'Paper Reviewer', 'Analyst', 'Verifier'},
            'analytics-engineering': {'Analyst', 'Software Engineer', 'Test & Code Review Engineer', 'Verifier', 'Systems Engineer'},
            'engineering-design': {'Product Manager', 'Systems Engineer', 'Verifier', 'Software Engineer', 'Test & Code Review Engineer', 'Advisor'},
            'rsi-loop': {'Scout', 'Paper Reviewer', 'Analyst', 'Systems Engineer', 'Software Engineer', 'Test & Code Review Engineer', 'Verifier', 'Product Manager', 'Advisor'},
        }
        first = self.run_installer('--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        for profile, names in expected.items():
            with self.subTest(profile=profile):
                result = self.run_installer('--squad-profile', profile, '--reuse-existing', '--apply')
                self.assertEqual(result.returncode, 0, result.stderr)
                db = self.state()
                ids = {a['name']: a['id'] for a in db['agents']}
                squad = db['squads'][-1]
                self.assertEqual({m['member_id'] for m in squad['members']}, {ids[n] for n in names})
                self.assertEqual(squad['instructions'], (ROOT / f'build/multica/squads/{profile}.md').read_text())
                self.assertEqual((len(db['agents']), len(db['skills'])), (10, len(SKILLS)))
                if profile == 'engineering-design':
                    self.assertEqual(squad['name'], 'Engineering Design Squad')
                    self.assertIn('Product Manager (optional dispatch)', result.stdout)
                    self.assertIn('Advisor (optional dispatch)', result.stdout)
                elif profile == 'rsi-loop':
                    self.assertEqual(squad['name'], 'RSI Iteration Squad')
                    self.assertIn('Scout (optional dispatch)', result.stdout)
                    self.assertIn('Paper Reviewer (optional dispatch)', result.stdout)
                    self.assertIn('Advisor (optional dispatch)', result.stdout)

    def test_incompatible_reused_objects_stop_before_writes(self):
        first = self.run_installer('--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        baseline = self.state()
        for defect in ('prompt', 'runtime', 'skill-content', 'binding', 'ambiguous-agent', 'ambiguous-skill'):
            with self.subTest(defect=defect):
                db = json.loads(json.dumps(baseline))
                if defect == 'prompt':
                    db['agents'][0]['instructions'] = 'previous shared vocabulary and loop'
                elif defect == 'runtime':
                    db['agents'][0]['runtime_id'] = 'other-runtime'
                elif defect == 'skill-content':
                    db['skills'][0]['content'] = 'customized skill'
                elif defect == 'binding':
                    db['agents'][0]['skills'] = []
                elif defect == 'ambiguous-agent':
                    db['agents'].append({**db['agents'][0], 'id': 'duplicate-agent'})
                else:
                    db['skills'].append({**db['skills'][0], 'id': 'duplicate-skill'})
                self.db.write_text(json.dumps(db))
                result = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--apply')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.state(), db)

    def test_reuse_still_rejects_existing_target_squad(self):
        first = self.run_installer('--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        before = self.state()
        result = self.run_installer('--reuse-existing', '--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('squad: Engineering Practice Squad', result.stderr)
        self.assertEqual(self.state(), before)

    def test_reuse_and_overwrite_cannot_be_combined(self):
        result = self.run_installer('--reuse-existing', '--overwrite-skills', '--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('cannot be combined', result.stderr)
        self.assertFalse(self.db.exists())

    def stale_installation(self):
        result = self.run_installer('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        db = self.state()
        for agent in db['agents']:
            agent.update(instructions='old prompt', description='old description', runtime_id='old-runtime', skills=['custom-skill'])
        for skill in db['skills']:
            skill['content'] = 'old skill'
        squad = db['squads'][0]
        squad['instructions'] = 'old squad policy'
        squad['leader_id'] = 'old-leader'
        squad['members'] = [
            {'member_id': db['agents'][1]['id'], 'member_type': 'agent', 'role': 'old role'},
            {'member_id': 'extra-agent', 'member_type': 'agent', 'role': 'old role'},
            {'member_id': 'human-1', 'member_type': 'member', 'role': 'observer'},
        ]
        self.db.write_text(json.dumps(db))
        return db

    def test_update_existing_preview_and_apply_reconcile_in_place(self):
        before = self.stale_installation()
        preview = self.run_installer('--update-existing')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('preview', preview.stdout.lower())
        self.assertEqual(self.state(), before)

        result = self.run_installer('--update-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('read-back passed', result.stdout)
        after = self.state()
        for kind in ('skills', 'agents', 'squads'):
            self.assertEqual([x['id'] for x in after[kind]], [x['id'] for x in before[kind]])
        skills = {s['name']: s['id'] for s in after['skills']}
        from catalog import SPECS
        desired = {label: set(methods) for label, methods, _ in SPECS.values()}
        for agent in after['agents']:
            self.assertEqual(agent['runtime_id'], 'runtime-1')
            self.assertNotEqual(agent['instructions'], 'old prompt')
            self.assertNotEqual(agent['description'], 'old description')
            self.assertEqual(set(agent['skills']), {skills[name] for name in desired[agent['name']]})
        self.assertTrue(all(skill['content'] != 'old skill' for skill in after['skills']))
        ids = {a['name']: a['id'] for a in after['agents']}
        squad = after['squads'][0]
        self.assertEqual(squad['leader_id'], ids['Lead'])
        self.assertEqual(squad['instructions'], (ROOT / 'build/multica/squads/research-engineering.md').read_text())
        members = squad['members']
        self.assertEqual({m['member_id'] for m in members if m['member_type'] == 'agent'},
                         {ids[name] for name in ('Scout', 'Paper Reviewer', 'Analyst', 'Systems Engineer', 'Software Engineer', 'Test & Code Review Engineer', 'Verifier', 'Product Manager', 'Advisor')})
        self.assertNotEqual(next(m['role'] for m in members if m['member_id'] == ids['Scout']), 'old role')
        self.assertIn({'member_id': 'human-1', 'member_type': 'member', 'role': 'observer'}, members)

    def test_update_handles_partial_install_and_can_run_again(self):
        before = self.stale_installation()
        before['skills'] = [before['skills'][0]]
        before['agents'] = [before['agents'][0]]
        before['squads'] = []
        self.db.write_text(json.dumps(before))
        result = self.run_installer('--update-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        first = self.state()
        self.assertEqual((len(first['skills']), len(first['agents']), len(first['squads'])), (len(SKILLS), 10, 1))
        self.assertEqual(first['skills'][0]['id'], before['skills'][0]['id'])
        self.assertEqual(first['agents'][0]['id'], before['agents'][0]['id'])
        result = self.run_installer('--update-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        second = self.state()
        for kind in ('skills', 'agents', 'squads'):
            self.assertEqual(first[kind], second[kind])

    def test_update_expands_partial_pool_without_replacing_existing_ids(self):
        result = self.run_installer('--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        current = self.state()
        legacy = json.loads(json.dumps(current))
        pm_id = next(a['id'] for a in legacy['agents'] if a['name'] == 'Product Manager')
        new_skill_ids = {s['id'] for s in legacy['skills'] if s['name'] in ('explain-work', 'design-solution', 'team-memory')}
        legacy['agents'] = [a for a in legacy['agents'] if a['id'] != pm_id]
        legacy['skills'] = [s for s in legacy['skills'] if s['id'] not in new_skill_ids]
        for agent in legacy['agents']:
            agent['skills'] = [skill_id for skill_id in agent['skills'] if skill_id not in new_skill_ids]
        legacy['squads'][0]['members'] = [m for m in legacy['squads'][0]['members'] if m['member_id'] != pm_id]
        self.assertEqual((len(legacy['agents']), len(legacy['skills'])), (9, len(SKILLS) - 3))

        # Reuse cannot silently change an older prompt or add its new bindings.
        for defect in ('old-prompt', 'missing-new-bindings'):
            with self.subTest(defect=defect):
                before = json.loads(json.dumps(legacy))
                if defect == 'old-prompt':
                    next(a for a in before['agents'] if a['name'] == 'Software Engineer')['instructions'] = 'old engineer prompt'
                self.db.write_text(json.dumps(before))
                result = self.run_installer('--squad-profile', 'engineering-design', '--reuse-existing', '--apply')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.state(), before)

        self.db.write_text(json.dumps(legacy))
        preview = self.run_installer('--update-existing')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertEqual(self.state(), legacy)
        result = self.run_installer('--update-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        after = self.state()
        self.assertEqual((len(after['agents']), len(after['skills']), len(after['squads'])), (10, len(SKILLS), 1))
        for kind in ('agents', 'skills', 'squads'):
            old_ids = {item['name']: item['id'] for item in legacy[kind]}
            new_ids = {item['name']: item['id'] for item in after[kind]}
            self.assertTrue(all(new_ids[name] == object_id for name, object_id in old_ids.items()))
        skills = {s['name']: s['id'] for s in after['skills']}
        agents = {a['name']: a for a in after['agents']}
        self.assertEqual(set(agents['Product Manager']['skills']), {
            skills['frame-problem'], skills['explain-work'], skills['multica-collab'], skills['team-memory'],
        })
        for agent in after['agents']:
            self.assertEqual(agent['skills'].count(skills['team-memory']), 1, agent['name'])
        for role in ('Systems Engineer', 'Verifier'):
            self.assertIn(skills['design-solution'], agents[role]['skills'])
        self.assertIn(agents['Product Manager']['id'], {m['member_id'] for m in after['squads'][0]['members']})

    def test_update_preserves_existing_lead_membership(self):
        before = self.stale_installation()
        lead_id = before['agents'][0]['id']
        lead_member = {'member_id': lead_id, 'member_type': 'agent', 'role': 'existing lead role'}
        before['squads'][0]['members'].append(lead_member)
        self.db.write_text(json.dumps(before))
        result = self.run_installer('--update-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        members = self.state()['squads'][0]['members']
        self.assertEqual([m for m in members if m['member_id'] == lead_id], [lead_member])

    def test_update_detects_human_member_changes_during_readback(self):
        before = self.stale_installation()
        for change in ('remove', 'role'):
            with self.subTest(change=change):
                self.db.write_text(json.dumps(before))
                result = self.run_installer('--update-existing', '--apply',
                                            TAMPER_AFTER=str(before['writes']), TAMPER_HUMAN=change)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('read-back passed', result.stdout)

    def test_update_preflight_rejects_ambiguous_or_archived_targets(self):
        before = self.stale_installation()
        for defect in ('agent', 'skill', 'squad', 'archived-agent'):
            with self.subTest(defect=defect):
                db = json.loads(json.dumps(before))
                if defect == 'archived-agent':
                    db['agents'][0]['archived'] = True
                else:
                    collection = db[defect + 's']
                    collection.append({**collection[0], 'id': 'duplicate'})
                self.db.write_text(json.dumps(db))
                result = self.run_installer('--update-existing', '--apply')
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.state(), db)

    def test_update_fails_on_bad_agent_or_squad_readback(self):
        before = self.stale_installation()
        for tamper in ('TAMPER_AGENT', 'TAMPER_SQUAD'):
            with self.subTest(tamper=tamper):
                self.db.write_text(json.dumps(before))
                result = self.run_installer('--update-existing', '--apply',
                                            TAMPER_AFTER=str(before['writes']), **{tamper: '1'})
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('read-back passed', result.stdout)

    def test_update_failed_write_stops_without_retry(self):
        before = self.stale_installation()
        result = self.run_installer('--update-existing', '--apply', FAIL_AT=str(before['writes'] + 2))
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.state()['writes'], before['writes'] + 2)
        self.assertNotIn('read-back passed', result.stdout)

    def test_existing_names_abort_before_writes(self):
        self.db.write_text(json.dumps({'skills':[{'id':'existing','name':'review-paper'}], 'agents':[], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('skill: review-paper', result.stderr)
        self.assertEqual(self.state()['writes'], 0)

    def test_overwrite_preview_is_read_only(self):
        existing = {'id': 'existing', 'name': 'review-paper', 'content': 'old', 'files': []}
        self.db.write_text(json.dumps({'skills':[existing], 'agents':[], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--overwrite-skills')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('overwrite', result.stdout.lower())
        self.assertIn('review-paper', result.stdout)
        self.assertEqual(self.state()['skills'], [existing])
        self.assertEqual(self.state()['writes'], 0)

    def test_overwrite_existing_skill_and_create_missing_skills(self):
        existing = {'id': 'existing', 'name': 'review-paper', 'revision': 1, 'content': 'old', 'files': [{'id': 'file-99', 'path': 'obsolete.txt', 'content': 'old'}]}
        self.db.write_text(json.dumps({'skills':[existing], 'agents':[], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--overwrite-skills', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('read-back passed', result.stdout)
        db = self.state()
        self.assertEqual((len(db['skills']), len(db['agents']), len(db['squads'])), (len(SKILLS), 10, 1))
        skill = next(x for x in db['skills'] if x['name'] == 'review-paper')
        self.assertEqual(skill['id'], 'existing')
        self.assertNotEqual(skill['content'], 'old')
        self.assertNotIn('obsolete.txt', [f['path'] for f in skill['files']])
        reviewer = next(x for x in db['agents'] if x['name'] == 'Paper Reviewer')
        self.assertIn('existing', reviewer['skills'])

    def test_ambiguous_skill_names_abort_before_overwrite(self):
        self.db.write_text(json.dumps({'skills':[{'id':'one','name':'review-paper'}, {'id':'two','name':'REVIEW-PAPER'}], 'agents':[], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--overwrite-skills', '--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.state()['writes'], 0)

    def test_agent_collision_aborts_before_skill_overwrite(self):
        self.db.write_text(json.dumps({'skills':[{'id':'existing','name':'review-paper','content':'old','files':[]}], 'agents':[{'id':'agent','name':'Software Engineer'}], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--overwrite-skills', '--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('agent: Software Engineer', result.stderr)
        self.assertEqual(self.state()['writes'], 0)
        self.assertEqual(self.state()['skills'][0]['content'], 'old')

    def test_failed_overwrite_readback_stops_before_creating_agents(self):
        self.db.write_text(json.dumps({'skills':[{'id':'existing','name':'frame-problem','content':'old','files':[]}], 'agents':[], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--overwrite-skills', '--apply', TAMPER_SKILL='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('contents differ', result.stderr)
        self.assertEqual(len(self.state()['skills']), 1)
        self.assertEqual(len(self.state()['agents']), 0)

    def test_partial_failure_never_retries_or_overwrites(self):
        result = self.run_installer('--apply', FAIL_AT='3')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.state()['skills']), 1)
        again = self.run_installer('--apply')
        self.assertNotEqual(again.returncode, 0)
        self.assertEqual(len(self.state()['skills']), 1)
        self.assertEqual(self.state()['writes'], 3)

    def test_agent_name_collision_aborts_even_with_custom_squad_name(self):
        self.db.write_text(json.dumps({'skills':[], 'agents':[{'id':'existing','name':'Software Engineer'}], 'squads':[], 'runtimes':[{'id':'runtime-1','name':'Local'}], 'writes':0}))
        result = self.run_installer('--apply', '--squad-name', 'Another Squad')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('agent: Software Engineer', result.stderr)
        self.assertEqual(self.state()['writes'], 0)

    def test_all_profiles_share_pool_and_repeat_update_has_no_writes(self):
        first = self.run_installer('--squad-profile', 'all', '--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        before = self.state()
        self.assertEqual((len(before['agents']), len(before['skills']), len(before['squads'])), (10, len(SKILLS), 6))
        again = self.run_installer('--squad-profile', 'all', '--update-existing', '--apply')
        self.assertEqual(again.returncode, 0, again.stderr)
        self.assertEqual(self.state(), before)

    def test_legacy_engineer_identity_is_not_repurposed(self):
        legacy = {'id': 'legacy-engineer', 'name': 'Engineer', 'instructions': 'old', 'skills': [], 'runtime_id': 'runtime-1'}
        self.db.write_text(json.dumps({'skills': [], 'agents': [legacy], 'squads': [],
                                      'runtimes': [{'id': 'runtime-1'}], 'writes': 0}))
        result = self.run_installer('--update-existing', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(next(a for a in self.state()['agents'] if a['id'] == 'legacy-engineer'), legacy)
        self.assertEqual(len(self.state()['agents']), 11)

    def test_runtime_must_exist(self):
        self.db.write_text(json.dumps({'skills':[], 'agents':[], 'squads':[], 'runtimes':[], 'writes':0}))
        result = self.run_installer('--apply')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.state()['writes'], 0)

    def test_paginated_preflight_fails_closed(self):
        result = self.run_installer('--apply', MALFORMED_LIST='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('paginated', result.stderr)
        self.assertEqual(self.state()['writes'], 0)

    def test_incorrect_import_content_stops_install(self):
        result = self.run_installer('--apply', TAMPER_SKILL='1')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('contents differ', result.stderr)
        self.assertEqual(len(self.state()['skills']), 1)
        self.assertEqual(len(self.state()['agents']), 0)

    def test_runtime_map_cli_assigns_per_role_runtimes_and_rejects_invalid(self):
        self.db.write_text(json.dumps({
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-1', 'name': 'Local'}, {'id': 'runtime-2', 'name': 'Codex'}],
            'writes': 0,
        }))
        preview = self.run_installer('--runtime-map', 'software-engineer=runtime-2', '--runtime-map', 'systems-engineer=runtime-2')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('Runtime overrides: Systems Engineer=runtime-2, Software Engineer=runtime-2', preview.stdout)
        self.assertEqual(self.state()['writes'], 0)

        for bad_args in (
            ('--runtime-map', 'unknown-role=runtime-2'),
            ('--runtime-map', 'noequals'),
            ('--runtime-map', 'lead='),
            ('--runtime-map', 'lead=runtime-1', '--runtime-map', 'lead=runtime-2'),
            ('--runtime-map', 'lead=missing-runtime'),
        ):
            with self.subTest(bad_args=bad_args):
                bad = self.run_installer(*bad_args, '--apply')
                self.assertNotEqual(bad.returncode, 0)
                self.assertEqual(self.state()['writes'], 0)

        result = self.run_installer('--runtime-map', 'software-engineer=runtime-2', '--runtime-map', 'systems-engineer=runtime-2', '--apply')
        self.assertEqual(result.returncode, 0, result.stderr)
        by_name = {a['name']: a['runtime_id'] for a in self.state()['agents']}
        self.assertEqual(by_name['Software Engineer'], 'runtime-2')
        self.assertEqual(by_name['Systems Engineer'], 'runtime-2')
        self.assertEqual(by_name['Lead'], 'runtime-1')

    def test_preserve_existing_runtimes_keeps_heterogeneous_runtimes_on_update(self):
        self.db.write_text(json.dumps({
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-1'}, {'id': 'runtime-2'}, {'id': 'runtime-3'}],
            'writes': 0,
        }))
        first = self.run_installer('--runtime-map', 'software-engineer=runtime-2', '--runtime-map', 'systems-engineer=runtime-2', '--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        # Drop Scout to verify newly created missing agents still use --runtime-id.
        db = self.state()
        db['agents'] = [a for a in db['agents'] if a['name'] != 'Scout']
        db['squads'][0]['members'] = [m for m in db['squads'][0]['members'] if m['member_id'] != 'agent-2']
        self.db.write_text(json.dumps(db))

        no_mode = self.run_installer('--preserve-existing-runtimes')
        self.assertNotEqual(no_mode.returncode, 0)
        self.assertIn('requires --update-existing or --reuse-existing', no_mode.stderr)

        refreshed = self.run_installer(
            '--update-existing', '--preserve-existing-runtimes',
            '--runtime-map', 'systems-engineer=runtime-3', '--apply',
        )
        self.assertEqual(refreshed.returncode, 0, refreshed.stderr)
        by_name = {a['name']: a['runtime_id'] for a in self.state()['agents']}
        self.assertEqual(by_name['Lead'], 'runtime-1')
        self.assertEqual(by_name['Scout'], 'runtime-1')
        self.assertEqual(by_name['Software Engineer'], 'runtime-2')
        self.assertEqual(by_name['Systems Engineer'], 'runtime-3')

        # Unknown live runtime fails closed before any writes unless explicitly overridden.
        broken = self.state()
        next(a for a in broken['agents'] if a['name'] == 'Verifier')['runtime_id'] = 'retired-runtime'
        self.db.write_text(json.dumps(broken))
        writes_before = broken['writes']
        fail_preserve = self.run_installer('--update-existing', '--preserve-existing-runtimes', '--apply')
        self.assertNotEqual(fail_preserve.returncode, 0)
        self.assertIn('Cannot preserve unknown or missing runtime ID for Verifier', fail_preserve.stderr)
        self.assertEqual(self.state()['writes'], writes_before)

    def test_read_only_transient_failure_retries_while_write_never_retries(self):
        first = self.run_installer('--apply')
        self.assertEqual(first.returncode, 0, first.stderr)
        read_log = self.folder / 'read-retry.json'
        ok = self.run_installer(
            '--update-existing', '--apply',
            FAKE_READ_LOG=str(read_log), FAIL_READ_CMD='agent skills list', FAIL_READ_TIMES='2',
        )
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual(json.loads(read_log.read_text())['read_fail_count'], 2)

        read_log_exhausted = self.folder / 'read-exhausted.json'
        fail_reads = self.run_installer(
            '--update-existing', '--apply',
            FAKE_READ_LOG=str(read_log_exhausted), FAIL_READ_CMD='agent skills list', FAIL_READ_TIMES='3',
        )
        self.assertNotEqual(fail_reads.returncode, 0)
        self.assertEqual(json.loads(read_log_exhausted.read_text())['read_fail_count'], 3)

    def test_all_profiles_uses_single_shared_pool_pass(self):
        read_log = self.folder / 'all-reads.json'
        result = self.run_installer('--squad-profile', 'all', '--apply', FAKE_READ_LOG=str(read_log))
        self.assertEqual(result.returncode, 0, result.stderr)
        db = self.state()
        self.assertEqual((len(db['agents']), len(db['skills']), len(db['squads'])), (10, len(SKILLS), 6))
        calls = json.loads(read_log.read_text())['read_calls']
        self.assertEqual(calls.get('skill list', 0), 1)
        self.assertEqual(calls.get('agent list', 0), 1)
        self.assertEqual(calls.get('skill get', 0), len(SKILLS))
        self.assertEqual(calls.get('agent get', 0), 10)

    def test_handoff_mode_pinned_on_create_reconciled_on_update_and_enforced_on_reuse_and_readback(self):
        preview = self.run_installer()
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('Squad handoff mode: leader', preview.stdout)

        created = self.run_installer('--apply')
        self.assertEqual(created.returncode, 0, created.stderr)
        db = self.state()
        self.assertEqual(db['squads'][0]['handoff_mode'], 'leader')
        self.assertTrue(all(a['permission_mode'] == 'private' and a['invocation_targets'] == [] for a in db['agents']))

        # Drift to 'direct' is rejected on --reuse-existing before writes, even when adding a second squad.
        drifted = json.loads(json.dumps(db))
        drifted['squads'][0]['handoff_mode'] = 'direct'
        # Unrelated custom squads may use direct mode without blocking managed squads.
        drifted['squads'].append({'id': 'custom-squad', 'name': 'Unrelated Team Squad', 'leader_id': 'agent-1', 'members': [], 'handoff_mode': 'direct'})
        self.db.write_text(json.dumps(drifted))
        reuse_fail = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--apply')
        self.assertNotEqual(reuse_fail.returncode, 0)
        self.assertIn('handoff_mode', reuse_fail.stderr)
        self.assertEqual(self.state(), drifted)

        # --update-existing reconciles 'direct' drift back to 'leader' even when instructions/leader/members match.
        upd_preview = self.run_installer('--update-existing')
        self.assertEqual(upd_preview.returncode, 0, upd_preview.stderr)
        self.assertIn('handoff mode (leader)', upd_preview.stdout)
        self.assertEqual(self.state(), drifted)

        reconciled = self.run_installer('--update-existing', '--apply')
        self.assertEqual(reconciled.returncode, 0, reconciled.stderr)
        after = self.state()
        self.assertEqual(after['squads'][0]['handoff_mode'], 'leader')
        self.assertEqual(after['squads'][1]['handoff_mode'], 'direct')
        self.assertEqual(after['writes'], drifted['writes'] + 1)

        # Now --reuse-existing succeeds (ignoring the unrelated custom squad's direct mode).
        reuse_ok = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--apply')
        self.assertEqual(reuse_ok.returncode, 0, reuse_ok.stderr)
        self.assertEqual(self.state()['squads'][-1]['handoff_mode'], 'leader')

        # Read-back tamper fails closed if server returns 'direct'.
        before_tamper = self.state()
        tampered = self.run_installer('--update-existing', '--apply', TAMPER_AFTER='0', TAMPER_HANDOFF='direct')
        self.assertNotEqual(tampered.returncode, 0)
        self.assertIn('handoff_mode', tampered.stderr)
        self.assertNotIn('read-back passed', tampered.stdout)
        self.assertGreaterEqual(self.state()['writes'], before_tamper['writes'])

    def test_public_to_workspace_preview_create_update_reuse_and_readback(self):
        # Private-by-default install first.
        private_install = self.run_installer('--apply')
        self.assertEqual(private_install.returncode, 0, private_install.stderr)
        private_db = self.state()
        self.assertTrue(all(a['permission_mode'] == 'private' for a in private_db['agents']))

        # Reusing private agents with --public-to-workspace fails closed before writes.
        reuse_private = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--public-to-workspace', '--apply')
        self.assertNotEqual(reuse_private.returncode, 0)
        self.assertIn('workspace invocation permissions', reuse_private.stderr)
        self.assertEqual(self.state(), private_db)

        # Preview with --update-existing --public-to-workspace is read-only and reports permission update.
        preview = self.run_installer('--update-existing', '--public-to-workspace')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('Agent permissions: public_to (--public-to-workspace)', preview.stdout)
        self.assertIn('workspace invocation permissions (--public-to-workspace)', preview.stdout)
        self.assertEqual(self.state(), private_db)

        # Apply upgrades existing private agents to public_to + workspace target, and repeat run is idempotent.
        upgraded = self.run_installer('--update-existing', '--public-to-workspace', '--apply')
        self.assertEqual(upgraded.returncode, 0, upgraded.stderr)
        shared_db = self.state()
        for agent in shared_db['agents']:
            self.assertEqual(agent['permission_mode'], 'public_to')
            self.assertEqual(agent['invocation_targets'], [{'target_type': 'workspace'}])
        repeat = self.run_installer('--update-existing', '--public-to-workspace', '--apply')
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertEqual(self.state(), shared_db)

        # Reusing workspace-shared agents with --public-to-workspace now succeeds.
        reuse_shared = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--public-to-workspace', '--apply')
        self.assertEqual(reuse_shared.returncode, 0, reuse_shared.stderr)

        # Fresh install with --public-to-workspace creates shared agents directly, and rejects tampered read-back.
        self.db.unlink()
        fresh_preview = self.run_installer('--public-to-workspace')
        self.assertEqual(fresh_preview.returncode, 0, fresh_preview.stderr)
        self.assertIn('Agent permissions: public_to (--public-to-workspace)', fresh_preview.stdout)
        fresh = self.run_installer('--public-to-workspace', '--apply')
        self.assertEqual(fresh.returncode, 0, fresh.stderr)
        for agent in self.state()['agents']:
            self.assertEqual(agent['permission_mode'], 'public_to')
            self.assertEqual(agent['invocation_targets'], [{'target_type': 'workspace'}])

        for tamper_mode in ('private', 'member_only'):
            with self.subTest(tamper_mode=tamper_mode):
                self.db.unlink()
                bad = self.run_installer('--public-to-workspace', '--apply', TAMPER_AFTER='0', TAMPER_PERMISSION=tamper_mode)
                self.assertNotEqual(bad.returncode, 0)
                self.assertIn('workspace invocation permissions', bad.stderr)

    def test_legacy_v071_cli_and_omitted_server_fields_compatibility(self):
        # Multica 0.7.1 CLI + server omitting 0.13.0 fields works for default install/reuse/update.
        legacy_env = {'FAKE_VERSION': 'multica 0.7.1', 'OMIT_V13_FIELDS': '1'}
        install = self.run_installer('--apply', **legacy_env)
        self.assertEqual(install.returncode, 0, install.stderr)
        reuse = self.run_installer('--squad-profile', 'open-research', '--reuse-existing', '--apply', **legacy_env)
        self.assertEqual(reuse.returncode, 0, reuse.stderr)
        update = self.run_installer('--update-existing', '--apply', **legacy_env)
        self.assertEqual(update.returncode, 0, update.stderr)

        # --public-to-workspace and 0.13.0+ model/thinking/concurrency flags fail closed before writes on 0.7.1.
        before = self.state()
        for v13_args in (
            ('--public-to-workspace',),
            ('--model-map', 'lead=claude-opus-4-7'),
            ('--thinking-map', 'lead=high'),
            ('--max-concurrent-tasks', '4'),
            ('--runtime-concurrency', 'runtime-1=3'),
        ):
            with self.subTest(v13_args=v13_args):
                old_opt = self.run_installer('--update-existing', *v13_args, '--apply', **legacy_env)
                self.assertNotEqual(old_opt.returncode, 0)
                self.assertIn('0.13.0', old_opt.stderr)
                self.assertEqual(self.state(), before)

        # 0.13.0 CLI against an older server omitting permission/handoff JSON fields tolerates absence when model/thinking/concurrency unset.
        self.db.unlink()
        older_server = self.run_installer('--public-to-workspace', '--apply', OMIT_V13_FIELDS='1')
        self.assertEqual(older_server.returncode, 0, older_server.stderr)

    def test_model_thinking_and_agent_concurrency_preview_create_update_reuse_and_tamper(self):
        self.db.write_text(json.dumps({
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-1', 'name': 'Local'}], 'writes': 0,
        }))
        for bad_args in (
            ('--model-map', 'noequals'),
            ('--model-map', 'unknown-role=gpt-5.4'),
            ('--model-map', 'lead='),
            ('--model-map', 'lead=claude sonnet'),
            ('--model-map', 'lead=m1', '--model-map', 'lead=m2'),
            ('--thinking-map', 'noequals'),
            ('--thinking-map', 'unknown-role=high'),
            ('--thinking-map', 'lead='),
            ('--thinking-map', 'lead=HIGH'),
            ('--thinking-map', 'lead=very high'),
            ('--thinking-map', 'lead=high!'),
            ('--thinking-map', 'lead=low', '--thinking-map', 'lead=high'),
            ('--max-concurrent-tasks', '0'),
            ('--max-concurrent-tasks', '-1'),
            ('--max-concurrent-tasks', '51'),
            ('--max-concurrent-tasks', 'abc'),
        ):
            with self.subTest(bad_args=bad_args):
                bad = self.run_installer(*bad_args, '--apply')
                self.assertNotEqual(bad.returncode, 0)
                self.assertEqual(self.state()['writes'], 0)

        opts = (
            '--model-map', 'lead=claude-opus-4-7',
            '--model-map', 'software-engineer=gpt-5.4',
            '--thinking-map', 'lead=high',
            '--thinking-map', 'verifier=xhigh',
            '--max-concurrent-tasks', '4',
        )
        preview = self.run_installer(*opts)
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('Model overrides: Lead=claude-opus-4-7, Software Engineer=gpt-5.4', preview.stdout)
        self.assertIn('Thinking overrides: Lead=high, Verifier=xhigh', preview.stdout)
        self.assertIn('Agent max concurrent tasks: 4', preview.stdout)
        self.assertEqual(self.state()['writes'], 0)

        created = self.run_installer(*opts, '--apply')
        self.assertEqual(created.returncode, 0, created.stderr)
        initial = self.state()
        by_name = {a['name']: a for a in initial['agents']}
        self.assertEqual(by_name['Lead']['model'], 'claude-opus-4-7')
        self.assertEqual(by_name['Software Engineer']['model'], 'gpt-5.4')
        self.assertNotIn('model', by_name['Scout'])
        self.assertEqual(by_name['Lead']['thinking_level'], 'high')
        self.assertEqual(by_name['Verifier']['thinking_level'], 'xhigh')
        self.assertNotIn('thinking_level', by_name['Scout'])
        self.assertTrue(all(a['max_concurrent_tasks'] == 4 for a in initial['agents']))

        # Reuse rejects mismatched model, thinking_level, or max_concurrent_tasks before writes.
        for mismatch in (
            ('--model-map', 'lead=claude-sonnet-4-6'),
            ('--model-map', 'scout=gpt-5.4'),
            ('--thinking-map', 'lead=low'),
            ('--thinking-map', 'scout=medium'),
            ('--max-concurrent-tasks', '6'),
        ):
            with self.subTest(mismatch=mismatch):
                bad_reuse = self.run_installer('--squad-profile', 'open-research', '--reuse-existing', *mismatch, '--apply')
                self.assertNotEqual(bad_reuse.returncode, 0)
                self.assertEqual(self.state(), initial)

        # Reuse succeeds when matching overrides are supplied (and also when overrides are omitted).
        reuse_ok = self.run_installer('--squad-profile', 'open-research', '--reuse-existing', *opts, '--apply')
        self.assertEqual(reuse_ok.returncode, 0, reuse_ok.stderr)
        self.assertEqual(self.state()['agents'], initial['agents'])
        reuse_unmapped = self.run_installer('--squad-profile', 'software-delivery', '--reuse-existing', '--apply')
        self.assertEqual(reuse_unmapped.returncode, 0, reuse_unmapped.stderr)

        # Update reconciles mapped overrides while preserving unmapped agents' custom model/thinking_level.
        seeded = self.state()
        scout = next(a for a in seeded['agents'] if a['name'] == 'Scout')
        scout['model'] = 'custom-scout-model'
        scout['thinking_level'] = 'minimal'
        self.db.write_text(json.dumps(seeded))
        updated = self.run_installer(
            '--update-existing',
            '--model-map', 'lead=claude-sonnet-4-6',
            '--thinking-map', 'lead=max',
            '--max-concurrent-tasks', '8',
            '--apply',
        )
        self.assertEqual(updated.returncode, 0, updated.stderr)
        after = self.state()
        after_by_name = {a['name']: a for a in after['agents']}
        self.assertEqual(after_by_name['Lead']['model'], 'claude-sonnet-4-6')
        self.assertEqual(after_by_name['Lead']['thinking_level'], 'max')
        self.assertEqual(after_by_name['Scout']['model'], 'custom-scout-model')
        self.assertEqual(after_by_name['Scout']['thinking_level'], 'minimal')
        self.assertTrue(all(a['max_concurrent_tasks'] == 8 for a in after['agents']))

        # Repeat --update-existing with identical options makes zero writes.
        repeat = self.run_installer(
            '--update-existing',
            '--model-map', 'lead=claude-sonnet-4-6',
            '--thinking-map', 'lead=max',
            '--max-concurrent-tasks', '8',
            '--apply',
        )
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertEqual(self.state(), after)

        # Tampered or omitted read-back fails closed when explicitly configured.
        for env_case in (
            {'TAMPER_MODEL': 'tampered-model'},
            {'TAMPER_THINKING': 'low'},
            {'TAMPER_MAX_TASKS': '2'},
            {'OMIT_V13_FIELDS': '1'},
        ):
            with self.subTest(env_case=env_case):
                self.db.unlink()
                tampered = self.run_installer(*opts, '--apply', TAMPER_AFTER='0', **env_case)
                self.assertNotEqual(tampered.returncode, 0)
                self.assertNotIn('read-back passed', tampered.stdout)

    def test_runtime_concurrency_preview_apply_reuse_update_clear_and_tamper(self):
        base_db = {
            'skills': [], 'agents': [], 'squads': [],
            'runtimes': [{'id': 'runtime-1', 'name': 'Local'}, {'id': 'runtime-2', 'name': 'GPU'}],
            'writes': 0,
        }
        self.db.write_text(json.dumps(base_db))
        for bad_args in (
            ('--runtime-concurrency', 'noequals'),
            ('--runtime-concurrency', '=4'),
            ('--runtime-concurrency', 'runtime-1=0'),
            ('--runtime-concurrency', 'runtime-1=-3'),
            ('--runtime-concurrency', 'runtime-1=51'),
            ('--runtime-concurrency', 'runtime-1=bad'),
            ('--runtime-concurrency', 'runtime-1=2', '--runtime-concurrency', 'runtime-1=4'),
            ('--runtime-concurrency', 'missing-runtime=4'),
        ):
            with self.subTest(bad_args=bad_args):
                bad = self.run_installer(*bad_args, '--apply')
                self.assertNotEqual(bad.returncode, 0)
                self.assertEqual(self.state()['writes'], 0)

        preview = self.run_installer('--runtime-concurrency', 'runtime-1=3', '--runtime-concurrency', 'runtime-2=none')
        self.assertEqual(preview.returncode, 0, preview.stderr)
        self.assertIn('Runtime concurrency: runtime-1=3, runtime-2=none', preview.stdout)
        self.assertEqual(self.state()['writes'], 0)

        applied = self.run_installer('--runtime-concurrency', 'runtime-1=3', '--runtime-concurrency', 'runtime-2=2', '--apply')
        self.assertEqual(applied.returncode, 0, applied.stderr)
        capped = self.state()
        rt_by_id = {r['id']: r for r in capped['runtimes']}
        self.assertEqual(rt_by_id['runtime-1']['max_concurrent_tasks'], 3)
        self.assertEqual(rt_by_id['runtime-2']['max_concurrent_tasks'], 2)

        # Reuse fails closed if runtime concurrency differs, and succeeds without extra runtime writes when matching.
        bad_reuse = self.run_installer('--squad-profile', 'open-research', '--reuse-existing', '--runtime-concurrency', 'runtime-1=5', '--apply')
        self.assertNotEqual(bad_reuse.returncode, 0)
        self.assertEqual(self.state(), capped)

        ok_reuse = self.run_installer('--squad-profile', 'open-research', '--reuse-existing', '--runtime-concurrency', 'runtime-1=3', '--apply')
        self.assertEqual(ok_reuse.returncode, 0, ok_reuse.stderr)

        # Repeat --update-existing is idempotent, and 'none' clears an existing runtime limit.
        before_repeat = self.state()
        repeat = self.run_installer('--update-existing', '--runtime-concurrency', 'runtime-1=3', '--runtime-concurrency', 'runtime-2=2', '--apply')
        self.assertEqual(repeat.returncode, 0, repeat.stderr)
        self.assertEqual(self.state(), before_repeat)

        cleared = self.run_installer('--update-existing', '--runtime-concurrency', 'runtime-2=none', '--apply')
        self.assertEqual(cleared.returncode, 0, cleared.stderr)
        after_clear = self.state()
        rt_after = {r['id']: r for r in after_clear['runtimes']}
        self.assertEqual(rt_after['runtime-1']['max_concurrent_tasks'], 3)
        self.assertNotIn('max_concurrent_tasks', rt_after['runtime-2'])

        repeat_clear = self.run_installer('--update-existing', '--runtime-concurrency', 'runtime-2=none', '--apply')
        self.assertEqual(repeat_clear.returncode, 0, repeat_clear.stderr)
        self.assertEqual(self.state(), after_clear)

        # Tampered runtime list read-back fails closed for both integer caps and 'none'.
        for flag_val, tamper_val in (('runtime-1=4', 'omit'), ('runtime-1=none', '4')):
            with self.subTest(flag_val=flag_val, tamper_val=tamper_val):
                self.db.write_text(json.dumps(base_db))
                bad_rt = self.run_installer('--runtime-concurrency', flag_val, '--apply', TAMPER_AFTER='0', TAMPER_RUNTIME_CONCURRENCY=tamper_val)
                self.assertNotEqual(bad_rt.returncode, 0)
                self.assertIn('runtime concurrency', bad_rt.stderr)

    def test_direct_skill_sync_zero_writes_surgical_diff_and_base_revision_conflict(self):
        skill_log = self.folder / 'skill-ops.json'
        created = self.run_installer('--apply', FAKE_SKILL_LOG=str(skill_log))
        self.assertEqual(created.returncode, 0, created.stderr)
        ops = json.loads(skill_log.read_text())
        # Every --content-file path is CWD-relative under skills/<name>/..., never --allow-external-file.
        for entry in ops:
            args = entry['args']
            self.assertNotIn('--allow-external-file', args)
            if '--content-file' in args:
                cf = args[args.index('--content-file') + 1]
                self.assertTrue(cf.startswith('skills/'), cf)
                self.assertFalse(Path(cf).is_absolute(), cf)
        # On create, skill create sets revision=1 and supporting file upserts chain --base-revision 1, 2, ...
        mc_idx = next(i for i, e in enumerate(ops) if e['op'] == 'create' and 'multica-collab' in e['args'])
        support = set(skill_files(ROOT, 'multica-collab')) - {'SKILL.md'}
        self.assertTrue(support)
        mc_upserts = ops[mc_idx + 1:mc_idx + 1 + len(support)]
        self.assertEqual([e['op'] for e in mc_upserts], ['upsert'] * len(support))
        self.assertEqual({e['args'][e['args'].index('--path') + 1] for e in mc_upserts}, support)
        self.assertEqual([e['base_revision'] for e in mc_upserts], list(range(1, len(support) + 1)))

        # Unchanged skills perform 0 writes on both --update-existing and --overwrite-skills.
        skill_log.unlink()
        baseline = self.state()
        noop_update = self.run_installer('--update-existing', '--apply', FAKE_SKILL_LOG=str(skill_log))
        self.assertEqual(noop_update.returncode, 0, noop_update.stderr)
        self.assertEqual(self.state(), baseline)
        self.assertFalse(skill_log.exists())

        # --overwrite-skills alone also performs zero skill writes when every skill matches.
        skills_only_db = {**baseline, 'agents': [], 'squads': []}
        self.db.write_text(json.dumps(skills_only_db))
        noop_overwrite = self.run_installer('--overwrite-skills', '--apply', FAKE_SKILL_LOG=str(skill_log))
        self.assertEqual(noop_overwrite.returncode, 0, noop_overwrite.stderr)
        self.assertFalse(skill_log.exists())

        # Surgical diff: mutate 1 supporting file + add 1 obsolete remote file on multica-collab (leaving SKILL.md & description intact).
        self.db.write_text(json.dumps(baseline))
        drifted = self.state()
        mc = next(s for s in drifted['skills'] if s['name'] == 'multica-collab')
        start_rev = mc['revision']
        next(f for f in mc['files'] if f['path'] == 'references/cli-primitives.md')['content'] = '# outdated\n'
        mc['files'].append({'id': 'file-999', 'skill_id': mc['id'], 'path': 'references/obsolete.md', 'content': '# remove me\n'})
        self.db.write_text(json.dumps(drifted))

        reconciled = self.run_installer('--update-existing', '--apply', FAKE_SKILL_LOG=str(skill_log))
        self.assertEqual(reconciled.returncode, 0, reconciled.stderr)
        logged = json.loads(skill_log.read_text())
        self.assertEqual([e['op'] for e in logged], ['upsert', 'delete'])
        self.assertEqual([e['base_revision'] for e in logged], [start_rev, start_rev + 1])
        self.assertNotIn('--output', logged[1]['args'])
        after_mc = next(s for s in self.state()['skills'] if s['name'] == 'multica-collab')
        self.assertEqual(after_mc['revision'], start_rev + 2)
        self.assertEqual({f['path'] for f in after_mc['files']}, support)

        # Concurrent server revision bump between skill get and write fails closed without overwriting!
        for conflict_case in ('after_get', 'mid_chain'):
            with self.subTest(conflict_case=conflict_case):
                seeded = json.loads(json.dumps(baseline))
                rp = next(s for s in seeded['skills'] if s['name'] == 'review-paper')
                rp['content'] = '---\nname: review-paper\ndescription: stale local baseline\n---\n# Stale\n'
                rp['files'].append({'id': 'file-888', 'skill_id': rp['id'], 'path': 'references/stale.md', 'content': 'stale\n'})
                self.db.write_text(json.dumps(seeded))
                marker = self.folder / f'bump-{conflict_case}'
                extra_env = (
                    {'CONCURRENT_BUMP_AFTER_GET': 'review-paper', 'CONCURRENT_BUMP_MARKER': str(marker)}
                    if conflict_case == 'after_get'
                    else {'CONCURRENT_BUMP_ON_OP': 'review-paper:delete', 'CONCURRENT_BUMP_MARKER': str(marker)}
                )
                conflict = self.run_installer('--update-existing', '--apply', **extra_env)
                self.assertNotEqual(conflict.returncode, 0)
                self.assertNotIn('read-back passed', conflict.stdout)
                after_conflict = next(s for s in self.state()['skills'] if s['name'] == 'review-paper')
                if conflict_case == 'after_get':
                    self.assertEqual(after_conflict['description'], 'concurrent remote edit')
                    self.assertIn('# Concurrent edit', after_conflict['content'])
                    self.assertIn('references/stale.md', [f['path'] for f in after_conflict['files']])
                else:
                    self.assertEqual(after_conflict['description'], 'mid-sync concurrent edit')
                    self.assertIn('references/stale.md', [f['path'] for f in after_conflict['files']])


if __name__ == '__main__':
    unittest.main()

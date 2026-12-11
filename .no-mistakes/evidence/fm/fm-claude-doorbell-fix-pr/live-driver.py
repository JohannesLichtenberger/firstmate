import os, subprocess as sp, json, time, pathlib, shlex, traceback
root=pathlib.Path.cwd()
ev=pathlib.Path('~/.no-mistakes/evidence/01M9KCT5J3S2WB3KBQE0FSHBBA')
session='fm-lab-doorbell-test'
env=dict(os.environ,FM_HERDR_LAB_STATE_DIR=str(root/'.test-live/lab-state'))
helper=str(root/'bin/fm-herdr-lab.sh')
log=(ev/'live-transcript.log').open('w', buffering=1)
def note(s):
 print(s,flush=True); log.write(s+'\n')
def lab(*args,check=True):
 r=sp.run([helper,'run',session,*args],env=env,text=True,capture_output=True,timeout=30)
 if check and r.returncode: raise RuntimeError(f'{args}: {r.stderr}')
 return r.stdout
def backend(op,pane,*args):
 r=sp.run(['bash','.test-live/backend.sh',op,session+':'+pane,*args],env=env,text=True,capture_output=True,timeout=40)
 note(f'product {op}: rc={r.returncode} output={r.stdout!r} stderr={r.stderr!r}')
 if r.returncode: raise RuntimeError(r.stderr)
 return r.stdout.strip()
def capture(pane,label):
 text=lab('pane','read',pane,'--source','visible')
 (ev/(label+'.txt')).write_text(text)
 (ev/(label+'.ansi')).write_text(lab('pane','read',pane,'--source','visible','--format','ansi'))
 note(f'capture {label}:\n{text}')
 return text
def create(label):
 return json.loads(lab('workspace','create','--cwd',str(root/'.test-live/scenario'),'--label',label,'--no-focus'))['result']['root_pane']['pane_id']
def idle(pane):
 trusted=False
 for _ in range(45):
  s=lab('pane','read',pane,'--source','visible')
  if 'Yes, I trust this folder' in s and not trusted:
   lab('pane','send-keys',pane,'down','enter'); trusted=True
  if 'bypass permissions on' in s:
   return s
  time.sleep(1)
 raise RuntimeError('Claude never reached composer: '+s)
def launch(pane,fast=False,named=False):
 settings={'disableAllHooks':True,'fastMode':fast,'feedbackDrafts':'off','statusLine':{'type':'command','command':"printf '  → repo git:(main)'"}}
 cmd=['claude','--dangerously-skip-permissions','--setting-sources','user','--settings',json.dumps(settings),'--strict-mcp-config','--mcp-config','{"mcpServers":{}}','--tools','','--system-prompt','Reply with exactly the token requested. Do not use any tools.']
 if named:cmd+=['--name','Doorbell Lab']
 lab('pane','run',pane,'env -u FM_ROOT_OVERRIDE -u FM_STATE_OVERRIDE -u FM_DATA_OVERRIDE -u FM_CONFIG_OVERRIDE -u FM_PROJECTS_OVERRIDE -u NO_MISTAKES_GATE -u FM_GATE_REFUSE_BYPASS FM_HOME='+shlex.quote(str(root/'.test-live/home'))+' CLAUDE_CODE_ENABLE_PROMPT_SUGGESTION=false '+shlex.join(cmd))
 idle(pane); time.sleep(2)
results=[]
try:
 provision=sp.run([helper,'provision',session],env=env,capture_output=True,text=True,timeout=70)
 note(f'lab provision exit={provision.returncode}: {provision.stdout} {provision.stderr}')
 assert provision.returncode==0
 fast=create('fast-badge')
 launch(fast,fast=True)
 s=capture(fast,'fast-startup')
 results.append({'scenario':'fresh-fast-mode','badge': '↯' in s,'state':backend('state',fast)})
 # Local /fast surfaces the account's capability refusal without changing credentials.
 lab('pane','send-text',fast,'/fast');time.sleep(1)
 capture(fast,'fast-command-popup')
 lab('pane','send-keys',fast,'enter');time.sleep(3)
 capture(fast,'fast-capability')
 named=create('named-composer')
 launch(named,named=True)
 capture(named,'named-idle')
 assert backend('state',named)=='empty'
 token='DOORBELL_LAB_REPLY_7391'
 payload='Reply with exactly '+token+' and nothing else. '+('This is a wrapped composer delivery check. '*4)
 lab('pane','send-text',named,payload);time.sleep(1)
 capture(named,'named-wrapped-draft')
 assert backend('state',named)=='pending'
 assert backend('content',named)==payload.strip()
 backend('clear',named,payload);time.sleep(1)
 assert backend('state',named)=='empty'
 verdict=backend('submit',named,payload)
 note('wrapped submit verdict '+verdict)
 assert verdict=='empty'
 replied=False
 for _ in range(45):
  s=lab('pane','read',named,'--source','recent','--lines','300')
  # Independent oracle: a standalone assistant reply token, separate from the wrapped prompt.
  if any(line.strip() in ('● '+token,token) for line in s.splitlines()): replied=True; break
  if 'usage limit' in s or 'API Error' in s or 'out of' in s.lower(): break
  time.sleep(1)
 capture(named,'named-reply')
 results.append({'scenario':'wrapped-steer','submit':verdict,'reply':replied})
 # Add genuine local transcript output before checking both popup commands.
 for command in ['/context','/exit']:
  if command=='/exit':time.sleep(2)
  lab('pane','send-text',named,command);time.sleep(1)
  capture(named,'named-'+command[1:]+'-popup')
  assert backend('content',named)==command
  backend('clear',named,command);time.sleep(1)
  verdict=backend('submit',named,command)
  time.sleep(3)
  capture(named,'named-'+command[1:]+'-result')
  if command=='/context':
   s=lab('pane','read',named,'--source','recent','--lines','1000')
   assert 'Context usage' in s or 'Context Usage' in s
   assert verdict=='empty' and backend('state',named)=='empty'
  else:
   reg=sp.run([helper,'run',session,'agent','get',named],env=env,capture_output=True,text=True)
   note(f'/exit registration exit={reg.returncode} {reg.stdout} {reg.stderr}')
   assert reg.returncode!=0
  results.append({'scenario':command,'submit':verdict,'passed':True})
 # Adversarial synthetic terminal output through the real Herdr capture adapter.
 malformed=create('malformed-envelopes')
 rule='─'*80
 cases={
  'foreign-glyph':'─'*70+' ✳ /fast ─',
  'wrong-width':'─'*70+' ↯ /fast ──',
  'blank-wrap':'─'*70+' ↯ /fast ─',
  'box-edge-wrap':'─'*70+' ↯ /fast ─',
  'stale-envelope':'─'*70+' ↯ /fast ─',
 }
 for label,top in cases.items():
  screen=top+'\n❯ draft\n'
  if label=='blank-wrap':screen+='\n'
  if label=='box-edge-wrap':screen+='  │ boxed output │\n'
  screen+=rule+'\n'
  if label=='stale-envelope':screen+='later transcript output\n'+rule+'\n'
  # Long-lived ordinary terminal program provides synthetic input, not a harness replacement.
  path=root/'.test-live'/('screen-'+label+'.txt');path.write_text('\x1b[2J\x1b[H'+screen)
  code='import pathlib,time; print(pathlib.Path('+repr(str(path))+').read_text(),end="",flush=True);time.sleep(120)'
  lab('pane','run',malformed,shlex.join(['python3','-c',code]));time.sleep(1)
  capture(malformed,'adversarial-'+label)
  assert backend('state',malformed)=='unknown'
  lab('pane','send-keys',malformed,'ctrl+c');time.sleep(0.3)
 results.append({'scenario':'malformed-envelopes','passed':True,'cases':list(cases)})
except Exception as e:
 note(traceback.format_exc())
 results.append({'error':str(e)})
finally:
 (ev/'live-results.json').write_text(json.dumps(results,indent=2))
 r=sp.run([helper,'teardown',session],env=env,capture_output=True,text=True,timeout=40)
 note(f'lab teardown exit={r.returncode}: {r.stdout} {r.stderr}')
 log.close()

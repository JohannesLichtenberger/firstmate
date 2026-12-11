import pathlib
exec((pathlib.Path('.test-live/drive.py').read_text()).split('results=[]')[0].replace("'live-transcript.log'","'remaining-transcript.log'"))
import datetime
results=[]
try:
 provision=sp.run([helper,'provision',session],env=env,capture_output=True,text=True,timeout=70)
 note(f'lab provision exit={provision.returncode}: {provision.stdout} {provision.stderr}')
 assert provision.returncode==0
 pane=create('lower-footer-proof')
 rule='─'*80
 footer='  → repo git:(main)\n  ⏵⏵ bypass permissions on (shift+tab to cycle)'
 prefix=rule+'\n❯ old prompt\nresponse text\n'
 for shape,top in [('badge','─'*70+' ↯ /fast ─'),('title','─'*70+' Andrew ──')]:
  for kind,body,want,content in [('idle','❯\u00a0','empty',''),('wrapped','❯ fix the login\n  bug','pending','fix the login bug'),('popup','❯ /exit','pending','/exit')]:
   screen=prefix+top+'\n'+body+'\n'+rule+'\n'+footer+'\n'
   if kind=='popup':screen+='  ❯ /exit    Exit the CLI\n    /context    Visualize context\n'
   label='lower-'+shape+'-'+kind
   path=root/'.test-live'/('screen-'+label+'.txt');path.write_text('\x1b[2J\x1b[H'+screen)
   code='import pathlib,time; print(pathlib.Path('+repr(str(path))+').read_text(),end="",flush=True);time.sleep(120)'
   lab('pane','run',pane,shlex.join(['python3','-c',code]));time.sleep(.5)
   capture(pane,label)
   assert backend('state',pane)==want
   assert backend('content',pane)==content
   results.append({'scenario':label,'state':want,'content':content,'passed':True})
   lab('pane','send-keys',pane,'ctrl+c');time.sleep(.3)
 # The provider's displayed weekly reset is 22:00 Europe/Berlin / 21:00 UTC.
 deadline=datetime.datetime(2026,12,11,21,0,10,tzinfo=datetime.timezone.utc).timestamp()
 while time.time()<deadline:
  note('Waiting for the weekly quota reset shown by Claude: '+str(int(deadline-time.time()))+' seconds')
  time.sleep(min(30,deadline-time.time()))
 named=create('reply-after-reset')
 launch(named,named=True)
 token='DOORBELL_AFTER_RESET_7391'
 payload='Reply with exactly '+token+' and nothing else. '+('This is a wrapped composer delivery check. '*4)
 verdict=backend('submit',named,payload)
 assert verdict=='empty'
 replied=False
 for _ in range(60):
  s=lab('pane','read',named,'--source','recent','--lines','300')
  if any(line.strip() in ('● '+token,token) for line in s.splitlines()): replied=True;break
  if "You've hit your weekly limit" in s or 'API Error' in s:break
  time.sleep(1)
 capture(named,'reply-after-reset')
 results.append({'scenario':'wrapped-steer-reply-after-reset','submit':verdict,'reply':replied})
finally:
 (ev/'remaining-results.json').write_text(json.dumps(results,indent=2))
 r=sp.run([helper,'teardown',session],env=env,capture_output=True,text=True,timeout=40)
 note(f'lab teardown exit={r.returncode}: {r.stdout} {r.stderr}')
 log.close()

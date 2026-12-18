"""Independent Windows reference assistant. Does not read or control the game."""
import ctypes,base64,re,subprocess,sys
from pathlib import Path
import companion,knowledge
def live_report(q):
    import urllib.request,json
    topics={'ship':['Ship','Hull','Shields','Speed'],'medical':['Health','Pulse','Oxygen','Activity'],'shields':['Shields','Lowest reported face'],'navigation':['Location','Destination','ETA'],'mission':['Mission','Objective','Completed','Total'],'power':['Engines','Weapons','Coolers','Life support'],'flight':['Speed','Mode','Gear','Radar altitude'],'marker':['Marker']}
    parts=q.split()
    if len(parts)==3 and parts[0] in ('main','alt') and parts[2]=='report' and parts[1] in topics:targets=[parts[0]];topic=parts[1]
    elif q=='fleet report':targets=['main','alt'];topic='ship'
    else:return
    units={'Hull':'%','Shields':'%','Health':'%','Oxygen':'%','Pulse':' beats per minute','Speed':' metres per second','ETA':' seconds'}
    results=[]
    for who in targets:
        try:
            with urllib.request.urlopen('http://127.0.0.1:8741/'+('main' if who=='main' else 'readings'),timeout=1) as r:feed=json.loads(r.read(200000))
            if not feed:raise ValueError()
            vals=feed['values']
            bits=[name+' '+str(vals[name])+units.get(name,'') for name in topics[topic] if name in vals]
            results.append(who+(' simulation. ' if feed.get('demo') else '. ')+(', '.join(bits) if bits else 'No current readings.'))
        except Exception:results.append(who+' sensor offline.')
    return '. '.join(results)

class Conversation:
    def __init__(self,online=False,model=False):
        self.online=online;self.model=model;self.reset()
    def reset(self):
        self.topic='';self.pending='';self.previous='';self.results=[];self.index=0
    def answer(self,q):
        q=companion.clean(q)
        live=live_report(q)
        if live:
            self.previous=live;self.results=[];self.pending=''
            return live
        if q in ['repeat','repeat answer','say again']:return self.previous or 'No answer yet.'
        if q in ['clear subject','forget that','start over']:
            self.reset();return 'Subject cleared.'
        if q in ['source','what is your source','name your source']:
            if not self.results:return 'No source for that answer.'
            d=self.results[self.index];return d['source']+'. '+d['kind']+'. '+d['ver']
        if q in ['next result','another result','next option']:
            if self.index+1>=len(self.results):return 'No more results.'
            self.index+=1;d=self.results[self.index]
            self.previous=d['title']+'. '+d['body'][:260]+'. '+d['ver']
            if d['kind'] not in ['Calculation','Mining math','Directory']:self.topic=d['title']
            return self.previous
        if q in ['help','examples']:
            self.previous='Ask about ships, shopping, equipment, ore, missions or recipes. Say next result, source, repeat, or clear subject.'
            return self.previous
        r=companion.respond(dict(q=q,topic=self.topic,pending=self.pending,online=self.online,model=self.model))
        self.topic=r.get('topic',self.topic);self.pending=r.get('pending','')
        self.previous=r['text'];self.results=r['hits'];self.index=0
        return self.previous
def wake_text(t):
    m=re.match(r'^\s*(?:hey\s+)?(?:nova|co[ -]?pilot)\b[ ,.?!-]*(.*)',t,re.I)
    return m.group(1) if m else None
def main():
    quick='--wake' in sys.argv
    if quick and '--text' in sys.argv:raise SystemExit('Choose either --wake or --text.')
    if sys.platform=='win32' and '--text' not in sys.argv:
        # The OS closes this process-owned handle on exit.
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        create=kernel.CreateMutexW
        create.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_wchar_p]
        create.restype=ctypes.c_void_p
        handle=create(None,0,r'Local\SCFlightVoice04')
        if not handle:raise ctypes.WinError(ctypes.get_last_error())
        if ctypes.get_last_error()==183:
            print('Flight Voice is already running.')
            return
    knowledge.install()
    keyboard='--text' in sys.argv
    if not keyboard and sys.platform!='win32':raise SystemExit('Voice mode needs Windows. Use --text for terminal questions.')
    print('SC COPILOT 0.4  /  Voice reference only. No game commands.')
    handsfree=quick or not keyboard and input('Type WAKE for continuous recognition with Nova, or press Enter for Ctrl+Alt+F8: ').lower()=='wake'
    online=not quick and input('Allow missed questions and subject terms to be sent to starcitizen.tools? [y/N] ').lower()=='y'
    model=not quick and input('Use local Ollama summaries when available? [y/N] ').lower()=='y'
    if quick:print('Hands-free mode. Wiki and Ollama off. Say Nova, stop listening to exit.')
    chat=Conversation(online,model)
    if not keyboard:
        from ctypes import wintypes
        user=ctypes.windll.user32
        if not handsfree and not user.RegisterHotKey(None,42,0x4003,0x77):raise SystemExit('Ctrl+Alt+F8 unavailable. Close the conflicting app or use WAKE mode.')
        script=Path(__file__).with_name('voice-engine.ps1').read_text(encoding='utf8')
        proc=subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def send(line=None):
            if line is not None:proc.stdin.write(line+'\n');proc.stdin.flush()
            out=proc.stdout.readline()
            if not out:raise RuntimeError('Speech engine unavailable. Check English Windows speech recognition, microphone and sound output.')
            return base64.b64decode(out.strip()).decode('utf8')
        def speak(t):send('SAY '+base64.b64encode(t.encode()).decode())
        if send()!='READY':raise RuntimeError('Speech engine failed to start.')
        speak('Copilot ready. Say Nova before each question.' if handsfree else 'Copilot ready. Press Control Alt F eight and wait for the sound.')
    try:
        while True:
            if keyboard:q=input('Ask > ')
            elif handsfree:
                q=wake_text(send('WAKE'))
                if q is None:continue
                if not q:q=send('LISTEN')
            else:
                msg=wintypes.MSG()
                if user.GetMessageW(ctypes.byref(msg),None,0x312,0x312)<=0:break
                q=send('LISTEN')
            if not q:continue
            print('Heard:',q,flush=True)
            if companion.clean(q) in ['quit','stop listening','close copilot']:break
            try:t=chat.answer(q)
            except Exception as e:
                print(str(e));t='I could not verify that answer.'
            print(t,flush=True)
            if not keyboard:
                speak(t.replace('•',', ').replace('SCU','S C U').replace('aUEC','A U E C'))
    finally:
        if not keyboard:
            if not handsfree:user.UnregisterHotKey(None,42)
            proc.terminate()
if __name__=='__main__':main()

"""Nova Live. One fresh VoiceAttack order per game action. No input emulation."""
import sys,os,socket,time,getpass,secrets,ipaddress,subprocess,threading,queue,base64
from pathlib import Path
from cryptography.fernet import Fernet,InvalidToken
import look,reports
import grpc,readings_pb2 as pb
ROOT=Path(__file__).resolve().parent
PORT=18742
SERVICE='/sc.game.telemetry.v1.GameTelemetryService/'
ORDERS={'lights on':'v_lights_on','lights off':'v_lights_off','gear down':'v_deploy_landing_system','gear up':'v_retract_landing_system','vtol on':'v_vtol_on','vtol off':'v_vtol_off','ping':'v_invoke_ping'}
LOOK={'find '+n:n for n in look.LABELS}
from build_profiles import rows
PILOT={r["Phrase"].lower():r["Phrase"] for r in rows()}
VALID=set(PILOT)|{'check badge'}|reports.QUERIES|set(LOOK)|set(ORDERS)|{'check','lock'}
def local_ip(ip):
    a=ipaddress.IPv4Address(ip)
    if not (a.is_loopback or any(a in ipaddress.ip_network(n) for n in ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16'))):raise ValueError('Use a private home network IPv4 address.')
    return str(a)
class Game:
    def __init__(self,password,endpoint='127.0.0.1:2942'):
        self.patches={};self.armed=False;self.last=-100
        self.channel=grpc.insecure_channel(endpoint,options=[('grpc.enable_http_proxy',0),('grpc.enable_retries',0)])
        self.meta=(('authorization','Bearer '+password),)
    def call(self,name,data,cls):
        return self.channel.unary_unary(SERVICE+name,response_deserializer=cls.FromString)(data,timeout=1.5,metadata=self.meta)
    def capabilities(self):
        r=self.call('ListTriggerableActions',b'',pb.Capabilities)
        return {a.action_name for a in r.actions if a.action_name}
    def execute(self,q):
        if q=='lock':
            self.armed=False;return 'Actions locked until receiver restart.'
        if q in PILOT:
            if not self.armed or not getattr(self,'va',None):return 'Pilot relay locked.'
            if time.monotonic()-self.last<2:return 'Busy. No repeat.'
            if self.keymode and not look.game():return 'Star Citizen must be in front.'
            self.last=time.monotonic()
            try:subprocess.Popen([self.va,'-command',('' if self.keymode else 'Practice ')+PILOT[q]],shell=False)
            except OSError:
                self.armed=False;return 'Launch failed. Relay locked.'
            return ('Requested ' if self.keymode else 'Practice requested. ')+q[6:]+'.'
        if getattr(self,'va',None):return 'Pilot relay '+('armed.' if self.armed else 'locked.') 
        if q=='check badge':
            import affiliation
            try:return affiliation.classify()
            except Exception:return 'Unknown. Check game focus, display and calibration.'
        if q in reports.QUERIES:
            if not hasattr(self,'reports'):return 'Telemetry required. Restart in DATA or API mode.'
            return self.reports.answer(q)
        if q in LOOK:
            try:return look.report(self.patches,LOOK[q])
            except Exception:return 'Capture failed. Check display.'
        if getattr(self,'visual',False):return 'Visual reports only. '+str(len(self.patches))+' icons selected.'
        if getattr(self,'data_only',False):return 'Read only telemetry mode.'
        if q not in VALID:return 'Unknown order. No action sent.'
        if q!='check' and not self.armed:return 'Read only. No action sent.'
        if time.monotonic()-self.last<1:return 'Too soon. No action sent.'
        try:
            ids=self.capabilities()
            if q=='check':
                return ('Actions enabled. ' if self.armed else 'Read only. ')+str(len(ids))+' listed. Nova supports '+str(len(set(ORDERS.values())&ids))+'.'
            if ORDERS[q] not in ids:return 'Action absent from game list. Nothing sent.'
            self.last=time.monotonic()
            r=self.call('TriggerGameAction',pb.Command(action_name=ORDERS[q]).SerializeToString(),pb.Result)
            return {1:'Game accepted '+q+'. Check the result.',2:'Action unknown.',3:'Unavailable in current seat or mode.',4:'Game rate limit.',5:'Game reported failure.',6:'Hold denied.',7:'Blocked by current game state.'}.get(r.status,'Unknown result. Check the game.')
        except grpc.RpcError as e:
            self.armed=False
            return 'Actions locked. Game connection '+e.code().name+'. Verify state before restarting.'
def receive(c):
    buf=b''
    while len(buf)<4096:
        data=c.recv(4096-len(buf))
        if not data:raise ConnectionError('Link closed')
        buf+=data
        if b'\n' in buf:return buf.split(b'\n',1)[0]
    raise ValueError('Oversized message')
def serve_one(c,cipher,game):
    c.settimeout(2)
    challenge=secrets.token_hex(16).encode()
    c.sendall(challenge+b'\n')
    m=cipher.decrypt(receive(c))
    if not m.startswith(challenge+b' Q '):raise ValueError('Invalid challenge')
    q=m[35:].decode('ascii')
    answer=game.execute(q)
    print(time.strftime('%H:%M:%S'),q,answer,flush=True)
    c.sendall(cipher.encrypt(challenge+b' R '+answer.encode())+b'\n')
def send(host,cipher,q,port=PORT):
    if q not in VALID:return 'Unknown phrase. Nothing sent.'
    with socket.create_connection((host,port),2) as c:
        c.settimeout(5)
        challenge=receive(c)
        if len(challenge)!=32:raise ValueError('Bad challenge')
        c.sendall(cipher.encrypt(challenge+b' Q '+q.encode())+b'\n')
        msg=cipher.decrypt(receive(c))
        if not msg.startswith(challenge+b' R '):raise ValueError('Invalid reply')
        return msg[35:].decode()
def receiver():
    if '--pilot' in sys.argv:
        game=Game('unused')
        path=Path(input('Paste full path to your installed VoiceAttack.exe: ').strip().strip('"'))
        if not path.is_absolute() or not path.is_file() or path.name.lower()!='voiceattack.exe':raise ValueError('Check path')
        game.va=str(path)
        print('Practice requires the Practice profile selected in VoiceAttack. Never select Keys in practice.')
        game.keymode=input('Type KEYS for foreground game control. Enter for Practice: ').strip()=='KEYS'
        return pair(game,[])
    mode=input('Enter for icons only, DATA for telemetry reports, API for reports and optional actions: ').strip()
    if mode not in ('API','DATA'):
        game=Game('unused')
        game.visual=True
        game.patches=look.enroll()
        if not game.patches and not (ROOT/'Badge'/'region.json').exists():raise ValueError('Select a marker to use visual mode.')
        return pair(game,[])
    passwd=getpass.getpass('Local Game Telemetry Passphrase (hidden): ').strip()
    if not passwd or not passwd.isascii() or not passwd.isprintable():raise ValueError('Check the passphrase.')
    game=Game(passwd)
    game.reports=reports.Reports(game)
    ids=game.capabilities() if mode=='API' else set()
    supported=[q for q,a in ORDERS.items() if a in ids]
    report=str(len(ids))+' advertised. Nova matches: '+(', '.join(supported) or 'none')
    print(report)
    (ROOT/'Live-Actions.txt').write_text(report+'\n'+'\n'.join(sorted(ids)),encoding='utf8')
    game.patches=look.enroll()
    if mode=='DATA':game.data_only=True
    pair(game,supported)
def pair(game,supported):
    bind=local_ip(input('This PC IPv4 address (Enter for same PC): ').strip() or '127.0.0.1')
    allowed=local_ip(input('VoiceAttack PC IPv4 address: ').strip()) if bind!='127.0.0.1' else bind
    game.armed=bool(supported) and input('Enter for read only, or type LIVE for individual actions: ').strip()=='LIVE'
    if getattr(game,'va',None):
        game.armed=input('Confirm profile in VoiceAttack. Type ARM to relay explicit Pilot commands: ').strip()=='ARM'
    with socket.socket() as server:
        if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):server.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        server.bind((bind,PORT));server.listen(3);server.settimeout(.5)
        key=Fernet.generate_key();cipher=Fernet(key)
        print('Target:',bind,' / Session pairing code:',key.decode(),flush=True)
        while True:
            try:c,addr=server.accept()
            except socket.timeout:continue
            with c:
                if addr[0]!=allowed:continue
                try:serve_one(c,cipher,game)
                except (OSError,ValueError,InvalidToken):print('Dropped incomplete or unpaired message.')
def commands(path):
    path.touch(exist_ok=True)
    with path.open('rb') as f:
        f.seek(0,2);tail=b''
        yield None
        while True:
            data=f.read(8192)
            if not data:time.sleep(.08);continue
            lines=(tail+data.replace(b'\0',b'')).split(b'\n');tail=lines.pop()
            if len(tail)>200:tail=b'?' if len(tail)>200 else tail
            if not lines:continue
            lag=time.time()-os.fstat(f.fileno()).st_mtime
            if lag>2 or len(data)==8192:
                f.seek(0,2);tail=b'';yield 'stale request';continue
            qs=[s.strip().removeprefix(b'\xef\xbb\xbf').removeprefix(b'\xff\xfe').decode('ascii','replace').lower() for s in lines if s.strip()]
            if 'lock' in qs:yield 'lock'
            elif len(qs)==1:yield qs[0]
            elif qs:yield 'batch rejected'
def voice(out):
    code="""Add-Type -AssemblyName System.Speech
$s=New-Object System.Speech.Synthesis.SpeechSynthesizer
try {$s.Speak([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::ReadLine())))} finally {$s.Dispose()}"""
    while True:
        try:subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',code],input=base64.b64encode(out.get().encode())+b'\n',timeout=20,check=True)
        except Exception:print('Audio unavailable. Check console.')
def named_alert(msg):
    for side in ('Left','Centre','Right'):
        if msg=='Possible party icon, screen '+side+'. Identity unknown.':return 'Scout Marker '+side
    if msg=='party icon uncertain. Verify visually.':return 'Scout Marker Uncertain'
    if msg=='party icon not found in view.':return 'Scout Marker Lost'
def feedback(q):
    if q in ('check','lock') or q in PILOT:return None
    text=q.removeprefix('pilot ')
    if text.startswith('follow '):
        name=''.join(c for c in text[7:48] if c.isalnum() or c in ' -_')
        return 'Unable to follow '+name+'. No movement sent.'
    if text.startswith(('attack','shoot','engage','fire ')):return 'Automatic engagement unavailable. No firing command sent.'
    if text.startswith(('fly to','navigate','land at')):return 'Autopilot unavailable. No flight command sent.'
    return 'Order not recognized. No action sent.'
def sender():
    host=local_ip(input('Target PC address (Enter for same PC): ').strip() or '127.0.0.1')
    cipher=Fernet(getpass.getpass('Session pairing code (hidden): ').strip().encode())
    print(send(host,cipher,'check'))
    pilot='--pilot' in sys.argv
    exe='' if pilot else input('Optional VoiceAttack.exe path for Scout alerts (Enter for built-in speech): ').strip().strip('"')
    if exe and (not Path(exe).is_absolute() or not Path(exe).is_file() or Path(exe).name.lower()!='voiceattack.exe'):
        print('Invalid path. Using built-in speech.');exe=''
    path=ROOT/('Pilot-Inbox.txt' if pilot else 'Live-Inbox.txt');stream=commands(path);next(stream)
    out=queue.Queue(0 if pilot else 2)
    threading.Thread(target=voice,args=(out,),daemon=True).start()
    print('VoiceAttack append file:',path,flush=True)
    watching=threading.Event()
    choices={'watch party':'find party','watch contact':'find contact','watch waypoint':'find waypoint','watch proximity':'proximity report'}
    current=[0,None]
    def monitor():
        last=None
        while True:
            watching.wait()
            version,choice=current
            try:result=send(host,cipher,choice)
            except TypeError:continue
            except (OSError,ValueError,InvalidToken):
                result='Watch disconnected.'
                watching.clear()
            if version!=current[0]:continue
            if (version,result)!=last and (watching.is_set() or result=='Watch disconnected.'):
                print(result,flush=True)
                alert=named_alert(result)
                if exe and alert and watching.is_set():
                    try:
                        subprocess.Popen([exe,'-command',alert],shell=False)
                        print('Requested VoiceAttack alert:',alert)
                    except OSError:print('VoiceAttack unavailable. Check the path.')
                elif not out.full():out.put(result)
            last=(version,result)
            time.sleep(2)
            if not watching.is_set():last=None
    threading.Thread(target=monitor,daemon=True).start()
    for q in stream:
        if pilot:q=" ".join(q.split())
        try:
            refusal=feedback(q) if pilot else None
            if refusal:r=refusal
            elif q in choices:
                current[:]=[current[0]+1,choices[q]]
                watching.set();r=q+' started.'
            elif q=='stop watch':
                watching.clear();r='Watch off.'
            else:
                if q=='lock':watching.clear()
                r=send(host,cipher,q)
        except (OSError,InvalidToken,ValueError):
            r='No verified reply. Check the target before repeating. Close the receiver to lock.'
        print(r,flush=True)
        if not out.full():out.put(r)
if __name__=='__main__':
    try:
        if sys.argv[1]=='receive':receiver()
        elif sys.argv[1]=='send':sender()
    except grpc.RpcError as e:print('Game API:',e.code().name,'Check version, settings, passphrase and game connection.')
    except (ValueError,InvalidToken,OSError) as e:print('Check IP, pairing code, port and receiver.',type(e).__name__)
    except (KeyboardInterrupt,EOFError):pass

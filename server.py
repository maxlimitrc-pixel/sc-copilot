import json, socket, secrets, webbrowser, threading, sys, subprocess, urllib.request, re
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(__file__).parent
page=(root/'bridge.html').read_bytes()
import knowledge,companion
knowledge.install()
from sensor import signature
import time,collections
key=secrets.token_hex(8)
sensor_key=secrets.token_hex(8)
reading=None
main_reading=None
main_key=secrets.token_hex(8)
pending=None
receipt=None
nonces=collections.deque(maxlen=2048)
gate=threading.Lock()
host='127.0.0.1:8741'
state=b'null'
hotkey_at=0
def hotkey():
    import ctypes
    from ctypes import wintypes
    global hotkey_at
    user=ctypes.windll.user32
    if not user.RegisterHotKey(None,1,0x4003,0x78):
        print("Ctrl+Alt+F9 unavailable. Use Talk.");return
    print("Ctrl+Alt+F9 enabled. Use one bridge tab. Close this console to disable.")
    try:
        msg=wintypes.MSG()
        while user.GetMessageW(ctypes.byref(msg),None,0,0)>0:
            if msg.message==0x312:hotkey_at=time.monotonic()
    finally:user.UnregisterHotKey(None,1)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,kind='application/json',code=200,sign=False):
        self.send_response(code)
        if sign:self.send_header("X-Sign",signature(sensor_key if sign is True else sign,data))
        for k,v in [('Content-Type',kind),('Cache-Control','no-store'),('X-Frame-Options','DENY'),('Content-Length',str(len(data)))]:self.send_header(k,v)
        self.end_headers()
        self.wfile.write(data)
    def local(self):
        return self.client_address[0]=='127.0.0.1' and self.headers.get('Host')==host
    def do_GET(self):
        global hotkey_at
        if self.path=='/hotkey' and self.local() and self.headers.get('X-Bridge')=='1':
            with gate:
                start=hotkey_at>0 and time.monotonic()-hotkey_at<1.8
                hotkey_at=0
            return self.send(json.dumps(dict(start=start,enabled='--hotkey' in sys.argv)).encode())
        if self.path=='/':return self.send(page,'text/html; charset=utf-8')
        if self.path=='/state' and secrets.compare_digest(self.headers.get('X-Key','').encode(),key.encode()):return self.send(state)
        if self.path in ('/readings','/main') and (self.local() or secrets.compare_digest(self.headers.get('X-Key','').encode(),key.encode())):
            item=reading if self.path=="/readings" else main_reading
            return self.send(json.dumps(dict(item[1],receipt=receipt) if item and time.monotonic()-item[0]<4 else None).encode())
        self.send_error(403)
    def do_POST(self):
        global state,reading,pending,receipt,main_reading
        if self.path in ('/sensor','/main-sensor'):
            if '--demo' in sys.argv:return self.send_error(403)
            main=self.path=='/main-sensor'
            pairing=main_key if main else sensor_key
            if main and self.client_address[0]!='127.0.0.1':return self.send_error(403)
            try:
                n=int(self.headers['Content-Length'])
                if not 1<=n<=196608:return self.send_error(413)
                data=self.rfile.read(n)
                if not secrets.compare_digest(signature(pairing,data),self.headers.get('X-Sign','')):return self.send_error(403)
                obj=json.loads(data)
                if not isinstance(obj['values'],dict) or type(obj['demo'])!=bool:raise ValueError
                with gate:
                    if obj['nonce'] in nonces:return self.send_error(409)
                    nonces.append(obj['nonce'])
                    now=time.monotonic()
                    packet=(now,dict(demo=obj['demo'],values=obj['values'],raw=obj.get('raw',{}),armed=not main and obj.get('armed') is True))
                    if main:
                        main_reading=packet
                        return self.send(json.dumps(dict(nonce=obj['nonce'])).encode(),sign=main_key)
                    reading=packet
                    reply=dict(nonce=obj['nonce'])
                    if pending:
                        ident,order,deadline,training,sent=pending
                        ack=obj.get('ack')
                        if sent and isinstance(ack,list) and len(ack)==2 and ack[0]==ident:
                            receipt=[ident,str(ack[1])[:100]];pending=None
                        elif now>deadline or training!=obj['demo']:
                            receipt=[ident,'Expired or mode changed'];pending=None
                        elif not sent:
                            if training or (reading[1]['armed'] and obj['values'].get('Ship')):
                                reply.update(id=ident,order=order)
                                pending=(ident,order,now+6,training,True)
                            else:receipt=[ident,'Blocked'];pending=None
                return self.send(json.dumps(reply).encode(),sign=True)
            except Exception:return self.send_error(400)
        if not self.local() or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Bridge')!='1':return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<=n<=100000:return self.send_error(413)
            data=self.rfile.read(n)
            obj=json.loads(data)
            if self.path=='/lights':
                if '--demo' in sys.argv:
                    receipt=[secrets.token_hex(8),'Simulated only']
                    return self.send(json.dumps(receipt[0]).encode())
                with gate:
                    now=time.monotonic()
                    if obj not in ('ship lights on','ship lights off') or not reading or now-reading[0]>2 or (pending and now<pending[2]):return self.send_error(409)
                    d=reading[1]
                    if not d['demo'] and not (d['armed'] and d['values'].get('Ship')):return self.send_error(403)
                    ident=secrets.token_hex(8)
                    pending=(ident,obj,now+2,d['demo'],False)
                    return self.send(json.dumps(ident).encode())
            if self.path=='/state':
                state=data
                return self.send(b'true')
            if self.path=='/ask':return self.send(json.dumps(companion.respond(obj)).encode())
            if self.path=='/catalog':return self.send(json.dumps(knowledge.stats()).encode())
            if self.path=='/mic':
                script="""Add-Type -AssemblyName System.Speech -ErrorAction Stop
                $s=New-Object System.Speech.Recognition.SpeechRecognitionEngine
                $s.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
                $s.SetInputToDefaultAudioDevice()
                $s.Recognize([TimeSpan]::FromSeconds(7)).Text"""
                result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=18)
                return self.send(json.dumps(result.stdout.decode(errors='replace').strip()).encode())
            self.send_error(404)
        except Exception:self.send_error(503)
if __name__=='__main__':
    lan='--demo' not in sys.argv and ('--lan' in sys.argv or ('--test' not in sys.argv and input('Enable sensor and mirror on trusted private LAN? [y/N] ').lower()=='y'))
    srv=ThreadingHTTPServer(('0.0.0.0' if lan else '127.0.0.1',8741),Handler)
    print('Bridge  http://'+host)
    print('Sensor pairing code  '+sensor_key,flush=True)
    print('Main PC local sensor code  '+main_key,flush=True)
    if lan:
        for ip in set(socket.gethostbyname_ex(socket.gethostname())[2]):print('PC 2   http://'+ip+':8741/#'+key,flush=True)
    if '--demo' in sys.argv:
        def train(which):
            global main_reading,reading
            import math
            while True:
                t=time.monotonic()
                values=dict(Ship='Training flagship' if which else 'Training ship',Hull=98 if which else 94,Shields=47 if which else round(75+20*math.sin(t/8)),Speed=112,Health=99,Oxygen=88,Pulse=70,Activity='Seated',Marker='Centre / demo',Location='Crusader' if which else 'Hurston',Mode='SCM',Engines=True,Destination='Everus Harbor',ETA=168,Gear='deployed',Mission='Training delivery',Objective='Check cargo',Ping=40)
                packet=(t,dict(demo=True,values=values,raw={},armed=False))
                if which:main_reading=packet
                else:reading=packet
                time.sleep(.7)
        for flag in (True,False):threading.Thread(target=train,args=(flag,),daemon=True).start()
    if '--hotkey' in sys.argv and sys.platform=='win32':threading.Thread(target=hotkey,daemon=True).start()
    if '--test' not in sys.argv:webbrowser.open('http://'+host)
    srv.serve_forever()

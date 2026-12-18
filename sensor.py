"""Telemetry companion. Run on the second PC."""
import time, json, hmac, threading, sys, math, ipaddress, urllib.request, secrets
from pathlib import Path
cache={}
lock=threading.Lock()
def put(label,data):
    with lock:cache[label]=(time.monotonic(),data)

def stream(endpoint='127.0.0.1:2942'):
    import grpc,os
    from telemetry import Frame,flatten,summary
    private=os.getenv("SC_PRIVATE_FIELDS")=="YES"
    with grpc.insecure_channel(endpoint,options=[('grpc.enable_http_proxy',0)]) as channel:
        get=channel.unary_stream('/sc.game.telemetry.v1.GameTelemetryService/TelemetryStream',response_deserializer=Frame.FromString)
        for frame in get(b''):
            raw=dict(flatten(frame,private=private))
            data=summary(raw)
            data.update({'@'+k:x for k,x in raw.items()})
            if data:yield data

def listen():
    while True:
        try:
            for d in stream():
                for k,v in d.items():put(k,v)
        except ImportError:
            print('Missing telemetry packages. Run Setup-Sensor.cmd.');return
        except Exception as e:print('Waiting for game telemetry.',str(e)[:90])
        time.sleep(6)

def locate(image,patch):
    import cv2
    h,w=patch.shape
    if patch.std()<12 or h>image.shape[0] or w>image.shape[1]:return 'Invalid sample'
    scores=cv2.matchTemplate(image,patch,cv2.TM_CCOEFF_NORMED)
    _,peak,_,(x,y)=cv2.minMaxLoc(scores)
    if peak<.84:return 'Lost'
    scores[max(0,y-h):y+h,max(0,x-w):x+w]=-1
    if scores.max()>peak-.06:return 'Ambiguous'
    px=(x+w/2)/image.shape[1]
    return ('Left' if px<.42 else 'Right' if px>.58 else 'Centre')+' / '+str(round(100*peak))+' match score'

def capture():
    import tkinter as tk,cv2,numpy as np
    from PIL import ImageGrab,ImageTk
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.user32.SetProcessDPIAware()
    print('Switch to the game on the primary monitor. Capturing in five seconds.')
    time.sleep(5)
    pic=ImageGrab.grab().convert('L')
    window=tk.Tk();window.title('Drag a tight box over one stable marker. Esc cancels.')
    scale=min(1,1100/pic.width,650/pic.height)
    size=tuple(int(x*scale) for x in pic.size)
    photo=ImageTk.PhotoImage(pic.resize(size))
    canvas=tk.Canvas(window,width=size[0],height=size[1],highlightthickness=0)
    canvas.pack();canvas.create_image(0,0,image=photo,anchor='nw')
    box=canvas.create_rectangle(0,0,0,0,outline='cyan',width=2)
    p=[]
    def begin(e):p[:]=[e.x,e.y]
    def end(e):
        if len(p)==2:p.extend([e.x,e.y]);window.destroy()
    canvas.bind('<Button-1>',begin)
    canvas.bind('<B1-Motion>',lambda e:canvas.coords(box,*p,e.x,e.y) if len(p)==2 else None)
    canvas.bind('<ButtonRelease-1>',end)
    window.bind('<Escape>',lambda e:window.destroy());window.mainloop()
    if len(p)!=4:return
    x,y,z,t=[int(i/scale) for i in p]
    patch=np.asarray(pic)[max(0,min(y,t)):max(t,y),max(0,min(x,z)):max(x,z)].copy()
    if not (10<=min(patch.shape) and max(patch.shape)<=400 and patch.std()>=12):
        print('Invalid marker. Choose a distinct 10-400 pixel crop.');return
    del pic,photo
    print('Tracking locally. Close sensor to end capture.')
    while True:
        put('Marker',locate(np.asarray(ImageGrab.grab().convert('L')),patch))
        time.sleep(.65)

def signature(key,data):
    return hmac.digest(key.encode(),data,'sha256').hex()
LIGHTS={'ship lights on':'v_lights_on','ship lights off':'v_lights_off'}
def trigger(order,endpoint='127.0.0.1:2942'):
    if order not in LIGHTS:return 'Blocked'
    import grpc,readings_pb2 as pb
    service='/sc.game.telemetry.v1.GameTelemetryService/'
    with grpc.insecure_channel(endpoint,options=[('grpc.enable_http_proxy',0)]) as channel:
        def call(name,body,typ):
            return channel.unary_unary(service+name,response_deserializer=typ.FromString)(body,timeout=1)
        allowed=call('ListTriggerableActions',b'',pb.Capabilities)
        if LIGHTS[order] not in {x.action_name for x in allowed.actions}:return 'Not on game action list'
        cmd=pb.Command(action_name=LIGHTS[order])
        res=call('TriggerGameAction',cmd.SerializeToString(),pb.Result)
        return {1:'Accepted by game',2:'Unknown action',3:'Inactive mode',4:'Rate limited',5:'Failed',6:'Hold denied',7:'Filtered'}.get(res.status,'Unknown result')

def run():
    main='--main' in sys.argv
    ip='127.0.0.1' if main else str(ipaddress.IPv4Address(input('Command PC IPv4 address (Enter for same PC): ').strip() or '127.0.0.1'))
    key=input('Main PC local sensor code: ' if main else 'Sensor pairing code from command console: ').strip().lower()
    demo=input('D for demo or Enter for live readings: ').strip().lower()=='d'
    armed=False
    if not demo:
        armed=not main and input('Optional ship lights only. Check game rules first. Type LIGHTS to allow for this session or Enter for read-only: ').strip()=='LIGHTS'
        threading.Thread(target=listen,daemon=True).start()
        if not main and input('Track one HUD marker by capturing the primary screen locally? [y/N] ').lower()=='y':
            threading.Thread(target=capture,daemon=True).start()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    last=None;ack=None
    while True:
        t=time.monotonic()
        with lock:values={k:v for k,(ts,v) in cache.items() if t-ts<3}
        if demo:values={'Ship':'Training ship','Shields':round(75+20*math.sin(t/8)),'Hull':94,'Speed':112,'Health':99,'Oxygen':88,'Pulse':70,'Activity':'Seated','Marker':'Centre / demo'}
        if demo:
            values.update({'Gear':'deployed','Engines':True,'Mode':'SCM','Seat role':'pilot','Hydrogen raw':0.74,'Quantum fuel raw':0.43,'Location':'Stanton, Hurston' if not main else 'Stanton, Crusader','Destination':'Everus Harbor','ETA':168,'Outside':21,'Mission':'Training delivery','Objective':'Check cargo','Decoy':20,'FPS':62,'Ping':41,'@vehicle.state.flight.state.gear':'deployed','@actor.state.crew_role':'pilot'})
            if main:values.update({'Ship':'Training flagship','Shields':47,'Health':98})
        raw={k[1:]:values.pop(k) for k in list(values) if k.startswith('@')}
        data=json.dumps(dict(demo=demo,values=values,raw=raw,armed=armed,ack=ack,nonce=secrets.token_hex(12))).encode()
        try:
            req=urllib.request.Request('http://'+ip+(':8741/main-sensor' if main else ':8741/sensor'),data,{'X-Sign':signature(key,data)})
            with opener.open(req,timeout=3) as resp:
                packet=resp.read(4096)
                if not hmac.compare_digest(signature(key,packet),resp.headers.get('X-Sign','')):raise ValueError('Invalid reply')
            reply=json.loads(packet)
            if reply['nonce']!=json.loads(data)['nonce']:raise ValueError('Wrong reply')
            order=reply.get('order')
            if not main and order and order in LIGHTS:
                if demo:result='Simulated only'
                elif not armed or 'Ship' not in values or time.monotonic()-t>2:result='Blocked'
                else:
                    try:result=trigger(order)
                    except Exception:result='Game action service unavailable or timed out'
                ack=[reply['id'],result]
                print(order,result,flush=True)
            msg='Demo connected' if demo else 'Sending '+', '.join(sorted(values)) if values else 'Connected, waiting for data'
        except Exception as e:msg='Connection failed. Check code and address. '+str(e)
        if msg!=last:print(msg,flush=True);last=msg
        time.sleep(.75)
if __name__=='__main__':run()

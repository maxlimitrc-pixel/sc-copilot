from live import *
from concurrent.futures import ThreadPoolExecutor
import tempfile
calls=[]
def check_auth(ctx):
    if dict(ctx.invocation_metadata()).get('authorization')!='Bearer demo':ctx.abort(grpc.StatusCode.UNAUTHENTICATED,'')
def listing(data,ctx):
    check_auth(ctx)
    return pb.Capabilities(actions=[pb.Command(action_name='v_lights_on')]).SerializeToString()
def trigger(data,ctx):
    check_auth(ctx);calls.append(pb.Command.FromString(data).action_name)
    return pb.Result(status=1).SerializeToString()
server=grpc.server(ThreadPoolExecutor(3))
server.add_generic_rpc_handlers([grpc.method_handlers_generic_handler(SERVICE.strip('/'),{'ListTriggerableActions':grpc.unary_unary_rpc_method_handler(listing),'TriggerGameAction':grpc.unary_unary_rpc_method_handler(trigger)})])
port=server.add_insecure_port('127.0.0.1:0');server.start()
endpoint='127.0.0.1:'+str(port)
assert 'UNAUTHENTICATED' in Game('bad',endpoint).execute('check')
game=Game('demo',endpoint)
cipher=Fernet(Fernet.generate_key())
def test(q):
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));s.listen()
        def run():
            c,_=s.accept()
            with c:serve_one(c,cipher,game)
        t=threading.Thread(target=run);t.start()
        result=send('127.0.0.1',cipher,q,s.getsockname()[1]);t.join()
        return result
assert 'Read only' in test('lights on')
game.armed=True
assert 'absent' in test('gear up')
assert 'accepted' in test('lights on')
assert 'Too soon' in test('lights on')
assert 'locked' in test('lock')
assert 'Read only' in test('lights on')
assert calls==['v_lights_on']
assert 'Unknown' in send('',cipher,'shoot')
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'inbox';p.write_bytes(b'lights on\n');it=commands(p);next(it)
    with p.open('ab') as f:f.write(b'check\r\n')
    assert next(it)=='check'
    with p.open('ab') as f:f.write(b'gear up\nlock\n')
    assert next(it)=='lock'
    it.close()
server.stop(0).wait()
print('Passed local gRPC, pairing, single submission, read-only, refusal, cooldown, lock, history and batch lock.')
import numpy as np
from PIL import Image
from unittest.mock import patch
data=np.random.default_rng(15).integers(0,255,(140,340),dtype='uint8')
game.visual=True;game.patches={'party':np.repeat(data[40:70,10:40,None],3,axis=2)}
with patch('look.game',return_value=1),patch('PIL.ImageGrab.grab',side_effect=lambda:Image.fromarray(data)):
    assert 'Left' in test('find party')
    data[40:70,220:250]=game.patches['party'][:,:,0]
    assert 'uncertain' in test('find party')
    data[:]=0
    assert 'not found' in test('find party')
    assert 'only' in test('gear up')
print('Visual checks passed.')
for side in ['Left','Centre','Right']:
    assert named_alert('Possible party icon, screen '+side+'. Identity unknown.')=='Scout Marker '+side
assert named_alert('party icon uncertain. Verify visually.')=='Scout Marker Uncertain'
assert named_alert('party icon not found in view.')=='Scout Marker Lost'
assert named_alert('gear up') is None
print('Passed five named VoiceAttack decisions and rejection of unrelated text.')
# Exercise actual streaming, including stale data, under local fake server
from wire_pb2 import T41
def frames(req,ctx):
    check_auth(ctx)
    frame=T41()
    frame.f3.f2.f7.f8=5
    frame.f3.f2.f13.f4.f2='Seraphim'
    frame.f3.f2.f13.f5=25
    frame.f8.f1=True
    frame.f4.f4.add().f3=True
    for seq in (42,43):
        frame.f1.f1=seq
        yield frame.SerializeToString()
    time.sleep(1.6)
server=grpc.server(ThreadPoolExecutor(2))
server.add_generic_rpc_handlers([grpc.method_handlers_generic_handler(SERVICE.strip('/'),{'TelemetryStream':grpc.unary_stream_rpc_method_handler(frames)})])
port=server.add_insecure_port('127.0.0.1:0');server.start()
game=Game('demo','127.0.0.1:'+str(port));game.data_only=True
game.reports=reports.Reports(game)
for _ in range(50):
    if game.reports.sample:break
    time.sleep(.02)
assert 'major' in test('proximity report')
assert 'Seraphim' in test('navigation report')
assert '1 ready' in test('turret report')
assert 'Read only' in test('gear up')
time.sleep(1.1)
assert 'stale' in test('navigation report')
server.stop(0).wait()
# Distinguish identical shapes in different colours, even on the same side
icon=np.zeros((20,20,3),dtype='uint8')
icon[4:16,4:16,0]=255
a=np.zeros((160,400,3),dtype='uint8')
a[10:30,10:30]=icon
b=a.copy();b[10:30,10:30]=icon[:,:,::-1]
assert look.position(b,icon)[0]=='Lost'
b[100:120,10:30]=icon
with patch('look.game',return_value=1),patch('PIL.ImageGrab.grab',side_effect=[Image.fromarray(a),Image.fromarray(b)]):
    assert 'uncertain' in look.report({'party':icon},'party')
print('PASS authenticated stream reports, stopped stream, colour and same-side mismatches')
import affiliation as af
def badge(i,n):
    rng=np.random.default_rng(n)
    x=rng.integers(0,15,(40,40,3),dtype=np.uint8)
    if i<3:x[7:30,7:30,i]=240
    else:x[2:8,:,1]=220
    return x
refs=[(l,badge(i,n)) for i,l in enumerate(af.LABELS) for n in (1,2)]
model=af.Model(refs)
assert [model.predict(badge(i,3)) for i in range(4)]==list(af.LABELS)
assert model.predict(np.zeros((40,40,3),'uint8'))=='unknown'
assert af.Model(refs+[('hostile',badge(0,1))]).predict(badge(0,1))=='unknown'
with tempfile.TemporaryDirectory() as folder:
    home=Path(folder)
    (home/'region.json').write_text('{"size":[40,40],"box":[0,0,40,40]}')
    with patch('affiliation.load',return_value=refs),patch('affiliation.capture',side_effect=[Image.fromarray(badge(i,4)) for i in [0,2,0]]):
        assert 'unknown' in af.classify(home)
print('PASS synthetic badge comparisons, blank image, conflicting references, changing target')
game=Game('unused');game.va='VoiceAttack.exe';game.armed=True;game.keymode=False
with patch('live.subprocess.Popen') as run:
    test('pilot ground step forward')
    run.assert_called_once_with(['VoiceAttack.exe','-command','Practice Pilot ground step forward'],shell=False)
    game.keymode=True;game.last=-100
    with patch('look.game',return_value=0):assert 'front' in test('pilot space rise')
    with patch('look.game',return_value=1):
        assert 'Requested' in test('pilot flight toggle gear')
        assert 'Busy' in test('pilot flight toggle gear')
        test('lock');assert 'locked' in test('pilot space brake')
    assert run.call_count==2
print('Passed paired relay test with mocked VoiceAttack, practice naming, foreground, cooldown and lock.')
assert 'Unable to follow alex' in feedback('pilot follow alex')
assert 'No firing' in feedback('pilot attack all visible npcs')
assert all(feedback(q) is None for q in PILOT)
assert len(PILOT)==74
print('Passed acknowledgement routing for all phrases and unsupported requests.')

from telemetry import Frame,flatten
import time, threading
import grpc
QUERIES={'proximity report','navigation report','turret report'}
def describe(q,v):
    if q=='proximity report':
        s=v.get('vehicle.state.annunciators.prox')
        if not s or s=='unspecified' or s.startswith('code'):return 'Proximity data unavailable.'
        if s.startswith(('minor','major')):return 'Proximity warning. '+s+'. Check flight path.'
        return 'Proximity indicator '+s+'. Clearance unknown.'
    if q=='navigation report':
        nav='vehicle.state.quantum_travel.'
        flight='vehicle.state.flight.instruments.'
        fields=[('Heading',flight+'heading',''),('Radar altitude',flight+'radar_altitude',''),('Quantum state',nav+'state',''),('Destination',nav+'destination.display_name',''),('Remaining',nav+'remaining_distance_m',' metres'),('ETA',nav+'eta_seconds',' seconds')]
        return '. '.join(k+' '+str(v[path])[:60]+unit for k,path,unit in fields if path in v and v[path]!='unspecified') or 'Navigation data unavailable.'
    if q=='turret report':
        if v.get('actor.state.operator_mode')!='turret' and not any(k.startswith('turret.') for k in v):
            return 'No active turret confirmed.'
        out=['Turret detected']
        if 'turret.light_amplification' in v:out.append('Light amplification '+('on' if v['turret.light_amplification'] else 'off'))
        if 'weapons.preset_name' in v:out.append('Preset '+str(v['weapons.preset_name'])[:60])
        ready=[value for k,value in v.items() if k.startswith('weapons.weapons[') and k.endswith('.ready_to_fire')]
        if ready:out.append(str(sum(ready))+' ready of '+str(len(ready))+' reporting')
        else:out.append('Readiness unknown')
        return '. '.join(out)+'.'
class Reports:
    def __init__(self,game):
        self.game=game;self.sample=None;self.problem='Waiting for fresh game data.'
        threading.Thread(target=self.run,daemon=True).start()
    def run(self):
        last=None
        try:
            call=self.game.channel.unary_stream('/sc.game.telemetry.v1.GameTelemetryService/TelemetryStream',response_deserializer=Frame.FromString)
            for msg in call(b'',metadata=self.game.meta):
                if not msg.HasField('f1') or not msg.f1.HasField('f1'):continue
                seq=msg.f1.f1
                if last is not None and seq>last:self.sample=(time.monotonic(),msg)
                elif seq!=last:self.sample=None
                last=seq
        except grpc.RpcError as e:self.problem='Stream '+e.code().name+'. Restart receiver.'
        except Exception:self.problem='Unsupported telemetry format.'
        finally:self.sample=None
    def answer(self,q):
        sample=self.sample
        if sample is None:return self.problem
        if time.monotonic()-sample[0]>1:return 'Telemetry stale. No report.'
        return describe(q,dict(flatten(sample[1])))

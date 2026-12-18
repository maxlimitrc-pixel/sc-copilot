"""Read populated fields only. Wire numbers are community observations, not a stable API."""
import json,math,os,re
from pathlib import Path
from wire_pb2 import T41 as Frame
catalog=json.loads(Path(__file__).with_name("fields.json").read_text())
hidden={'player_name','name_private','shard_name','shard_id','uec_balance','contract_id','crime_stat','id','name_vehicle'}
def flatten(msg,path='',private=False):
    mapping=catalog['labels'][msg.DESCRIPTOR.name]
    for desc,val in msg.ListFields():
        name,enum=mapping[str(desc.number)]
        if not private and (name in hidden or (path=='vehicle.state.' and name=='name')):continue
        for idx,item in enumerate(val if desc.is_repeated else (val,)):
            if idx>=64:break
            label=path+name+(f'[{idx+1}]' if desc.is_repeated else '')
            if desc.message_type:yield from flatten(item,label+'.',private)
            elif enum:yield label,enum.get(str(item),f'code {item}')
            elif isinstance(item,float):
                if math.isfinite(item) and abs(item)<1e25:yield label,round(item,5)
            elif isinstance(item,str):
                if item.strip():yield label,item[:180]
            else:yield label,item

def summary(v):
    out={}
    def project(prefix,fields):
        for key,title in fields.items():
            if prefix+key in v:out[title]=v[prefix+key]
    ship='vehicle.state.'
    flight=ship+'flight.instruments.'
    project(ship,{'class_name':'Ship','manufacturer':'Maker','type':'Type','master_mode.mode':'Mode','lights_enabled':'Lights','flight.state.gear':'Gear','flight.state.vtol':'VTOL','flight.state.is_landed':'Landed','doors.open_state':'Doors','doors.lock_state':'Locks','master_mode.spooled':'Spooled'})
    if 'Ship' in out:out['Ship']=out['Ship'].replace('_',' ')
    project(flight,{'speed':'Speed','altitude':'Altitude','radar_altitude':'Radar altitude','heading':'Heading','hydrogen_fuel':'Hydrogen raw','quantum_fuel':'Quantum fuel raw','boost.reserves':'Boost raw','boost.engaged':'Boost','vertical_speed_indicator':'Vertical speed','atmospheric_density':'Density'})
    project(ship+'power.',{'powerplants':'Plants','engines':'Engines','weapons':'Weapons','coolers':'Coolers','life_support':'Life support','sensors':'Sensors','shield_generators':'Shield generators','shield_emitters':'Emitters','gravity_generators':'Gravity generators'})
    project(ship+'quantum_travel.',{'state':'Travel','destination.display_name':'Destination','eta_seconds':'ETA','remaining_distance_m':'Remaining','spool_ratio':'Spool ratio','calibration_ratio':'Calibration ratio'})
    project('actor.state.',{'locomotion':'Activity','crew_role':'Seat role','seat_name':'Seat','operator_mode':'Operator','location.jurisdiction.display_name':'Jurisdiction','location.armistice_zone':'Armistice','uec_balance':'Balance','crime_stat':'Crime stat'})
    if 'Activity' in out:out['Activity']=out['Activity'].capitalize()
    project('actor.environment.',{'external_temperature':'Outside','ambient_radiation_rate':'Radiation','breathable_atmosphere':'Breathable'})
    project('actor.vitals.',{'heart_rate':'Pulse','gravity':'Gravity','pressure':'Pressure','intoxication_level':'Intoxication','body_temperature.current':'Body temperature raw'})
    project('actor.state.tracked_contract.details.',{'title':'Mission','giver_name':'Giver','current_objective.text':'Objective','objectives_completed':'Completed','objectives_total':'Total'})
    project('game.debug.',{'fps':'FPS','server.fps':'Server FPS','gpu_ms':'GPU','network.ping_ms':'Ping','network.packet_loss_percent':'Loss','vram.used_mb':'VRAM','vram.budget_mb':'Budget'})
    project('weapons.',{'preset_name':'Preset','settings.gimbals_locked':'Gimbals locked','settings.staggered_fire':'Staggered fire'})
    for key,name in [('health','Health'),('oxygen','Oxygen'),('hunger','Hunger gauge'),('thirst','Thirst gauge')]:
        k='actor.vitals.'+key+'.'
        if k+'current' in v and 0<v.get(k+'max',0) and 0<=v[k+'current']<=v[k+'max']:out[name]=round(100*v[k+'current']/v[k+'max'],1)
    for name,k in [('Hull','health'),('Shields','shields.level')]:
        if 0<=v.get(ship+k,-1)<=1:out[name]=round(100*v[ship+k],1)
    faces=[(val,k.split('[')[-1][:-1]) for k,val in v.items() if k.startswith(ship+'shields.faces[') and 0<=val<=1]
    if faces:
        val,num=min(faces);out['Lowest reported face']=f'{num} at {val*100:.1f}%'
    for prefix,name in [('actor.state.location.hierarchy[','Location'),('weapons.weapons[','Loadout'),('events.events[','Event')]:
        vals=[str(x) for k,x in v.items() if k.startswith(prefix) and k.endswith(('.display_name','.name','.type'))]
        if vals:out[name]=', '.join(vals)[:200]
    for k,x in v.items():
        if k.startswith('weapons.countermeasures[') and k.endswith('.amount'):
            title=v.get(k[:-6]+'type')
            if title in ('decoy','noise'):out[title.title()]=x
    alarms=[k.split('.')[-1]+' '+str(x) for k,x in v.items() if '.annunciators.' in k and ('major' in str(x) or 'minor' in str(x))]
    if alarms:out['Warnings']=', '.join(alarms)
    return out

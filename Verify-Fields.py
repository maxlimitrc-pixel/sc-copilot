"""Local synthetic decoder check. No game, credentials or network required."""
from telemetry import Frame,flatten,summary,catalog
import csv,sys
from pathlib import Path
def fill(node,path='',wire=''):
    for field in node.DESCRIPTOR.fields:
        name,enum=catalog['labels'][node.DESCRIPTOR.name][str(field.number)]
        key=path+name+('[1]' if field.is_repeated else '')
        ident=wire+str(field.number)
        if field.message_type:
            child=getattr(node,field.name)
            yield from fill(child.add() if field.is_repeated else child,key+'.',ident+'.')
        else:
            value={field.TYPE_STRING:'Sample',field.TYPE_BOOL:True,field.TYPE_FLOAT:1.0,field.TYPE_DOUBLE:1.0}.get(field.type,1)
            if field.is_repeated:getattr(node,field.name).append(value)
            else:setattr(node,field.name,value)
            yield [key,ident,' / '.join(enum.values()) if enum else 'scalar']
if __name__=='__main__':
    frame=Frame()
    paths=list(fill(frame))
    frame=Frame.FromString(frame.SerializeToString())
    default=dict(flatten(frame))
    extended=dict(flatten(frame,private=True))
    assert {x[0] for x in paths}==set(extended)
    assert 'actor.state.player_name' not in default and 'actor.state.uec_balance' not in default
    shown=summary(default)
    assert shown['Shields']==100 and shown['Activity']=='On foot' and shown['Health']==100
    assert summary({})=={}
    print(len(paths),'leaf paths;',len(default),'included by default;',len(shown),'summary measurements in the synthetic full frame')
    if '--csv' in sys.argv:
        with Path(__file__).with_name('Field-Guide.csv').open('w',newline='',encoding='utf-8-sig') as f:
            w=csv.writer(f)
            w.writerow(['Field path (1 is the first repeated entry)','Wire number path','Values or data class','Sent by default if available'])
            for key,n,enum in paths:w.writerow([key,n,enum,'Yes' if key in default else 'No'])

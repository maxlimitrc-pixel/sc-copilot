import csv,uuid,xml.etree.ElementTree as E,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
codes={**{k:ord(k.upper()) for k in 'abcdefghijklmnopqrstuvwxyz0123456789'},'space':32,'left':37,'up':38,'right':39,'down':40,'tab':9,'lctrl':162,'rctrl':163,'lshift':160,'lalt':164,'ralt':165,**{'f'+str(n):111+n for n in range(1,13)}}
def rows():
    with (ROOT/'Default-Controls.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def obj(parent,name,**values):
    node=E.SubElement(parent,name)
    for k,v in values.items():E.SubElement(node,k).text=str(v)
    return node
def make(records,practice,folder):
    mode='Practice' if practice else 'Keys'
    root=E.Element('Profile',{'xmlns:xsi':'http://www.w3.org/2001/XMLSchema-instance','xmlns:xsd':'http://www.w3.org/2001/XMLSchema'})
    E.SubElement(root,'Id').text=str(uuid.uuid4());E.SubElement(root,'Name').text='Nova Pilot '+mode
    commands=E.SubElement(root,'Commands')
    for row in records:
        phrase,key,duration=row['Phrase'],row['Key'],int(row['Milliseconds'])
        assert 0<duration<=1500
        cmd=obj(commands,'Command',Id=uuid.uuid4(),CommandString=('Practice '+phrase if practice else phrase))
        act=obj(E.SubElement(cmd,'ActionSequence'),'CommandAction',PairingSet='false',Ordinal=0,IndentLevel=0,Id=uuid.uuid4(),ActionType='WriteToLog' if practice else 'PressKey',Duration='0' if practice else duration/1000,Delay=0)
        keys=E.SubElement(act,'KeyCodes')
        if practice:E.SubElement(act,'Context').text=f'{phrase} | {key.upper()} | {duration} ms'
        else:
            for k in key.split('+'):E.SubElement(keys,'unsignedShort').text=str(codes[k])
        for k,v in dict(X=0,Y=0,InputMode=0).items():E.SubElement(act,k).text=str(v)
        reply=obj(cmd.find('ActionSequence'),'CommandAction',PairingSet='false',Ordinal=1,IndentLevel=0,Id=uuid.uuid4(),ActionType='Say',Duration=0,Delay=0)
        E.SubElement(reply,'KeyCodes')
        E.SubElement(reply,'Context').text=('Practice. ' if practice else 'Input requested. ')+phrase[6:]+'.'
        for k,v in dict(X=100,Y=0,InputMode=0).items():E.SubElement(reply,k).text=str(v)
        for k,v in dict(Async='false',Enabled='true',UseShortcut='false',keyPassthru='true',UseSpokenPhrase='true',RepeatNumber=1,RepeatType=0,CommandType=0,SourceProfile='00000000-0000-0000-0000-000000000000',Confidence=0).items():E.SubElement(cmd,k).text=str(v)
    E.SubElement(root,'ExportVAVersion').text='1.5.5.4'
    E.indent(root);path=folder/('Nova-Pilot-'+mode+'.vap')
    E.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
    again=E.parse(path).findall('Commands/Command')
    assert len(again)==len(records)==len(set(c.findtext('CommandString') for c in again))
    for row,cmd in zip(records,again):
        assert [a.findtext('ActionType') for a in cmd.findall('ActionSequence/CommandAction')]==['WriteToLog' if practice else 'PressKey','Say']
        assert [int(t.text) for t in cmd.findall('.//unsignedShort')]==([] if practice else [codes[k] for k in row['Key'].split('+')])
if __name__=='__main__':
    records=rows();folder=ROOT
    if len(sys.argv)>1:
        data=Path(sys.argv[1]).read_bytes()
        if len(data)>12000000 or b'<!DOCTYPE' in data.replace(b'\0',b'').upper():raise ValueError('Expected plain defaultProfile.xml')
        tree=E.fromstring(data)
        maps={}
        for m in tree.iter('actionmap'):
            for a in m.findall('action'):
                bind=a.find('keyboard')
                maps[m.get('name'),a.get('name')]=(bind.get('input','') if bind is not None else a.get('keyboard','')).lower().strip()
        if not maps:raise ValueError('Use the full keyboard defaultProfile.xml.')
        folder=ROOT/'Local';folder.mkdir(exist_ok=True)
        valid=[]
        with (folder/'Changes.txt').open('w') as f:
            for r in records:
                key=maps.get((r['ActionMap'],r['Action']),'')
                if key!=r['Key']:
                    print('Skipped',r['Phrase'],r['Key'],'vs',key or 'absent',file=f)
                else:valid.append(r)
        records=valid
        if not records:
            for path in folder.glob('Nova-Pilot-*.vap'):path.unlink()
            raise ValueError('No matches. Check the source.')
    for practice in (True,False):make(records,practice,folder)
    print('Verified',len(records),'entries per XML file.',folder)

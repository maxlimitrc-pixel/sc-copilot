"""Grounded follow-ups, optional Wiki article search and mining calculations."""
import re,time,json,urllib.request,urllib.parse,math
from pathlib import Path
import knowledge as k
heads=json.loads((Path(__file__).with_name('lasers.json')).read_text())
def numbers(text):
    small='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
    vals={v:i for i,v in enumerate(small)}
    vals.update({v:10*i for i,v in enumerate('zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split())})
    pattern=r'\b(?:'+('|'.join(vals))+'|hundred|thousand)'+r'(?:[ -]+(?:'+('|'.join(vals))+'|hundred|thousand))*\\b'
    def parse(m):
        acc=n=0
        for word in re.split('[ -]+',m[0]):
            if word=='thousand':acc+=max(n,1)*1000;n=0
            elif word=='hundred':n=max(n,1)*100
            else:n+=vals[word]
        return str(acc+n)
    return re.sub(pattern,parse,text)
def clean(q):
    q=re.sub(r'(?<=\d),(?=\d{3}\b)','',q.lower().strip())
    q=re.sub(r'^(?:nova |copilot |co pilot |ask )+','',q)
    q=re.sub(r'[^a-z0-9. %-]',' ',q).strip(' .')
    q=re.sub(r'\bquant(?:a|u)nium\b','quantainium',q)
    q=re.sub(r'\bmark (?:two|2)\b','mk ii',q)
    q=re.sub(r'\b(?:attrition|helix|impact) (one|two|three|four|five|six)\b',lambda m:numbers(m[0]),q)
    return re.sub(r'\s+',' ',q)
def calc(q):
    if not re.search(r'\b(break|crack|fracture|rock|head|heads|laser|lasers)\b',q):return
    if re.search(r'\b(buy|purchase|sell|rent|shop)\b',q):return
    q=numbers(q)
    if not re.search(r'\b(break|crack|fracture|rock|mass|kg|resistance)\b',q):return
    if re.search(r'\b(modules?|gadgets?|rieger|surge|sabir|multiple lasers)\b',q):
        return dict(text='I can estimate one unmodified laser at a time. Please give mass and base resistance without modules or gadgets.',hits=[])
    mass=re.search(r'(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*(k\b|thousand\b)?(?=\s|$)',re.sub(r'(\d)kg\b',r'\1 kg',q))
    vals=list(re.finditer(r'(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*(k\b)?(?=\s|%|kg|$)',q))
    large=next((a for a in vals if float(a[1])>=100 or a[2]),None)
    if not large:return dict(text='What are the mass in kilograms and base resistance in percent?',hits=[])
    m=float(large[1])*(1000 if large[2] else 1)
    if m>1e8:return dict(text='Please check the rock mass.',hits=[])
    if re.search(r'(?:-|minus )\d',q) and not re.search(r'(?:klein|hofstede)-s',q):return dict(text='Please check the numbers. Use nonnegative resistance.',hits=[])
    r=re.search(r'(\d+(?:\.\d+)?)\s*(?:percent|%|(?:base |adjusted )?resistance)',q) or re.search(r'resistance (?:of |is )?(\d+(?:\.\d+)?)',q)
    if r:res=float(r[1])
    elif len(vals)==2 and vals[0] is large and re.fullmatch(r'(?:rock|break) [\d.]+ [\d.]+',q):res=float(vals[1][1])
    else:return dict(text=f'For {m:,.0f} kilograms, what is the base resistance? Say, for example, resistance 25 percent.',hits=[],pending=q)
    if not 0<=res<100:return dict(text='Use a resistance from zero to under one hundred percent.',hits=[])
    adj='adjusted' in q
    matches=[]
    for h in heads:
        family=h['name'].split('-')[0].split()[0].lower().replace('ū','u')
        if re.search(r'\b'+family+r'\b',q):
            number=re.search(family+r'[ -]*(?:mh|s|size )?(ii|i|1|2)\b',q)
            if not number or (1 if number[1] in ['1','i'] else 2)==h['size']:matches.append(h)
    if adj and len(matches)!=1:return dict(text='Adjusted resistance applies to the fitted head. Please name that head and size, or use the unmodified base resistance for a comparison.',hits=[])
    if re.search(r'\b(?:size |s)1\b|prospector',q):allowed=[h for h in heads if h['size']==1 and h['name'] not in ('Pitman','Hyūn S1')]
    elif re.search(r'\b(?:size |s)2\b|\bmole\b',q):allowed=[h for h in heads if h['size']==2]
    elif 'golem' in q:allowed=[h for h in heads if h['name']=='Pitman']
    else:allowed=heads
    if matches:allowed=[h for h in allowed if h in matches]
    if not allowed:return dict(text='I have no matching head in that size class.',hits=[])
    ranked=[]
    for h in allowed:
        effective=res if adj else res*(1+h['mods'].get('resistance',0)/100)
        capacity=5*h['watts']*max(0,1-effective/100)
        ratio=capacity/m
        ranked.append((ratio,h,capacity,effective))
    ranked.sort(key=lambda row:-row[0])
    results=[]
    for ratio,h,cap,effective in ranked:
        verdict='Meets estimate' if ratio>=1 else 'Below threshold'
        if ratio>=1 and m<h['minimum']*5*(1-effective/100):verdict+=' • threshold below minimum power'
        results.append(dict(title=h['name']+' • size '+str(h['size']),body=f"{verdict} • estimated ceiling {cap:,.0f} kg • effective resistance {effective:.1f}% • maximum power {h['watts']} • optimal range {h['optimal']} m",source='Wiki laser data + PeaceFrog estimate',kind='Calculation',url=h['url'],ver=h['version']))
    results+=k.search('laser break power',10,'Mining math')
    best=ranked[0];yes=[t[1]['name'] for t in ranked if t[0]>=1]
    txt=(f"Estimated matches include {', '.join(yes[:3])}." if yes else 'No tested head meets the estimate.')+f" {best[1]['name']} size {best[1]['size']} has an estimated limit of {best[2]:,.0f} kilograms at {best[1]['optimal']} metres. Single stock laser, optimal range."
    return dict(text=txt,hits=results,mode='Estimate • '+str(round(m))+' kg • '+str(res)+'% '+('adjusted' if adj else 'base')+' resistance')
def online(q):
    q=re.sub(r'^(what is|what are|how do i|tell me about|who is|where is|the) ','',q)
    params=dict(action='query',format='json',formatversion=2,generator='search',gsrsearch=q,gsrlimit=3,prop='extracts|info',exintro=1,explaintext=1,exchars=500,exlimit=3,inprop='url')
    url='https://starcitizen.tools/api.php?'+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={'User-Agent':'SC-Copilot/0.4 (local personal Wiki reader)'})
    with urllib.request.urlopen(req,timeout=10) as resp:data=json.loads(resp.read(250000))
    hits=[]
    for x in sorted(data.get('query',{}).get('pages',[]),key=lambda row:row.get('index',999)):
        if not x.get('extract'):continue
        hits.append(dict(title=x['title'],body=x['extract'][:480],url=x.get('fullurl',''),source='Star Citizen Wiki contributors',ver='CC BY-SA • online excerpt',kind='Wiki'))
    if hits:return dict(text='Wiki search, '+hits[0]['title']+'. '+hits[0]['body'][:330],hits=hits,mode='Online Wiki • verify patch')
def targeted(q):
    if re.search(r'\b(best|strongest|recommend|which)\b.*\b(heads?|mining lasers?)\b',q):
        return dict(text='Which ship, rock mass and base resistance? For example, say Prospector break 12000 kilograms at 25 percent resistance.',hits=[])
    if re.search(r'\b(stock|mounted|uses?|equipped|comes? with|on|in|has|have|does)\b',q) and not re.search(r'buy|sell|craft|rent',q):
        for phrase,part in [('quantum drive','QuantumDrive'),('power plant','PowerPlant'),('shield generator','Shield'),('shields','Shield'),('cooler','Cooler'),('radar','Radar'),('turrets','Turret')]:
            if phrase not in q:continue
            with k.connect() as db:
                ships=db.execute("select distinct title from docs where kind='Stock part' order by length(title) desc").fetchall()
                for row in ships:
                    title=row[0];short=re.sub(r'^(RSI|Anvil|Aegis|Crusader|Drake|MISC|Origin|Argo|Esperia|Tumbril|Banu|Mirai) ','',title,flags=re.I)
                    if not re.search(r'\b'+re.escape(short.lower())+r'\b',q):continue
                    raw=db.execute("select * from docs where kind='Stock part' and title=? and body like ?",(title,part+'%')).fetchall()
                    hits=list({x['body']:k.wrap(x) for x in raw}.values())
                    if hits:return dict(text=title+', stock '+phrase+'. '+', '.join(x['body'].split('•')[-1] for x in hits),hits=hits,subject=hits[0]['body'].split('×')[-1].strip() if len(hits)==1 else short)
    m=re.fullmatch(r'(?:value|sell value|how much (?:is|can i sell)) (\d+) (?:scu |units )?(?:of )?([a-z0-9 ]+?)(?: worth| for)?',q)
    if m and 0<int(m[1])<=100000:
        hits=[d for d in k.search('sell '+m[2]) if d['kind'] in ['Sell Commodity','Sell Ore'] and k.tokens(d['title'])==k.tokens(m[2])]
        if hits:
            d=hits[0]
            return dict(text=f"Reported gross value {d['price']*int(m[1]):,.0f} aUEC for {m[1]} SCU of {d['title']}. {d['body']}. Report date {d['ver']}. Demand not verified.",hits=hits)
    if re.search(r'\b(what is|who is|tell me about) wikelo$',q):
        return dict(text='Wikelo is a Banu merchant. The historical 4.7 sheet lists ship trade-ins. Ask Wikelo followed by a ship name for a specific offer.',hits=k.search('Golem',6,'Wikelo'))
    if re.search(r'\b(how to|how do i)\b.*quantum jump',q):
        return dict(text='Do you mean travel inside one system or a jump between systems? Say quantum travel within a system, or gateway jump.',hits=[])
    if q in ['gateway jump','quantum travel within a system']:
        section='6.2' if q=='gateway jump' else '6.4'
        with k.connect() as db:hits=[k.wrap(x) for x in db.execute("select * from docs where kind='Guide' and title like ?",(section+'%',))]
        if hits:return dict(text='Historical guide. '+' '.join(h['body'] for h in hits)[:470],hits=hits)

def respond(req):
    q=clean(str(req['q'])[:260]);topic=clean(str(req.get('topic',''))[:80]);pending=str(req.get('pending',''))[:260]
    if pending and re.fullmatch(r'(?:resistance |base resistance |it is )?[\d.]+(?:%| percent| resistance)?',numbers(q)):
        q=pending+' resistance '+re.search(r'[\d.]+',numbers(q))[0]+' percent'
    if topic and re.search(r'\b(it|its|that ship|that item|that ore|that weapon|this ship)\b',q):
        q=re.sub(r'\b(it|its|that ship|that item|that ore|that weapon|this ship)\b',lambda m:topic,q)
    wiki=q.startswith('wiki ')
    if wiki and not req.get('online'):return dict(text='Online Wiki lookup is off. Enable it before the session or ask without the word Wiki.',hits=[])
    res=(calc(q) or targeted(q)) if not wiki and not req.get('group') and int(req.get('source',-1))<0 else None
    if not res and not wiki:
        res=k.ask(dict(req,q=q))
        if res['hits'] and res['hits'][0]['kind'] in ('Notes','Patch history','Guide') and not req.get('group') and int(req.get('source',-1))<0:
            if 'patch' not in q and res['hits'][0]['kind']=='Patch history':
                res=dict(text='I only found historical patch notes for that. I cannot verify the current answer.',hits=[])
            else:res['text']='Reference notes. '+res['text']

    if req.get('online') and (wiki or (not res['hits'] and 'pending' not in res and not re.search(r'\b(rock|break|crack|scan|resistance|laser)\b',q) and int(req.get('source',-1))<0 and not req.get('group'))):
        try:res=online(q.removeprefix('wiki ')) or res
        except Exception:res=dict(text='The Wiki could not be reached. I have no confirmed answer.',hits=[])
    if not res:res=dict(text='No Wiki match.',hits=[])
    if res['hits']:
        d=res['hits'][0]
        if d['kind'] not in ['Calculation','Directory','Notes','Sheet','Telemetry','Route matrix','Mining math']:
            topic=d['title']
            if d['kind'] in ('Ship','Stock part'):
                topic=re.sub(r'^(RSI|Anvil|Aegis|Crusader|Drake|MISC|Origin|Argo|Esperia|Tumbril|Banu|Mirai) ','',topic,flags=re.I)
            if d['kind']=='Wikelo':topic=topic.removeprefix('Wikelo ')
    return dict(res,topic=res.get('subject',topic))

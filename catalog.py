"""Normalize public structured data. No account, player or contributor records."""
from datetime import datetime,timezone
from collections import Counter
import re
UEX='https://api.uexcorp.space/2.0/'
MARKETS=['terminals','items_prices_all','commodities_prices_all','commodities_raw_prices_all','vehicles_purchases_prices_all','vehicles_rentals_prices_all','refineries_yields']
def txt(v):
    if isinstance(v,dict):return str(v.get('name') or v.get('display_name') or '')
    if isinstance(v,list):return ', '.join(txt(x) for x in v)
    if isinstance(v,bool):return 'yes' if v else 'no'
    return str(v if v!=None else '').strip()
def props(x,keys):
    return ' • '.join(k.replace('_',' ')+' '+txt(x[k]) for k in keys.split() if txt(x.get(k)) not in ('','None','undefined','UNDEFINED'))
def day(ts):
    return datetime.fromtimestamp(int(ts),timezone.utc).date().isoformat() if ts else 'undated'
def place(t):
    return ' / '.join(dict.fromkeys(t[k] for k in 'star_system_name planet_name moon_name city_name space_station_name outpost_name poi_name'.split() if t.get(k)))
def markets(sets,add):
    loc={t['id']:place(t) for t in sets['terminals']}
    for t in sets['terminals']:
        add(3,'Terminal',t.get('displayname') or t['name'],place(t)+' • '+props(t,'type code max_container_size is_available_live is_refinery has_freight_elevator'),UEX+'terminals',day(t['date_modified']))
    for k in MARKETS[1:]:
        for d in sets[k]:
            title=d.get('commodity_name') or d.get('vehicle_name') or d.get('item_name')
            where=' / '.join(filter(None,[d.get('terminal_name'),loc.get(d['id_terminal'])]))
            if k=='refineries_yields':
                add(3,'Yield',title,f"Yield modifier {d['value']}% • {where}",UEX+k,day(d.get('date_modified')));continue
            tag='Gear' if k.startswith('items') else 'Ship' if k.startswith('vehicles') else 'Ore' if '_raw_' in k else 'Commodity'
            for key in ['buy','sell','rent']:
                amount=d.get('price_'+key)
                if amount and amount>0:
                    unit='aUEC/SCU' if tag in ['Commodity','Ore'] else 'aUEC'
                    add(3,key.title()+' '+tag,title,f"{key} {amount:,} {unit} • {where}",UEX+k,day(d.get('date_modified')),amount)
def wiki(kind,d,add):
    url=d.get('web_url') or d.get('link')
    ver=d.get('version') or d.get('game_version') or 'unversioned'
    def put(k,n,b):add(0,k,n,b,url,ver)
    n=d.get('name')
    if kind=='vehicles':
        n=d.get('game_name') or n
        b=' • '.join(filter(None,[props(d,'cargo_capacity ore_capacity crew_stations health shield_hp role career mass_total'), 'crew '+props(d.get('crew') or {},'min max'),'speed m/s '+props(d.get('speed') or {},'scm max boost_forward boost_backward'),props(d.get('agility') or {},'pitch yaw roll'),props(d.get('seating') or {},'crew_stations beds medical_beds escape_pods'),props(d.get('dimension') or {},'length width height')]))
        b=re.sub(r'(cargo capacity|ore capacity) ([0-9.]+)',r'\1 \2 SCU',b)
        put('Ship',n,b)
        eq=Counter()
        def descend(rows,depth=0):
            for port in rows or []:
                if not isinstance(port,dict):continue
                obj=port.get('equipped_item') or {}
                if obj.get('name') and not obj['name'].startswith(('@','PLACEHOLDER')):eq[(port.get('type') or 'Part',obj['name'])]+=1
                if depth<5:descend(port.get('ports') or obj.get('ports') or port.get('children'),depth+1)
        descend(d.get('ports'))
        for (ty,name),num in eq.items():put('Stock part',n,f'{ty} • {num} × {name}')
    elif kind=='missions':
        b=props(d,'mission_giver faction star_systems legality_label reward_min reward_max reward_currency min_standing_name rank_index has_combat has_blueprints has_hauling shareable released work_in_progress time_to_complete_minutes cooldown_seconds')
        b+=' • '+' / '.join(props(x,'faction scope amount') for x in (d.get('reputation_gained') or []) if isinstance(x,dict))
        put('Mission',d.get('title') or d.get('debug_name'),b)
    elif kind=='blueprints':
        ingredients=[]
        for x in d.get('ingredients') or []:
            qty=str(x.get('quantity_scu'))+' SCU' if x.get('quantity_scu')!=None else txt(x.get('quantity'))
            ingredients.append(qty+' '+txt(x.get('name') or x.get('kind')))
        put('Recipe',d.get('output_name') or d['key'],'Ingredients • '+', '.join(ingredients)+' • '+props(d,'craft_time_label is_available_by_default unlocking_missions_count'))
    elif kind=='items':
        b=props(d,'type_label sub_type_label classification_label size grade class manufacturer mass is_craftable is_lootable')
        for ty in ('vehicle_weapon','shield','cooler','power_plant','quantum_drive','mining_laser','missile','armor','fuel_tank','personal_weapon'):
            if isinstance(d.get(ty),dict):b+=' • '+props(d[ty],' '.join(key for key,v in d[ty].items() if type(v) in (int,float)))[:470]
        for mode in (d.get('vehicle_weapon') or {}).get('modes') or []:
            b+=' • '+props(mode,'mode damage_per_second rpm').replace('damage per second','DPS')
        put('Item',n or d.get('class_name'),b)
    elif kind=='commodities':
        put('Material',n,props(d,'kind density_g_per_cc instability resistance volatility signature methods systems is_mineable has_salvage box_sizes_scu'))
        for x in d.get('locations') or []:
            put('Resource site',n,props(x,'name system type parent_name'))
    elif kind=='manufacturers':put('Manufacturer',n,props(d,'code'))
    elif kind=='factions':put('Faction',n,props(d,'faction_type lawful is_npc'))

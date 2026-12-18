"""Read-only HUD badge comparison. Never returns action commands."""
import json,time,ctypes
from pathlib import Path
import numpy as np
from PIL import ImageGrab,Image
import cv2
import look
HOME=Path(__file__).resolve().parent/'Badge'
CLASSES=('friendly','neutral','hostile')
LABELS=CLASSES+('unknown',)
def feature(a):
    a=cv2.resize(a,(40,40),interpolation=cv2.INTER_AREA).astype('float32')
    if np.max(a.std(axis=(0,1)))<14:return None
    a-=a.mean(axis=(0,1))
    return (a/np.linalg.norm(a)).reshape(-1)
def load(folder):
    data=[]
    for label in LABELS:
        for path in sorted(folder.glob(label+'-*.png')):
            with Image.open(path) as im:data.append((label,np.asarray(im.convert('RGB'))))
    return data
class Model:
    def __init__(self,examples):
        self.ref={label:[] for label in LABELS}
        for label,img in examples:
            f=feature(img)
            if f is not None:self.ref[label].append(f)
        self.ready=all(len(self.ref[l])>=2 for l in LABELS)
    def predict(self,img):
        f=feature(img)
        if not self.ready or f is None:return 'unknown'
        ranked=sorted(((sorted([float(f@x) for x in refs],reverse=True),k) for k,refs in self.ref.items()),reverse=True)
        scores,label=ranked[0]
        if scores[0]<.91 or scores[1]<.84 or scores[0]-ranked[1][0][0]<.10:return 'unknown'
        return label
def assess(home):
    refs=load(home/'reference');tests=load(home/'test')
    model=Model(refs)
    lines=['Counts for each true label. Columns are predicted labels.','Actual      friendly neutral hostile unknown']
    reused={a.tobytes() for _,a in refs}
    counts={l:{k:0 for k in LABELS} for l in LABELS}
    duplicates=0
    for l,a in tests:
        if a.tobytes() in reused:duplicates+=1;continue
        reused.add(a.tobytes())
        counts[l][model.predict(a)]+=1
    for l,row in counts.items():lines.append(l.ljust(12)+''.join(str(v).ljust(8) for v in row.values()))
    n=sum(sum(r.values()) for r in counts.values())
    mistakes=sum(row['hostile'] for l,row in counts.items() if l!='hostile')
    abstain=sum(row['unknown'] for row in counts.values())
    lines+=['Distinct tests: '+str(n),'Duplicates skipped: '+str(duplicates),'False hostile calls: '+str(mistakes),'Unknown outputs: '+str(abstain),'Reference comparison enabled: '+str(model.ready),'Small samples cannot establish reliability. Review all four rows.']
    result='\n'.join(lines);print(result);(home/'Review.txt').write_text(result,encoding='utf8')
    return counts
def region(home,pic):
    cfg=json.loads((home/'region.json').read_text())
    if list(pic.size)!=cfg['size']:raise ValueError('Display resolution changed. Redo calibration in a new Badge folder.')
    return np.asarray(pic.crop(cfg['box']).convert('RGB'))
def capture():
    win=look.game()
    if not win:raise ValueError('Star Citizen must be in front on the primary display.')
    img=ImageGrab.grab()
    if look.game()!=win:raise ValueError('Focus changed.')
    return img
def classify(home=HOME):
    if not (home/'region.json').exists():return 'No badge calibration. Run Badge Setup on the target PC.'
    model=Model(load(home/'reference'))
    if not model.ready:return 'Unknown. Need two distinct detailed references per category.'
    answers=[]
    for i in range(3):
        if i:time.sleep(.15)
        answers.append(model.predict(region(home,capture())))
    if len(set(answers))!=1 or answers[0]=='unknown':return 'Affiliation unknown. Verify the selected contact.'
    return 'Selected display resembles the '+answers[0]+' reference. Verify manually.'
def setup():
    ctypes.windll.user32.SetProcessDPIAware()
    for split in ('reference','test'):(HOME/split).mkdir(exist_ok=True,parents=True)
    while True:
        q=input('R reference, T test, V review, Enter exit: ').strip().lower()
        if not q:break
        if q=='v':assess(HOME);continue
        if q not in ('r','t'):continue
        l=input('Known label: friendly, neutral, hostile or unknown: ').strip().lower()
        if l not in LABELS:print('Unknown label spelling.');continue
        print('Switch to the game. Snapshot in 8 seconds.',flush=True);time.sleep(8)
        try:
            pic=capture()
            if not (HOME/'region.json').exists():
                box=look.choose(pic,box_only=True)
                if box is None:continue
                (HOME/'region.json').write_text(json.dumps(dict(size=pic.size,box=box)))
            a=region(HOME,pic)
            if feature(a) is None:print('Too little detail. Try again.');continue
            if any(np.array_equal(a,b) for folder in ('reference','test') for _,b in load(HOME/folder)):
                print('Exact duplicate skipped.');continue
            folder=HOME/('reference' if q=='r' else 'test')
            Image.fromarray(a).save(folder/(l+'-'+str(time.time_ns())+'.png'))
            print('Saved local crop to',folder)
        except ValueError as e:print(e)
if __name__=='__main__':setup()

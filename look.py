import ctypes,time,os
def position(image,patch):
    import cv2,numpy as np
    h,w=patch.shape[:2]
    if patch.ndim!=image.ndim or patch.std(axis=(0,1)).max()<12 or h>image.shape[0] or w>image.shape[1]:return 'Invalid sample',None
    gray=lambda x:cv2.cvtColor(x,cv2.COLOR_RGB2GRAY) if x.ndim==3 else x
    scores=cv2.matchTemplate(gray(image),gray(patch),cv2.TM_CCOEFF_NORMED)
    best=None
    for attempt in range(12):
        _,peak,_,(x,y)=cv2.minMaxLoc(scores)
        if peak<.84:break
        scores[max(0,y-h//2):y+h//2+1,max(0,x-w//2):x+w//2+1]=-1
        if patch.ndim==3:
            a=patch.astype('int16');b=image[y:y+h,x:x+w].astype('int16')
            mask=np.ptp(a,axis=2)>40
            if mask.sum()>=8:
                err=np.abs((a-a.mean(axis=2,keepdims=True))-(b-b.mean(axis=2,keepdims=True)))
                if err[mask].mean()>32:continue
        if best is not None:return 'Ambiguous',None
        best=((x+w/2)/image.shape[1],(y+h/2)/image.shape[0])
    else:return 'Ambiguous',None
    if best is None:return 'Lost',None
    return ('Left' if best[0]<.42 else 'Right' if best[0]>.58 else 'Centre'),best

def select_marker():
    import tkinter as tk
    import numpy as np
    from PIL import ImageGrab,ImageTk
    print('Switch to the primary display game view. Snapshot in 8 seconds.',flush=True)
    time.sleep(8)
    if not game():
        print('Selection cancelled. Game not in front.');return
    pic=ImageGrab.grab().convert('RGB')
    return choose(pic)
def choose(pic,box_only=False):
    import tkinter as tk,numpy as np
    from PIL import ImageTk
    root=tk.Tk();root.title('Drag a tight box over one marker or press Esc to skip')
    root.attributes('-topmost',True)
    scale=min(1,1100/pic.width,620/pic.height)
    size=tuple(int(x*scale) for x in pic.size)
    photo=ImageTk.PhotoImage(pic.resize(size))
    c=tk.Canvas(root,width=size[0],height=size[1],highlightthickness=0)
    c.pack();c.create_image(0,0,image=photo,anchor='nw')
    box=c.create_rectangle(0,0,0,0,outline='cyan',width=2)
    p=[]
    def end(e):
        if len(p)==2:p.extend([e.x,e.y]);root.destroy()
    c.bind('<Button-1>',lambda e:p.__setitem__(slice(None),[e.x,e.y]))
    c.bind('<B1-Motion>',lambda e:c.coords(box,*p,e.x,e.y) if len(p)==2 else None)
    c.bind('<ButtonRelease-1>',end)
    root.bind('<Escape>',lambda e:root.destroy());root.mainloop()
    if len(p)!=4:return
    x,y,z,t=[int(i/scale) for i in p]
    if box_only:
        if 10<=min(abs(x-z),abs(y-t)) and max(abs(x-z),abs(y-t))<=240:return [min(x,z),min(y,t),max(x,z),max(y,t)]
        print("Select a 10 to 240 pixel badge.");return
    sample=np.asarray(pic.crop((max(0,min(x,z)),max(0,min(y,t)),max(0,max(x,z)),max(0,max(y,t))))).copy()
    if min(sample.shape[:2])>=10 and max(sample.shape[:2])<=240 and sample.std(axis=(0,1)).max()>=12:return sample
    print('Marker skipped. Use a distinct 10 to 240 pixel sample next time.')

def game():
    from ctypes import wintypes as w
    u=ctypes.windll.user32;k=ctypes.windll.kernel32
    u.GetForegroundWindow.restype=w.HWND
    h=u.GetForegroundWindow()
    if not h:return 0
    pid=w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(h),ctypes.byref(pid))
    k.OpenProcess.restype=w.HANDLE
    handle=k.OpenProcess(0x1000,False,pid.value)
    if not handle:return 0
    try:
        buf=ctypes.create_unicode_buffer(2048);n=w.DWORD(len(buf))
        if k.QueryFullProcessImageNameW(w.HANDLE(handle),0,buf,ctypes.byref(n)) and os.path.basename(buf.value).lower()=='starcitizen.exe':return h
    finally:k.CloseHandle(w.HANDLE(handle))
    return 0

LABELS=('party','waypoint','contact')
def enroll():
    ctypes.windll.user32.SetProcessDPIAware()
    patches={}
    for name in LABELS:
        if input('Select a '+name+' icon? Y or Enter to skip: ').strip().lower()=='y':
            sample=select_marker()
            if sample is not None:
                patches[name]=sample
                print('Saved in memory:',name)
    return patches
def report(patches,name):
    import numpy as np
    from PIL import ImageGrab
    if name not in patches:return 'No '+name+' icon selected.'
    win=game()
    if not win:return 'Game is not in front. No visual report.'
    readings=[];coords=[]
    for i in range(2):
        if i:time.sleep(.18)
        if game()!=win:return 'View changed. No report.'
        frame=np.asarray(ImageGrab.grab().convert('RGB'))
        if game()!=win:return 'View changed. No report.'
        label,point=position(frame,patches[name])
        if game()!=win:return 'View changed. No report.'
        readings.append(label);coords.append(point)
    if all(coords) and max(abs(a-b) for a,b in zip(*coords))>.08:return name+' icon uncertain. Verify visually.'
    if readings[0]!=readings[1] or readings[0]=='Ambiguous':return name+' icon uncertain. Verify visually.'
    if readings[0]=='Lost':return name+' icon not found in view.'
    if readings[0] not in ('Left','Centre','Right'):return 'Invalid sample. Select again.'
    return 'Possible '+name+' icon, screen '+readings[0]+'. Identity unknown.'

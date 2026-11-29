import sys
if len(sys.argv)==4 and sys.argv[1]=="--cloud":
    import cloud
    cloud.run(sys.argv[2],sys.argv[3])
    raise SystemExit
import tkinter as tk
from tkinter import ttk
import threading, json, pathlib, math, time, ctypes, sys, os
from tkinter import filedialog, messagebox
from storage import atomic_json, read_json
from ctypes import wintypes
from presets import EXTRA
import re
import pystray
from PIL import Image, ImageDraw
import vgamepad as vg
from pynput import mouse, keyboard
ROOT=pathlib.Path(os.getenv("LOCALAPPDATA", str(pathlib.Path.home())))/"HexVadeInput"; ROOT.mkdir(parents=True,exist_ok=True)
user32=ctypes.windll.user32
user32.GetForegroundWindow.restype=wintypes.HWND
user32.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
winmm=ctypes.windll.winmm
wake=threading.Event(); latency=0.; capture=False; ramp=0; deadzone=0; smoothing=0; vehicle=False
VEHICLE={"w":"RT","s":"LT","a":"LEFT","d":"RIGHT","space":"RIGHT_SHOULDER","f":"Y","e":"LEFT_THUMB","esc":"START","mouse_left":"A","mouse_right":"LEFT_SHOULDER"}
FLIGHT={**VEHICLE,"w":"UP","s":"DOWN","q":"LEFT_SHOULDER","e":"RIGHT_SHOULDER","shift":"RT","ctrl":"LT"}
mode=0
GTA={'w':'UP','s':'DOWN','a':'LEFT','d':'RIGHT','space':'X','shift':'A','f':'Y','r':'B','e':'DPAD_RIGHT','esc':'START','tab':'LEFT_SHOULDER','q':'RIGHT_SHOULDER','ctrl':'LEFT_THUMB','c':'RIGHT_THUMB','v':'BACK','mouse_left':'RT','mouse_right':'LT','up':'DPAD_UP','down':'DPAD_DOWN','left':'DPAD_LEFT','right':'DPAD_RIGHT'}
FORZA={'w':'RT','s':'LT','a':'LEFT','d':'RIGHT','space':'A','e':'B','q':'X','r':'Y','c':'RIGHT_SHOULDER','h':'LEFT_THUMB','m':'BACK','esc':'START','up':'DPAD_UP','down':'DPAD_DOWN','left':'DPAD_LEFT','right':'DPAD_RIGHT'}
PROFILES={'GTA V – PC':{**GTA,'alt':'DPAD_DOWN','m':'BACK'},'GTA VI – PC':GTA.copy(),'Forza Horizon 6 – PC':FORZA,'Custom':GTA.copy()}
PROFILES.update({name+' – PC':mapping for name,mapping in EXTRA.items()})
BUTTONS={k.removeprefix('XUSB_GAMEPAD_'):v for k,v in vg.XUSB_BUTTON.__members__.items()}
ACTIONS=set(BUTTONS)|{'UP','DOWN','LEFT','RIGHT','RT','LT','RX_LEFT','RX_RIGHT','RY_UP','RY_DOWN'}
lock=threading.Lock(); keys=set(); delta=[0,0]; last=None; enabled=False; stop=threading.Event(); error=''; pad=None; toggle_down=False
profiles={k:v.copy() for k,v in PROFILES.items()}; selected='Forza Horizon 6 – PC'; sensitivity=65; vertical=65; mouse_enabled=True; auto=True; mapping=profiles[selected].copy()
try:
    saved=json.loads((ROOT/'profiles-v041.json').read_text()); selected=saved.get('selected',selected); auto=bool(saved.get('auto',True)); sensitivity=int(saved.get('sensitivity',65)); vertical=int(saved.get('vertical',65)); mouse_enabled=bool(saved.get('mouse_enabled',True))
    for name,m in saved.get('profiles',{}).items():
        if name in profiles and isinstance(m,dict) and all(v in ACTIONS for v in m.values()): profiles[name]=m
    mapping=profiles[selected].copy()
    ramp=max(0,min(300,int(saved.get('ramp',0)))); deadzone=max(0,min(35,int(saved.get('deadzone',0)))); smoothing=max(0,min(90,int(saved.get('smoothing',0)))); capture=bool(saved.get('capture',False))
    sensitivity=max(5,min(200,sensitivity)); vertical=max(5,min(200,vertical))
except (OSError,ValueError,TypeError,KeyError): selected='Forza Horizon 6 – PC'; mapping=profiles[selected].copy()
def keyname(k):
    ch=getattr(k,'char',None)
    if ch and len(ch)==1 and 1<=ord(ch)<=26: ch=chr(ord(ch)+96)
    return (ch or getattr(k,'name','') or '').lower().removesuffix('_l').removesuffix('_r')
def reset_input():
    global last
    keys.clear(); delta[:]=[0,0]; last=None
def press(k):
    global enabled,toggle_down,mode
    n=keyname(k)
    with lock:
        if n=='f8':
            if not toggle_down: enabled=not enabled; toggle_down=True; reset_input()
        elif n=='f9':
            if n not in keys and selected.startswith('GTA'): mode=(mode+1)%3; reset_input(); keys.add(n)
        elif enabled: keys.add(n)
    wake.set()
def release(k):
    global toggle_down
    with lock:
        keys.discard(keyname(k))
        if keyname(k)=='f8': toggle_down=False
    wake.set()
def move(x,y):
    global last
    with lock:
        if enabled and capture: return
        if enabled and last is not None: delta[0]+=x-last[0]; delta[1]+=y-last[1]
        last=(x,y)
    wake.set()
def click(x,y,b,p):
    with lock:
        n='mouse_'+b.name
        if p and enabled: keys.add(n)
        else: keys.discard(n)
    wake.set()
def clamp(v): return max(-1.,min(1.,v))
def worker():
    global pad,error,enabled,latency,last
    smooth=[0.,0.]; steer=0.; previous=None; was_capture=False; t0=time.perf_counter()
    winmm.timeBeginPeriod(1)
    try:
        while not stop.is_set():
            try:
                if pad is None: pad=vg.VX360Gamepad(); error=''; previous=None
                wake.wait(.001); wake.clear(); now=time.perf_counter(); dt=min(.05,now-t0); t0=now
                with lock:
                    active=enabled; current= (VEHICLE if mode==1 else FLIGHT) if selected.startswith('GTA') and mode else mapping
                    actions={current.get(k,'') for k in keys}; dx,dy=delta; delta[:]=[0,0]; gx,gy=sensitivity,vertical; use_mouse=mouse_enabled; cap=capture
                if active and cap and use_mouse:
                    pt=wintypes.POINT(); user32.GetCursorPos(ctypes.byref(pt)); cx=user32.GetSystemMetrics(0)//2; cy=user32.GetSystemMetrics(1)//2
                    # Sample displacement directly; ignore synthetic listener movement.
                    dx,dy=(pt.x-cx,pt.y-cy) if was_capture else (0,0)
                    if pt.x!=cx or pt.y!=cy: user32.SetCursorPos(cx,cy)
                was_capture=active and cap and use_mouse
                if not active: actions=set(); dx=dy=0
                x=int('RIGHT' in actions)-int('LEFT' in actions); y=int('UP' in actions)-int('DOWN' in actions)
                if active and ramp and selected.startswith('Forza'):
                    steer+=max(-dt*1000/ramp,min(dt*1000/ramp,x-steer)); x=steer
                else: steer=x
                norm=max(1,math.hypot(x,y)); x/=norm; y/=norm
                for i,v in enumerate((dx*gx,-dy*gy)):
                    target=clamp(v/250) if active and use_mouse else 0.
                    if target: target=math.copysign(deadzone/100+(1-deadzone/100)*abs(target),target)
                    smooth[i]=smooth[i]*smoothing/100+target*(1-smoothing/100) if active else 0.
                    if abs(smooth[i])<.005: smooth[i]=0.
                rx=clamp(int('RX_RIGHT' in actions)-int('RX_LEFT' in actions)+smooth[0]); ry=clamp(int('RY_UP' in actions)-int('RY_DOWN' in actions)+smooth[1]); buttons=tuple(sorted(a for a in actions if a in BUTTONS)); report=(round(x,4),round(y,4),round(rx,4),round(ry,4),buttons,'RT' in actions,'LT' in actions)
                if report!=previous:
                    begin=time.perf_counter(); pad.reset(); pad.left_joystick_float(x,y); pad.right_joystick_float(rx,ry)
                    for a in buttons: pad.press_button(BUTTONS[a])
                    pad.right_trigger(255 if report[-2] else 0); pad.left_trigger(255 if report[-1] else 0); pad.update(); previous=report; latency=(time.perf_counter()-begin)*1000
            except Exception as e:
                error=str(e)
                with lock: enabled=False; reset_input()
                if pad:
                    try: pad.reset(); pad.update()
                    except Exception: pass
                pad=None; stop.wait(1)
    finally:
        if pad:
            try: pad.reset(); pad.update()
            except Exception: pass
        winmm.timeEndPeriod(1)
root=tk.Tk(); root.title('HexVade Input Engine 0.4.6'); root.geometry('1280x800'); root.state('zoomed'); root.minsize(850,620); root.configure(bg='#101412')
BG='#101412'; PANEL='#1b2420'; FG='#e7e9ec'; MUTED='#a3aab3'; ACC='#26734e'
style=ttk.Style(); style.theme_use('clam')
style.configure('.',font=('Segoe UI',10),background=BG,foreground=FG,fieldbackground=PANEL)
style.configure('TFrame',background=BG); style.configure('Panel.TFrame',background=PANEL)
style.configure('TLabel',background=BG,foreground=FG); style.configure('Muted.TLabel',foreground=MUTED)
style.configure('TButton',padding=9,background=PANEL,foreground=FG,borderwidth=0)
style.map('TButton',background=[('active','#30443a')]); style.configure('Accent.TButton',background=ACC,foreground='white'); style.map('Accent.TButton',background=[('active','#35875d')])
style.configure('TCheckbutton',background=BG,foreground=FG); style.map('TCheckbutton',background=[('active',BG)])
style.configure('TCombobox',fieldbackground=PANEL,background=PANEL,foreground=FG,arrowcolor=FG); style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',FG)])
style.configure('Horizontal.TScale',background=ACC,troughcolor=PANEL)
sidebar=ttk.Frame(root,padding=20,style='Panel.TFrame',width=220); sidebar.pack(side='left',fill='y'); sidebar.pack_propagate(False)
tk.Label(sidebar,text='HEXVADE',font=('Segoe UI',22,'bold'),bg=PANEL,fg='#d9e1e8').pack(anchor='w')
tk.Label(sidebar,text='INPUT ENGINE  /  0.4.6',bg=PANEL,fg=MUTED).pack(anchor='w',pady=(0,28))
body=ttk.Frame(root,padding=24); body.pack(side='left',fill='both',expand=True)
header=ttk.Frame(body); header.pack(fill='x'); heading=ttk.Label(header,text='Overview',font=('Segoe UI',24,'bold')); heading.pack(side='left'); status=ttk.Label(header,text='Connecting...'); status.pack(side='right')
notice=ttk.Label(body,text='F8 toggles input globally. Disable before editing.',style='Muted.TLabel',wraplength=600); notice.pack(side='bottom',anchor='w',pady=8)
content=ttk.Frame(body); content.pack(fill='both',expand=True,pady=18)
pages={name:ttk.Frame(content) for name in ('Library','Overview','Game profiles','Input tuning','Diagnostics')}
def navigate(name):
    for page in pages.values(): page.pack_forget()
    pages[name].pack(fill='both',expand=True); heading.config(text=name)
for name in pages: ttk.Button(sidebar,text=name,command=lambda n=name:navigate(n)).pack(fill='x',pady=4)
tk.Label(sidebar,text='F8  •  Toggle input\nF9  •  GTA mode',justify='left',bg=PANEL,fg=MUTED).pack(side='bottom',anchor='w')
f=pages['Overview']; profile_label=ttk.Label(f,font=('Segoe UI',18,'bold')); profile_label.pack(anchor='w',pady=(12,6))
state_label=ttk.Label(f,font=('Segoe UI',14)); state_label.pack(anchor='w',pady=8)
def toggle():
    global enabled
    with lock: enabled=not enabled; reset_input()
    wake.set()
    if enabled: root.iconify()
ttk.Button(f,text='Start / Stop emulation  ·  F8',style='Accent.TButton',command=toggle).pack(fill='x',pady=12)
canvas=tk.Canvas(f,height=260,bg=PANEL,highlightthickness=0); canvas.pack(fill='x',pady=12)
canvas.create_text(20,20,anchor='nw',text='LIVE INPUT  /  mapped actions',fill=MUTED,font=('Segoe UI',11))
indicators={}
for i,action in enumerate(['UP','DOWN','LEFT','RIGHT','RT','LT','A','B','X','Y','LEFT_SHOULDER','RIGHT_SHOULDER']):
    x=20+(i%4)*145; y=55+(i//4)*60
    indicators[action]=canvas.create_rectangle(x,y,x+132,y+48,fill='#293a31',outline='')
    canvas.create_text(x+66,y+24,text=action.replace('_SHOULDER','B'),fill=FG,font=('Segoe UI',10,'bold'))
f=pages['Game profiles']; ttk.Label(f,text='Select a game or edit its mapping',style='Muted.TLabel').pack(anchor='w'); choice=tk.StringVar(value=selected); combo=ttk.Combobox(f,textvariable=choice,values=list(profiles),state='readonly'); combo.pack(fill='x',pady=12)
editor=tk.Text(f,height=12,bg=PANEL,fg=FG,insertbackground=FG,relief='flat',font=('Consolas',11),padx=12,pady=12); editor.pack(fill='both',expand=True)
def show_mapping():
    editor.delete('1.0','end'); editor.insert('1.0','\n'.join(f'{k}={v}' for k,v in mapping.items()))
def persist():
    atomic_json(ROOT/'profiles-v041.json',dict(selected=selected,profiles=profiles,sensitivity=sensitivity,vertical=vertical,mouse_enabled=mouse_enabled,auto=auto,ramp=ramp,deadzone=deadzone,smoothing=smoothing,capture=capture))
def switch(event=None):
    global mapping,selected,enabled,mode
    with lock: mode=0; selected=choice.get(); mapping=profiles[selected].copy(); enabled=False; reset_input()
    show_mapping()
    try: persist(); notice.config(text='Profile loaded. Press F8 to activate.')
    except OSError as e: notice.config(text=str(e))
def save():
    global mapping,enabled
    try:
        new={}
        for line in editor.get('1.0','end').splitlines():
            if not line.strip(): continue
            k,v=map(str.strip,line.split('=',1)); k=k.lower(); v=v.upper()
            if not k or k in ('f8','f9') or v not in ACTIONS or k in new: raise ValueError(line)
            new[k]=v
        with lock: enabled=False; reset_input(); mapping=new; profiles[selected]=new.copy()
        persist(); notice.config(text='Saved. Press F8 to activate.')
    except Exception as e: notice.config(text=f'Invalid mapping / save: {e}')
def restore():
    profiles[selected]=PROFILES[selected].copy(); switch()
bar=ttk.Frame(f); bar.pack(fill='x',pady=10); ttk.Button(bar,text='Save profile',style='Accent.TButton',command=save).pack(side='left',padx=(0,8)); ttk.Button(bar,text='Restore default',command=restore).pack(side='left'); combo.bind('<<ComboboxSelected>>',switch); show_mapping()
auto_var=tk.BooleanVar(value=auto)
def auto_change():
    global auto
    auto=auto_var.get()
    try: persist()
    except OSError as e: notice.config(text=str(e))
ttk.Checkbutton(f,text='Automatically detect game from window title',variable=auto_var,command=auto_change).pack(anchor='w')
f=pages['Input tuning']
def gain(v):
    global sensitivity
    with lock: sensitivity=int(float(v))
def gain_y(v):
    global vertical
    with lock: vertical=int(float(v))
def option(name,v):
    globals()[name]=int(float(v)); wake.set()
def mouse_change():
    global mouse_enabled
    with lock: mouse_enabled=mouse_var.get(); delta[:]=[0,0]
def cap_change():
    global capture
    capture=cap_var.get()
    wake.set()
scales=[]; option_scales=[]
def slider(label,limit,value,callback,minimum=0):
    row=ttk.Frame(f); row.pack(fill='x',pady=(10,0)); ttk.Label(row,text=label).pack(side='left'); number=ttk.Label(row,text=str(value)); number.pack(side='right')
    def changed(v): number.config(text=str(int(float(v)))); callback(v)
    scale=ttk.Scale(f,from_=minimum,to=limit,command=changed); scale.set(value); scale.pack(fill='x'); return scale
for label,callback,value in [('Horizontal mouse sensitivity',gain,sensitivity),('Vertical mouse sensitivity',gain_y,vertical)]: scales.append(slider(label,200,value,callback,5))
for label,name,limit in [('Steering ramp (ms)', 'ramp',300),('Deadzone compensation (%)','deadzone',35),('Mouse smoothing (%)','smoothing',90)]: option_scales.append(slider(label,limit,globals()[name],lambda v,n=name:option(n,v)))
mouse_var=tk.BooleanVar(value=mouse_enabled); cap_var=tk.BooleanVar(value=capture)
ttk.Checkbutton(f,text='Mouse controls right stick',variable=mouse_var,command=mouse_change).pack(anchor='w',pady=8)
ttk.Checkbutton(f,text='Unlimited mouse / center lock (F8 releases)',variable=cap_var,command=cap_change).pack(anchor='w')
ttk.Button(f,text='Save tuning settings',command=lambda: (persist(),notice.config(text='Tuning saved.'))).pack(fill='x',pady=8)
f=pages['Diagnostics']; diagnostic=ttk.Label(f,font=('Consolas',13),justify='left'); diagnostic.pack(anchor='w',pady=16); ttk.Label(f,text='Report call duration is not end-to-end cloud latency.',style='Muted.TLabel').pack(anchor='w')
def export_profiles():
    path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('JSON','*.json')])
    if path:
        try: atomic_json(path,profiles); notice.config(text='Profiles exported.')
        except OSError as e: messagebox.showerror('Export',str(e))
def import_profiles():
    path=filedialog.askopenfilename(filetypes=[('JSON','*.json')])
    if not path:return
    try:
        data=json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
        if not isinstance(data,dict) or not data or any(n not in profiles or not isinstance(m,dict) or any(not isinstance(k,str) or not k or k in ('f8','f9') or not isinstance(v,str) or v not in ACTIONS for k,v in m.items()) for n,m in data.items()): raise ValueError('Invalid profile data')
        profiles.update(data); switch(); notice.config(text='Profiles imported. F8 to activate.')
    except (OSError,ValueError,TypeError) as e: messagebox.showerror('Import',str(e))
bar=ttk.Frame(pages['Game profiles']); bar.pack(fill='x'); ttk.Button(bar,text='Export profiles',command=export_profiles).pack(side='left'); ttk.Button(bar,text='Import profiles',command=import_profiles).pack(side='left',padx=8)
import library, cloud, webbrowser, urllib.parse, subprocess
from tkinter import simpledialog
preferences=read_json(ROOT/'launcher.json',{})
internal_browser=tk.BooleanVar(value=bool(preferences.get('internal_browser',True)))
def save_launcher():
    preferences['internal_browser']=internal_browser.get(); atomic_json(ROOT/'launcher.json',preferences)
internal_browser.trace_add('write',lambda *_:save_launcher())
cloud_process=None
ttk.Checkbutton(sidebar,text="Built-in browser (beta)",variable=internal_browser).pack(fill="x",pady=8)
def edit_link():
    title=choice.get().split(" – ")[0]
    url=simpledialog.askstring("Direct Xbox link", "Paste official Xbox Cloud game URL for "+title, parent=root)
    if not url: return
    if not cloud.valid(url): notice.config(text="Expected an https://www.xbox.com/.../play/games/ URL"); return
    path=ROOT/"cloud-links.json"
    try: links=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,ValueError): links={}
    if not isinstance(links,dict): links={}
    links[title]=url; atomic_json(path,links); notice.config(text="Direct link saved")
ttk.Button(pages["Game profiles"],text="Set direct Xbox game URL",command=edit_link).pack(fill="x",pady=4)

def launch_game(name):
    global cloud_process
    if internal_browser.get() and cloud_process and cloud_process.poll() is None:
        notice.config(text='Close the previous Cloud window first.'); return
    choice.set(name); switch(); auto_settings()
    title=name.split(' – ')[0]
    url=cloud.game_url(title,ROOT)
    if internal_browser.get():
        if cloud_process and cloud_process.poll() is None:
            notice.config(text='Close the previous Cloud window before starting another game.'); return
        cmd=[sys.executable] if getattr(sys,'frozen',False) else [sys.executable,str(pathlib.Path(__file__).resolve())]
        try:
            cloud_process=subprocess.Popen(cmd+['--cloud',url,str(ROOT)])
            notice.config(text='Cloud window starting. Sign in and press F8 when ready.'); return
        except OSError: pass
    webbrowser.open(url)
    notice.config(text='Xbox opened in external browser. Press F8 when ready.')
library.mount(pages['Library'],list(profiles),launch_game,ROOT)
navigate('Library')
def normalize(t): return re.sub(r'[^a-z0-9]+',' ',t.lower()).strip()
ALIASES={name:[normalize(name.split(' – ')[0])] for name in PROFILES if name!='Custom'}
ALIASES['GTA V – PC']+=['grand theft auto v','grand theft auto 5','gta 5']
ALIASES['GTA VI – PC']+=['grand theft auto vi','grand theft auto 6','gta 6']
def detect_title(title):
    t=' '+normalize(title)+' '
    matches=[(len(alias),name) for name,aliases in ALIASES.items() for alias in aliases if ' '+alias+' ' in t]
    return max(matches)[1] if matches else None
def auto_settings():
    global capture,mouse_enabled,ramp,deadzone,smoothing
    racing=selected.startswith(('Forza','F1 ','Need for Speed','Rocket League'))
    with lock:
        capture=not racing; mouse_enabled=not racing; ramp=0; deadzone=0; smoothing=0
    cap_var.set(capture); mouse_var.set(mouse_enabled)
    for scale in scales: scale.set(65)
    for scale in option_scales: scale.set(0)
    wake.set()
def detect_loop():
    if auto and not enabled:
        buf=ctypes.create_unicode_buffer(1024)
        user32.GetWindowTextW(user32.GetForegroundWindow(),buf,len(buf))
        found=detect_title(buf.value)
        if found and found!=selected:
            choice.set(found); switch(); auto_settings()
            notice.config(text='Auto profile: '+found+' | F8 to activate')
    root.after(1000,detect_loop)
ttk.Button(pages['Input tuning'],text='Apply automatic low-latency settings',command=auto_settings).pack(fill='x')
root.after(1000,detect_loop)
def refresh():
    with lock:
        active=enabled; current=(VEHICLE if mode==1 else FLIGHT) if selected.startswith('GTA') and mode else mapping; actions={current.get(k,'') for k in keys} if active else set()
    status.config(text='Driver error' if error else ('Controller ready' if pad else 'Connecting...'))
    profile_label.config(text=selected); state_label.config(text='EMULATION ACTIVE' if active else 'EMULATION OFF',foreground='#75e0a8' if active else MUTED)
    for action,item in indicators.items(): canvas.itemconfig(item,fill=ACC if action in actions else '#293a31')
    diagnostic.config(text=f'Controller: {"Ready" if pad else "Disconnected"}\nReport call: {latency:.2f} ms\nGTA mode: {mode}\nError: {error or "None"}')
    root.after(100,refresh)
kl=keyboard.Listener(on_press=press,on_release=release); ml=mouse.Listener(on_move=move,on_click=click); kl.start(); ml.start(); th=threading.Thread(target=worker,daemon=True); th.start()
def close():
    try: persist(); save_launcher()
    except OSError: pass
    if cloud_process and cloud_process.poll() is None: cloud_process.terminate()
    tray.stop(); stop.set(); wake.set(); kl.stop(); ml.stop(); th.join(1); root.destroy()
tray_image=Image.new('RGB',(64,64),'#171321'); draw=ImageDraw.Draw(tray_image); draw.rounded_rectangle((8,18,56,46),radius=10,fill='#26734e'); draw.text((25,25),'H',fill='white')
tray=pystray.Icon('HexVade',tray_image,'HexVade Input',menu=pystray.Menu(pystray.MenuItem('Show',lambda:root.after(0,root.deiconify),default=True),pystray.MenuItem('Exit',lambda:root.after(0,close))))
threading.Thread(target=tray.run,daemon=True).start()
ttk.Button(sidebar,text='Hide to tray',command=root.withdraw).pack(fill='x',pady=12)
root.protocol('WM_DELETE_WINDOW',close); refresh(); root.mainloop()

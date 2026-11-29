import tkinter as tk
from tkinter import ttk
from storage import atomic_json, read_json
import threading, queue, urllib.request, urllib.parse, io, pathlib, json, math
from PIL import Image, ImageTk, ImageOps
IDS={'GTA V':271590,'Forza Horizon 5':1551360,'Forza Motorsport':2440510,'Need for Speed Heat':1222680,'Need for Speed Unbound':1846380,'F1 24':2488620,'F1 25':3059520,'Rocket League':252950,'Cyberpunk 2077':1091500,'Red Dead Redemption 2':1174180,'Starfield':1716740,'Fallout 4':377160,'Skyrim':489830,'Sea of Thieves':1172620,'Call of Duty Black Ops 6':2933620,'Call of Duty Warzone':1962663,'Battlefield 2042':1517290,'Battlefield V':1238810,'Halo Infinite':1240440,'Halo Master Chief Collection':976730,'Apex Legends':1172470,'Overwatch 2':2357570,'DOOM Eternal':782330}
BG='#101412'; CARD='#1b2420'; FG='#f0f4f1'; MUTED='#9caea3'
def mount(parent,names,launch,cache):
    cache=pathlib.Path(cache)/'art'; cache.mkdir(exist_ok=True)
    favorites_path=cache.parent/'favorites.json'; favorites=set(read_json(favorites_path,[])); only=tk.BooleanVar(value=False)
    q=queue.Queue(); jobs=queue.Queue(); refs={}; cards={}; originals={}
    search=tk.StringVar(); top=ttk.Frame(parent); top.pack(fill='x',pady=(0,12))
    ttk.Label(top,text='GAME LIBRARY',font=('Segoe UI',19,'bold')).pack(side='left')
    ttk.Entry(top,textvariable=search,width=30).pack(side='right'); ttk.Label(top,text='Search  ').pack(side='right')
    ttk.Checkbutton(top,text='Favorites only',variable=only,command=lambda:layout()).pack(side='right',padx=12)
    summary=ttk.Label(parent,text='Loading artwork…'); summary.pack(anchor='w',pady=(0,12))
    cv=tk.Canvas(parent,bg=BG,highlightthickness=0); sb=ttk.Scrollbar(parent,orient='vertical',command=cv.yview); cv.configure(yscrollcommand=sb.set); sb.pack(side='right',fill='y'); cv.pack(fill='both',expand=True)
    inner=tk.Frame(cv,bg=BG); win=cv.create_window(0,0,window=inner,anchor='nw'); inner.bind('<Configure>',lambda e:cv.configure(scrollregion=cv.bbox('all')))
    def request(url):
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'HexVade/0.4.6'}),timeout=8) as r:return r.read(4000000)
    def fetch():
        while True:
            name=jobs.get(); title=name.split(' – ')[0]; aid=IDS.get(title); urls=[]; p=cache/(title.replace('/','_')+'.jpg')
            try:
                if p.exists():
                    with Image.open(p) as im: q.put((name,im.convert('RGB')))
                    continue
                if aid:
                    urls.extend(f'https://{host}/steam/apps/{aid}/header.jpg' for host in ['cdn.akamai.steamstatic.com','cdn.cloudflare.steamstatic.com'])
                    try:
                        data=json.loads(request(f'https://store.steampowered.com/api/appdetails?appids={aid}')); urls.insert(0,data[str(aid)]['data']['header_image'])
                    except Exception:pass
                # Exact title lookup for games without a known Steam ID; never substitute unrelated art.
                if not aid:
                    try:
                        data=json.loads(request('https://store.steampowered.com/api/storesearch/?'+urllib.parse.urlencode({'term':title,'l':'english','cc':'US'})))
                        for item in data.get('items',[]):
                            if item['name'].casefold()==title.casefold():urls.append(item['tiny_image']);break
                    except Exception:pass
                for url in urls:
                    try:
                        with Image.open(io.BytesIO(request(url))) as im: out=im.convert('RGB');out.save(p,'JPEG',quality=92)
                        q.put((name,out));break
                    except Exception:continue
                else:q.put((name,None))
            except Exception:q.put((name,None))
    for _ in range(6):threading.Thread(target=fetch,daemon=True).start()
    def animate(card,target):
        token=object();card.token=token;start=card.shade
        def tick(i):
            if card.token is not token:return
            t=1-(1-i/14)**3; shade=round(start+(target-start)*t);card.shade=shade; color=f'#{shade:02x}{shade+9:02x}{shade+4:02x}'
            if not card.winfo_exists():return
            card.configure(bg=color)
            for child in card.winfo_children():
                if isinstance(child,tk.Label):child.configure(bg=color)
            if i<14:card.after(16,lambda:tick(i+1))
        tick(0)
    def favorite(name,button):
        if name in favorites: favorites.remove(name)
        else: favorites.add(name)
        atomic_json(favorites_path,sorted(favorites)); button.configure(text='★ Favorite' if name in favorites else '☆ Favorite'); layout()
    for name in names:
        if name=='Custom':continue
        title=name.split(' – ')[0]; card=tk.Frame(inner,bg=CARD,padx=10,pady=10);card.shade=27;card.token=None
        art=tk.Label(card,text='Artwork loading…',bg=CARD,fg=MUTED,height=6,font=('Segoe UI',10));art.pack(fill='x')
        label=tk.Label(card,text=title,bg=CARD,fg=FG,anchor='w',font=('Segoe UI',12,'bold'),wraplength=250);label.pack(fill='x',pady=(10,4))
        ttk.Button(card,text='Open on Xbox Cloud',style='Accent.TButton',command=lambda n=name:launch(n)).pack(fill='x',pady=(4,0));cards[name]=(card,art)
        for widget in (card,art,label):
            widget.bind('<Enter>',lambda e,c=card:animate(c,45));widget.bind('<Leave>',lambda e,c=card:animate(c,27));widget.bind('<Button-1>',lambda e,n=name:launch(n))
        fav=ttk.Button(card,text='★ Favorite' if name in favorites else '☆ Favorite'); fav.configure(command=lambda n=name,b=fav:favorite(n,b)); fav.pack(fill='x',pady=(4,0))
        jobs.put(name)
    columns=0
    def layout(*args):
        nonlocal columns
        columns=max(1,min(6,cv.winfo_width()//285)); shown=[n for n in cards if search.get().casefold() in n.casefold() and (not only.get() or n in favorites)]
        shown.sort(key=lambda n:(n not in favorites,n.casefold()))
        for card,_ in cards.values():card.grid_forget()
        for i in range(6):inner.grid_columnconfigure(i,weight=int(i<columns),uniform='cards' if i<columns else '')
        for i,n in enumerate(shown):cards[n][0].grid(row=i//columns,column=i%columns,padx=6,pady=6,sticky='nsew')
    def resize(e):cv.itemconfigure(win,width=e.width);layout()
    cv.bind('<Configure>',resize);search.trace_add('write',layout);layout()
    def wheel(e):cv.yview_scroll(-int(e.delta/120),'units')
    def bindwheel(w):
        w.bind('<MouseWheel>',wheel,add='+')
        for c in w.winfo_children():bindwheel(c)
    bindwheel(cv)
    completed=0;loaded=0
    def drain():
        nonlocal completed,loaded
        try:
            while True:
                name,im=q.get_nowait();completed+=1
                if im is None:cards[name][1].configure(text='Artwork unavailable')
                else:
                    loaded+=1;refs[name]=ImageTk.PhotoImage(ImageOps.fit(im,(250,117)));cards[name][1].configure(image=refs[name],text='',width=250,height=117)
        except queue.Empty:pass
        summary.configure(text=f'{len(cards)} game profiles  •  {loaded} covers loaded  •  {completed}/{len(cards)} checked')
        if completed<len(cards):parent.after(100,drain)
    drain()

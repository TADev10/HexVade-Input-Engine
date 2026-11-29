# PC-style approximations for default controller layouts; editable.
def fps(**kw):
    return dict({'w':'UP','s':'DOWN','a':'LEFT','d':'RIGHT','space':'A','shift':'LEFT_THUMB','ctrl':'B','r':'X','e':'X','f':'RIGHT_THUMB','q':'LEFT_SHOULDER','g':'RIGHT_SHOULDER','1':'Y','2':'Y','tab':'BACK','esc':'START','mouse_left':'RT','mouse_right':'LT'}, **kw)
def racing(**kw):
    return dict({'w':'RT','s':'LT','a':'LEFT','d':'RIGHT','space':'A','c':'RIGHT_SHOULDER','q':'X','e':'B','r':'Y','esc':'START','m':'BACK'}, **kw)
EXTRA={
'Forza Horizon 5':racing(h='RIGHT_THUMB',tab='RIGHT_SHOULDER',c='DPAD_DOWN',p='DPAD_UP',space='A',shift='LEFT_SHOULDER'), 'Forza Motorsport':racing(),
'Need for Speed Heat':racing(space='X',shift='A'), 'Need for Speed Unbound':racing(space='X',shift='A'),
'F1 24':racing(space='B'), 'F1 25':racing(space='B'),
'Halo Infinite':fps(q='LEFT_SHOULDER',f='RIGHT_THUMB'), 'Halo Master Chief Collection':fps(),
'Call of Duty Black Ops 6':fps(e='X',v='RIGHT_THUMB'), 'Call of Duty Warzone':fps(v='RIGHT_THUMB'),
'Battlefield 2042':fps(f='RIGHT_THUMB',t='DPAD_UP'), 'Battlefield V':fps(),
'Fortnite':fps(f='B',e='X',z='DPAD_UP'), 'Apex Legends':fps(q='LEFT_SHOULDER',z='RIGHT_SHOULDER'),
'Overwatch 2':fps(q='Y',e='RIGHT_SHOULDER',shift='LEFT_SHOULDER',r='X'),
'DOOM Eternal':fps(shift='B',e='RIGHT_THUMB',q='RIGHT_SHOULDER'),
'Cyberpunk 2077':fps(f='X',e='Y',c='B',i='BACK'),
'Starfield':fps(e='A',space='Y',r='X',f='LEFT_SHOULDER'),
'Fallout 4':fps(e='A',space='Y',r='X',tab='B',v='LEFT_SHOULDER'),
'Skyrim':fps(e='A',space='Y',r='X',tab='B',mouse_left='RT',mouse_right='LT'),
'Red Dead Redemption 2':fps(e='Y',f='B',shift='A',space='X',r='B'),
'Minecraft':fps(e='Y',q='B',shift='RIGHT_THUMB',ctrl='LEFT_THUMB',mouse_left='RT',mouse_right='LT'),
'Sea of Thieves':fps(f='X',q='LEFT_SHOULDER',e='RIGHT_SHOULDER'),
'Rocket League':racing(space='A',shift='X',mouse_left='B',mouse_right='A',c='Y'),
}

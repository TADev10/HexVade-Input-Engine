import json, pathlib, urllib.parse, webbrowser, sys
DIRECT={'Forza Horizon 5':'https://www.xbox.com/en-US/play/games/9NNX1VVR3KNQ'}
def valid(url):
    p=urllib.parse.urlsplit(url)
    return p.scheme=='https' and p.netloc=='www.xbox.com' and '/play/games/' in p.path and not p.username

def game_url(title, root):
    try:
        url=json.loads((root/'cloud-links.json').read_text(encoding='utf-8')).get(title,'')
        if valid(url): return url
    except (OSError,ValueError,TypeError,AttributeError): pass
    return DIRECT.get(title,'https://www.xbox.com/play/search?q='+urllib.parse.quote(title))

def run(url, root):
    import webview
    webview.create_window('HexVade | Xbox Cloud Gaming',url=url,width=1280,height=800,min_size=(800,500),maximized=True)
    webview.start(gui='edgechromium',private_mode=False,storage_path=str(pathlib.Path(root)/'browser'),debug=False)

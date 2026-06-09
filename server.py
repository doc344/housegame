import asyncio
import json
import os
from aiohttp import web

players = {}
DEFAULT_ROOM = 'Коридор 1 этажа'

# Встроенный HTML
HTML = '''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no, maximum-scale=1.0">
<title>Дом - Игра</title>
<style>
*{margin:0;padding:0;box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{background:#0d1117;display:flex;justify-content:center;align-items:center;min-height:100vh;padding:4px;font-family:'Segoe UI',system-ui,sans-serif}
.game{width:100%;max-width:500px;height:98vh;max-height:850px;background:linear-gradient(160deg,#161b22,#0f3460);border-radius:24px;display:flex;flex-direction:column;box-shadow:0 0 40px rgba(0,0,0,0.7);overflow:hidden;border:1px solid rgba(255,255,255,0.08)}
.header{background:rgba(0,0,0,0.45);padding:10px 12px;display:flex;align-items:center;gap:8px;border-bottom:1px solid rgba(255,255,255,0.06);flex-shrink:0}
.dot{width:10px;height:10px;border-radius:50%;background:#2ecc71;flex-shrink:0}
.header h1{color:#ddd;font-size:1rem;white-space:nowrap;flex:1}
.badge{background:#e94560;color:#fff;padding:5px 10px;border-radius:14px;font-size:0.7rem;font-weight:700;white-space:nowrap}
.cnt{color:#888;font-size:0.7rem;white-space:nowrap}
.main{flex:1;display:flex;overflow:hidden}
.chat{flex:1;overflow-y:auto;padding:8px;display:flex;flex-direction:column;gap:4px;background:rgba(0,0,0,0.15)}
.acts{width:130px;background:rgba(0,0,0,0.3);border-left:1px solid rgba(255,255,255,0.06);display:flex;flex-direction:column;padding:5px;gap:3px;overflow-y:auto;flex-shrink:0}
.btn{background:rgba(255,255,255,0.06);color:#bbb;border:1px solid rgba(255,255,255,0.1);padding:7px 6px;border-radius:10px;font-size:0.63rem;cursor:pointer;text-align:center;transition:0.15s;min-height:30px;display:flex;align-items:center;justify-content:center;word-break:break-word}
.btn:active{background:#e94560;border-color:#e94560;color:#fff}
.btn.nav{background:rgba(46,204,113,0.12);border-color:rgba(46,204,113,0.25);color:#2ecc71}
.btn.stairs{background:rgba(241,196,15,0.12);border-color:rgba(241,196,15,0.25);color:#f1c40f}
.msg{padding:4px 8px;border-radius:8px;font-size:0.7rem;line-height:1.3;word-break:break-word;animation:in 0.2s ease;max-width:95%}
@keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:translateY(0)}}
.msg.act{background:rgba(255,255,255,0.04);color:#999;border-left:2px solid #e94560;font-style:italic}
.msg.sp{background:rgba(15,52,96,0.7);color:#ddd}
.msg.sp b{color:#f0c040;font-size:0.65rem;display:block}
.msg.sys{color:#555;text-align:center;font-size:0.63rem;background:none}
.msg.pm{background:rgba(233,69,96,0.1);color:#f99;border:1px dashed rgba(233,69,96,0.3)}
.inp{display:flex;gap:5px;padding:6px 8px;background:rgba(0,0,0,0.3);flex-shrink:0}
.inp input{flex:1;background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.1);color:#fff;padding:9px 10px;border-radius:16px;font-size:0.8rem;outline:none}
.inp input:focus{border-color:#e94560}
.inp button{background:#e94560;border:none;color:#fff;width:36px;height:36px;border-radius:50%;font-size:1rem;cursor:pointer;flex-shrink:0}
.modal{position:fixed;top:0;left:0;width:100%;height:100%;background:rgba(0,0,0,0.85);display:flex;align-items:center;justify-content:center;z-index:100}
.modal>div{background:#161b22;padding:20px;border-radius:20px;text-align:center;width:90%;max-width:300px}
.modal h2{color:#fff;margin-bottom:12px;font-size:1.1rem}
.modal input{width:100%;padding:10px;margin-bottom:10px;border-radius:10px;border:1px solid rgba(255,255,255,0.15);background:rgba(255,255,255,0.06);color:#fff;font-size:0.9rem;text-align:center;outline:none}
.modal button{background:#e94560;color:#fff;border:none;padding:10px;border-radius:16px;font-size:0.9rem;cursor:pointer;font-weight:600;width:100%}
.hidden{display:none!important}
</style>
</head>
<body>
<div class="game hidden" id="game">
<div class="header"><div class="dot" id="dot"></div><h1>Дом</h1><div class="badge" id="roomBadge">Коридор 1 эт</div><div class="cnt" id="cnt">0</div></div>
<div class="main"><div class="chat" id="chat"></div><div class="acts" id="acts"></div></div>
<div class="inp"><input id="msgInp" placeholder="Сообщение..." autocomplete="off"><button id="sendBtn">></button></div>
</div>
<div class="modal" id="loginModal"><div><h2>Войти в Дом</h2><input id="nickInp" placeholder="Никнейм" maxlength="16"><button id="joinBtn">Играть</button></div></div>
<script>
const ROOMS={"Коридор 1 этажа":{actions:["Осмотреться","Потянуться","Смотреть в окно"],neighbors:["Кухня","Зал","Терасса","Ванная 1"],stairs:"Коридор 2 этажа"},"Кухня":{actions:["Пить кофе","Готовить еду","Сесть за стол","Открыть холодильник"],neighbors:["Коридор 1 этажа"]},"Зал":{actions:["Сесть на диван","Смотреть ТВ","Включить музыку","Читать книгу"],neighbors:["Коридор 1 этажа"]},"Терасса":{actions:["Сесть в кресло","Любоваться видом","Поливать цветы"],neighbors:["Коридор 1 этажа"]},"Ванная 1":{actions:["Умыться","Посмотреть в зеркало","Принять душ"],neighbors:["Коридор 1 этажа"]},"Коридор 2 этажа":{actions:["Осмотреться","Смотреть картины"],neighbors:["Спальня 1","Спальня 2","Спальня 3","Ванная 2","Ванная 3"],stairsDown:"Коридор 1 этажа",stairsUp:"Чердак"},"Спальня 1":{actions:["Лечь на кровать","Смотреть в окно","Читать книгу"],neighbors:["Коридор 2 этажа"]},"Спальня 2":{actions:["Лечь на кровать","Слушать музыку","Медитировать"],neighbors:["Коридор 2 этажа"]},"Спальня 3":{actions:["Лечь на кровать","Играть в телефоне","Смотреть в окно"],neighbors:["Коридор 2 этажа"]},"Ванная 2":{actions:["Принять ванну","Чистить зубы"],neighbors:["Коридор 2 этажа"]},"Ванная 3":{actions:["Принять душ","Умыться"],neighbors:["Коридор 2 этажа"]},"Чердак":{actions:["Осмотреть старые вещи","Смотреть в окно крыши","Включить лампу"],neighbors:["Коридор 2 этажа"]}};
let myId,myName,myRoom="Коридор 1 этажа",ws;
const chatEl=document.getElementById("chat"),actsEl=document.getElementById("acts"),roomBadge=document.getElementById("roomBadge"),cntEl=document.getElementById("cnt"),msgInp=document.getElementById("msgInp"),loginModal=document.getElementById("loginModal"),nickInp=document.getElementById("nickInp"),gameEl=document.getElementById("game");
function addSys(t){let d=document.createElement("div");d.className="msg sys";d.textContent=t;chatEl.appendChild(d);chatEl.scrollTop=chatEl.scrollHeight}
function addAct(t){let d=document.createElement("div");d.className="msg act";d.textContent=t;chatEl.appendChild(d);chatEl.scrollTop=chatEl.scrollHeight}
function addSp(spk,t){let d=document.createElement("div");d.className="msg sp";d.innerHTML="<b>"+spk+"</b>"+t;chatEl.appendChild(d);chatEl.scrollTop=chatEl.scrollHeight}
function addPm(t){let d=document.createElement("div");d.className="msg pm";d.textContent=t;chatEl.appendChild(d);chatEl.scrollTop=chatEl.scrollHeight}
function renderActs(){let rd=ROOMS[myRoom];if(!rd)return;actsEl.innerHTML="";rd.actions.forEach(a=>{let b=document.createElement("button");b.className="btn";b.textContent=a;b.onclick=()=>doAction(a);actsEl.appendChild(b)});rd.neighbors.forEach(n=>{let b=document.createElement("button");b.className="btn nav";b.textContent=n;b.onclick=()=>moveTo(n);actsEl.appendChild(b)});if(rd.stairs){let b=document.createElement("button");b.className="btn stairs";b.textContent=rd.stairs;b.onclick=()=>moveTo(rd.stairs);actsEl.appendChild(b)}if(rd.stairsDown){let b=document.createElement("button");b.className="btn stairs";b.textContent=rd.stairsDown;b.onclick=()=>moveTo(rd.stairsDown);actsEl.appendChild(b)}if(rd.stairsUp){let b=document.createElement("button");b.className="btn stairs";b.textContent=rd.stairsUp;b.onclick=()=>moveTo(rd.stairsUp);actsEl.appendChild(b)}}
function doAction(a){addAct("Вы "+a.replace(/[^wsа-яё]/gi,"").trim());send({type:"action",action:a})}
function moveTo(target){let rd=ROOMS[myRoom],allowed=[...rd.neighbors];if(rd.stairs)allowed.push(rd.stairs);if(rd.stairsDown)allowed.push(rd.stairsDown);if(rd.stairsUp)allowed.push(rd.stairsUp);if(!allowed.includes(target)){addPm("Нельзя туда напрямую");return}if(myRoom===target){addPm("Вы уже здесь");return}myRoom=target;roomBadge.textContent=target;addSys("Вы перешли в: "+target);renderActs();send({type:"move",room:target})}
function sendMsg(){let txt=msgInp.value.trim();if(!txt)return;addSp("Вы",txt);send({type:"speech",message:txt});msgInp.value=""}
function send(data){if(ws&&ws.readyState===WebSocket.OPEN)ws.send(JSON.stringify(data))}
function connect(){ws=new WebSocket("wss://housegame-79bd.onrender.com/ws");ws.onopen=()=>{send({type:"set_name",name:myName});addSys("Подключено!")};ws.onmessage=e=>{let d=JSON.parse(e.data);if(d.type==="init"){myId=d.id;addSys("Вы: "+myName);addSys("Комната: "+myRoom);renderActs()}else if(d.type==="player_joined"){addSys(d.name+" присоединился")}else if(d.type==="player_moved"){addAct(d.name+" перешёл в "+d.room)}else if(d.type==="action"){addAct(d.name+" "+d.action)}else if(d.type==="speech"){addSp(d.name,d.message)}else if(d.type==="player_left"){addSys(d.name+" отключился")}};ws.onclose=()=>{addSys("Соединение потеряно...");setTimeout(connect,3000)}}
document.getElementById("joinBtn").onclick=()=>{let n=nickInp.value.trim();if(!n||n.length<2)return alert("Никнейм от 2 символов!");myName=n;loginModal.classList.add("hidden");gameEl.classList.remove("hidden");addSys("Вы: "+myName);roomBadge.textContent=myRoom;renderActs();connect()};
document.getElementById("sendBtn").onclick=sendMsg;msgInp.onkeypress=e=>{if(e.key==="Enter")sendMsg()};
</script>
</body>
</html>'''

async def index(request):
    return web.Response(text=HTML, content_type='text/html')

async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    
    player_id = str(id(ws))[-8:]
    player_name = 'Гость'
    player_room = DEFAULT_ROOM
    
    players[ws] = {'id': player_id, 'name': player_name, 'room': player_room}
    
    all_players = {}
    for w, p in players.items():
        all_players[p['id']] = {'name': p['name'], 'room': p['room']}
    
    await ws.send_json({
        'type': 'init',
        'id': player_id,
        'room': player_room,
        'players': all_players
    })
    
    for w in players:
        if w != ws:
            try:
                await w.send_json({'type': 'player_joined', 'id': player_id, 'name': player_name, 'room': player_room})
            except: pass
    
    try:
        async for msg in ws:
            try: data = json.loads(msg.data)
            except: continue
            t = data.get('type', '')
            if t == 'set_name':
                player_name = data.get('name', 'Гость')[:16]
                players[ws]['name'] = player_name
            elif t == 'move':
                players[ws]['room'] = data.get('room', player_room)
                for w in players:
                    if w != ws:
                        try: await w.send_json({'type': 'player_moved', 'id': player_id, 'name': player_name, 'room': players[ws]['room']})
                        except: pass
            elif t == 'action':
                room = players[ws]['room']
                for w in players:
                    if w != ws and players[w]['room'] == room:
                        try: await w.send_json({'type': 'action', 'name': player_name, 'action': data.get('action', '')})
                        except: pass
            elif t == 'speech':
                room = players[ws]['room']
                for w in players:
                    if w != ws and players[w]['room'] == room:
                        try: await w.send_json({'type': 'speech', 'name': player_name, 'message': data.get('message', '')})
                        except: pass
    except: pass
    finally:
        if ws in players:
            del players[ws]
            for w in players:
                try: await w.send_json({'type': 'player_left', 'id': player_id, 'name': player_name})
                except: pass
    return ws

app = web.Application()
app.router.add_get('/ws', websocket_handler)
app.router.add_get('/', index)

if __name__ == '__main__':
    web.run_app(app, port=int(os.environ.get('PORT', 8080)))
    web.run_app(app, port=port)

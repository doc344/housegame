import asyncio
import json
import os
from aiohttp import web

players = {}
rooms = {}

DEFAULT_ROOM = 'Коридор 1 этажа'

async def websocket_handler(request):
    ws = web.WebSocketResponse()
    await ws.prepare(request)
    
    player_id = str(id(ws))[-8:]
    player_name = 'Гость'
    player_room = DEFAULT_ROOM
    
    players[ws] = {'id': player_id, 'name': player_name, 'room': player_room}
    
    # Отправляем инициализацию
    await ws.send_json({
        'type': 'init',
        'id': player_id,
        'room': player_room,
        'players': {p['id']: {'name': p['name'], 'room': p['room']} for p in players.values()}
    })
    
    # Уведомляем всех
    for w in players:
        if w != ws:
            await w.send_json({'type': 'player_joined', 'id': player_id, 'name': player_name, 'room': player_room})
    
    try:
        async for msg in ws:
            data = json.loads(msg.data)
            t = data.get('type', '')
            
            if t == 'set_name':
                player_name = data.get('name', 'Гость')[:16]
                players[ws]['name'] = player_name
                await ws.send_json({'type': 'name_set', 'name': player_name})
                
            elif t == 'move':
                old = players[ws]['room']
                new = data.get('room', old)
                players[ws]['room'] = new
                for w in players:
                    if w != ws:
                        await w.send_json({'type': 'player_moved', 'id': player_id, 'name': player_name, 'room': new, 'oldRoom': old})
                        
            elif t == 'action':
                room = players[ws]['room']
                action = data.get('action', '')
                for w in players:
                    if w != ws and players[w]['room'] == room:
                        await w.send_json({'type': 'action', 'name': player_name, 'action': action})
                        
            elif t == 'speech':
                room = players[ws]['room']
                message = data.get('message', '')
                for w in players:
                    if w != ws and players[w]['room'] == room:
                        await w.send_json({'type': 'speech', 'name': player_name, 'message': message})
    
    except:
        pass
    
    finally:
        if ws in players:
            del players[ws]
            for w in players:
                await w.send_json({'type': 'player_left', 'id': player_id, 'name': player_name})
    
    return ws

# Создаем приложение
app = web.Application()
app.router.add_get('/ws', websocket_handler)
app.router.add_static('/', path='static')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    web.run_app(app, port=port)

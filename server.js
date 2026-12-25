// Sonsuz Stickman - yerel ag sunucusu (ek paket gerektirmez)
const http = require('http'), fs = require('fs'), path = require('path'), os = require('os');
const PORT = 8000;
const GAME = path.join(__dirname, 'sonsuz_stickman.html');
const rooms = new Map();   // oda adi -> Map(id -> {res, name})
const where = new Map();   // oyuncu id -> oda adi

function send(room, m, skip, to) {
  const r = rooms.get(room);
  if (!r) return;
  const d = 'data: ' + JSON.stringify(m) + '\n\n';
  for (const [id, c] of r) {
    if (id === skip || (to && id !== to)) continue;
    c.res.write(d);
  }
}
const hostId = room => { const r = rooms.get(room); return r ? r.keys().next().value : undefined; };

http.createServer((req, res) => {
  const u = new URL(req.url, 'http://x');
  if (u.pathname === '/' || u.pathname === '/index.html') {
    fs.readFile(GAME, (e, b) => {
      if (e) { res.writeHead(404); return res.end('sonsuz_stickman.html bulunamadi'); }
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(b);
    });
  } else if (u.pathname === '/events') {
    const id = u.searchParams.get('id') || 'x';
    const room = (u.searchParams.get('room') || 'pve').slice(0, 12);
    const name = (u.searchParams.get('name') || 'Oyuncu').slice(0, 14);
    res.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache', 'Connection': 'keep-alive', 'Access-Control-Allow-Origin': '*' });
    if (!rooms.has(room)) rooms.set(room, new Map());
    rooms.get(room).set(id, { res, name });
    where.set(id, room);
    const players = [...rooms.get(room)].map(([k, v]) => ({ id: k, name: v.name }));
    res.write('data: ' + JSON.stringify({ t: 'welcome', host: hostId(room), players }) + '\n\n');
    send(room, { t: 'join', id, name }, id);
    const ping = setInterval(() => res.write(': ping\n\n'), 15000);
    req.on('close', () => {
      clearInterval(ping);
      const r = rooms.get(room);
      const wasHost = hostId(room) === id;
      if (r) { r.delete(id); if (!r.size) rooms.delete(room); }
      where.delete(id);
      send(room, { t: 'leave', id });
      if (wasHost && hostId(room)) send(room, { t: 'host', id: hostId(room) });
    });
  } else if (u.pathname === '/send' && req.method === 'POST') {
    const id = u.searchParams.get('id') || 'x';
    let b = '';
    req.on('data', c => b += c);
    req.on('end', () => {
      try { const m = JSON.parse(b); m.from = id; const room = where.get(id); if (room) send(room, m, id, m.to); } catch (e) {}
      res.writeHead(200, { 'Content-Length': 0, 'Access-Control-Allow-Origin': '*' });
      res.end();
    });
  } else if (req.method === 'OPTIONS') { res.writeHead(204, { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*' }); res.end();
  } else { res.writeHead(404); res.end(); }
}).listen(PORT, '0.0.0.0', () => {
  let ip = '127.0.0.1';
  for (const list of Object.values(os.networkInterfaces()))
    for (const i of list) if (i.family === 'IPv4' && !i.internal) ip = i.address;
  console.log('Sunucu calisiyor. Telefonlarda su adresi ac:');
  console.log('   http://' + ip + ':' + PORT);
});

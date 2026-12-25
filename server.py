#!/usr/bin/env python3
# Sonsuz Stickman - yerel ag sunucusu (ek paket gerektirmez)
import json, os, queue, socket, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = 8000
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "sonsuz_stickman.html")
rooms = {}   # oda adi -> {"clients": {id: {...}}, "order": [id]}
where = {}   # oyuncu id -> oda adi
lock = threading.Lock()


def send_to(room, msg, skip=None, to=None):
    data = json.dumps(msg)
    with lock:
        r = rooms.get(room)
        if not r:
            return
        for cid, c in list(r["clients"].items()):
            if cid == skip or (to and cid != to):
                continue
            if c["q"].qsize() < 300:
                c["q"].put(data)


def host_id(room):
    with lock:
        r = rooms.get(room)
        return r["order"][0] if r and r["order"] else None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            try:
                body = open(GAME, "rb").read()
            except OSError:
                self.send_error(404, "sonsuz_stickman.html bulunamadi")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif u.path == "/events":
            q = parse_qs(u.query)
            cid = q.get("id", ["x"])[0]
            room = q.get("room", ["pve"])[0][:12]
            name = q.get("name", ["Oyuncu"])[0][:14]
            box = queue.Queue()
            with lock:
                r = rooms.setdefault(room, {"clients": {}, "order": []})
                r["clients"][cid] = {"q": box, "name": name}
                r["order"].append(cid)
                where[cid] = room
                players = [{"id": k, "name": v["name"]} for k, v in r["clients"].items()]
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            box.put(json.dumps({"t": "welcome", "host": host_id(room), "players": players}))
            send_to(room, {"t": "join", "id": cid, "name": name}, skip=cid)
            try:
                while True:
                    try:
                        data = box.get(timeout=15)
                        self.wfile.write(("data: " + data + "\n\n").encode())
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                with lock:
                    r = rooms.get(room)
                    was_host = bool(r and r["order"] and r["order"][0] == cid)
                    if r:
                        r["clients"].pop(cid, None)
                        if cid in r["order"]:
                            r["order"].remove(cid)
                        if not r["order"]:
                            rooms.pop(room, None)
                    where.pop(cid, None)
                send_to(room, {"t": "leave", "id": cid})
                if was_host and host_id(room):
                    send_to(room, {"t": "host", "id": host_id(room)})
        else:
            self.send_error(404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/send":
            cid = parse_qs(u.query).get("id", ["x"])[0]
            n = int(self.headers.get("Content-Length", 0))
            try:
                m = json.loads(self.rfile.read(n) or b"{}")
                m["from"] = cid
                room = where.get(cid)
                if room:
                    send_to(room, m, skip=cid, to=m.get("to"))
            except Exception:
                pass
            self.send_response(200)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_error(404)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    srv.daemon_threads = True
    print("Sunucu calisiyor. Telefonlarda su adresi ac:")
    print("   http://%s:%d" % (lan_ip(), PORT))
    print("Durdurmak icin Ctrl+C")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass

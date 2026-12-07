import os
import socket
import threading
import time
import json
import queue


def get_ip():
    hostname = socket.gethostname()
    IPAddr = socket.gethostbyname(hostname)
    print("Your Computer Name is:" + hostname)
    print("Your Computer IP Address is:" + IPAddr)

# Address the server binds to and clients connect to. Defaults to this
# machine; set CARD_GAME_HOST to play across a network, e.g. the server's
# LAN address on clients and 0.0.0.0 on the server.
HOST = os.environ.get('CARD_GAME_HOST', '127.0.0.1')
PORT = 8000


class NetworkObject:
    def __init__(self, port=PORT):
        self.client = self.create_socket()
        if isinstance(self, Server):
            self.client.bind((HOST, port))
            self.client.listen(5)
            print("Server is listening...")

        elif isinstance(self, Client):
            self.client.connect((HOST, port))

        self.thread = self.start_thread(self.on_thread)

    def create_socket(self) -> socket.socket:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        return client_socket

    def start_thread(self, target, args=()):
        # Daemon threads end with the program, so closing the game window
        # does not leave the process stuck on a blocking socket call.
        thread = threading.Thread(target=target, args=args, daemon=True)
        thread.start()
        return thread

    def receive(self, socket_obj: socket.socket):
        """Receive exactly one newline-delimited JSON message.

        TCP is a stream, so we keep a per-socket buffer and extract complete
        messages delimited by '\n'.
        """
        try:
            if not hasattr(self, "_buffers"):
                self._buffers = {}
            buf = self._buffers.get(socket_obj, b"")

            while True:
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if not line:
                        continue
                    payload = line.decode("utf-8")
                    obj = json.loads(payload)
                    self._buffers[socket_obj] = buf
                    return obj

                chunk = socket_obj.recv(4096)
                if not chunk:
                    # Socket closed
                    self._buffers[socket_obj] = b""
                    return None

                buf += chunk
                self._buffers[socket_obj] = buf

        except Exception as e:
            print(e)
            return None

    def send(self, socket_obj: socket.socket, data: dict):
        if data:
            msg = {**data, 'timestamp': time.time()}
            raw = (json.dumps(msg) + "\n").encode("utf-8")
            socket_obj.sendall(raw)



class Server(NetworkObject):
    def __init__(self, port=PORT):
        self.clients: list[socket.socket] = []
        # room_id -> room dict. Dict (not list) so ids are never reused and
        # empty rooms can be deleted safely; ids come from a counter
        self.rooms = {}
        # self.rooms["owner"] = 
        self.next_room_id = 0
        self.current_port = port

        self._clients_lock = threading.Lock()
        self._rooms_lock = threading.Lock()

        super().__init__(port=PORT)

    def remove_client_everywhere(self, client: socket.socket):
        # Remove from global client list
        with self._clients_lock:
            if client in self.clients:
                self.clients.remove(client)

        # Remove from any room, deleting rooms that become empty
        with self._rooms_lock:
            for room_id in list(self.rooms.keys()):
                room = self.rooms[room_id]
                if client in room['clients']:
                    room['clients'] = [c for c in room['clients'] if c != client]
                if not room['clients']:
                    del self.rooms[room_id]

    def on_thread(self):

        client_id = 0
        while True:
            client, address = self.client.accept()
            with self._clients_lock:
                self.clients.append(client)
            print("Connection established with", address)
            self.start_thread(self.client_thread, (client, client_id))
            client_id += 1


    def send_safe(self, socket_obj: socket.socket, msg_obj):
        """Send to one client, dropping it (and its empty room) on failure."""
        try:
            self.send(socket_obj, msg_obj)
        except (ConnectionError, OSError):
            print("Dropping unreachable client")
            self.remove_client_everywhere(socket_obj)

    def send_all(self, msg_obj):
        with self._clients_lock:
            clients_snapshot = list(self.clients)
        for c in clients_snapshot:
            self.send_safe(c, msg_obj)


    def client_thread(self, client: socket.socket, id):
        self.send(client, {'client_id': id})
        current_room = {} #{'room_id': int, 'clients': list[socket.socket]}

        def send_room(msg_obj):
            # Snapshot room clients to avoid concurrent mutation
            with self._rooms_lock:
                room_clients_snapshot = list(current_room['clients'])
            for c in room_clients_snapshot:
                if c != client:
                    self.send_safe(c, msg_obj)


        while True:
            try:
                # msg_obj has this format: {'action': 'data', 'timestamp': 1234567890.123}
                msg_obj = self.receive(client)
                print('msg_obj:', msg_obj)
                if not msg_obj:
                    # Clean disconnect: drop the client and tell the room
                    self.remove_client_everywhere(client)
                    if current_room:
                        send_room({'player_left': ''})
                    break
                if 'create_room' in msg_obj:
                    # if any(room['owner'] == client for room in self.rooms.values()):
                    #     continue
                    with self._rooms_lock:
                        room_id = self.next_room_id
                        self.next_room_id += 1
                        new_room = {'room_id': room_id, 'clients': [client]}
                        self.rooms[room_id] = new_room
                    
                    current_room = new_room
                    self.send_all({'room_id': room_id})
                    self.send(client, {'client_id': 0})
                    self.send(client, {'joined_room': room_id})
                elif 'get_rooms' in msg_obj:
                    with self._rooms_lock:
                        room_ids = list(self.rooms.keys())
                    self.send(client, {'room_ids': room_ids})
                elif 'join_room' in msg_obj:
                    room_id = msg_obj['join_room']
                    # Room may have been deleted (stale id from an old lobby)
                    current_room = self.rooms.get(room_id)
                    if not current_room:
                        continue

                    seats = []
                    should_broadcast = False
                    with self._rooms_lock:
                        if client not in current_room['clients']:
                            current_room['clients'].append(client)
                            # Seat ids are positions within the room (0/1), so they
                            # stay stable across client restarts/reconnects
                            seats = list(enumerate(current_room['clients']))
                            should_broadcast = len(current_room['clients']) == 2

                    for seat, room_client in seats:
                        self.send_safe(room_client, {'client_id': seat})

                    if should_broadcast:
                        with self._rooms_lock:
                            targets = list(current_room['clients'])
                        for c in targets:
                            self.send_safe(c, {'all_clients_connected': ''})
                elif 'leave_game' in msg_obj:
                    self.remove_client_everywhere(client)
                    if current_room:
                        send_room({'player_left': ''})
                    current_room = None
                elif current_room:
                    send_room(msg_obj)
            except ConnectionError:
                # Any socket failure: drop the client + stop this thread
                print(f"Connection issue with client {id}")
                self.remove_client_everywhere(client)
                if current_room:
                    send_room({'player_left': ''})
                return




class Client(NetworkObject):
    def __init__(self, port=PORT, update_game_state=lambda x: 0, on_client_connect=lambda: 0, wait_for_clients=True):
        self.client_id = 100
        self.on_client_connect = on_client_connect
        self.update_game_state = update_game_state
        self.messages = queue.Queue()
        self.room = None
        super().__init__(port=PORT)

    def on_thread(self):
        while True:
            try:
                msg = self.receive(self.client)
                if not msg:
                    break
                print('client thread:', msg)

                if 'client_id' in msg:
                    self.client_id = msg['client_id']

                self.messages.put(msg)
            except ConnectionError as e:
                print('Connection Error', e)
                return

    def send(self, data):
        super().send(self.client, data)

    def process_messages(self):
        while True:
            try:
                msg = self.messages.get_nowait()
            except queue.Empty:
                break
            self.update_game_state(msg)


from rtable import RoutingTable  # each router has its own rtable
from lsa import LSA
import socket
import networkx as nx
import time
import threading
import os

lsa_port = 5000
HELLO_INTERVAL = 2  # seconds between hello messages
LSA_INTERVAL = 2  # seconds between periodic lsa's
DEAD_CHECK_INTERVAL = 8  # check_dead runs every 8 s
MAX_MISSES = 5  # a neighbor is dead after 5 missed checks in a row (~40 s)


# note: seq_seen is not nested, we save the latest seq only
class Router:
    def __init__(self, id, neighbors, neighbors_add, all_ips):
        # topology, rtable, seq_seen and socket are created empty, not passed
        self.id = id
        self.neighbors = neighbors
        self.neighbors_add = neighbors_add
        self.all_ips = all_ips  # router id -> ip, to translate routes for linux
        self.my_seq = 0  # used to create lsa. seq_seen stores others' seq only
        self.topology = {}
        self.topology[self.id] = dict(neighbors)  # the database is about everyone,
        self.rtable = RoutingTable()  # the rtable is about itself only
        # latest seq seen per router, so old or repeated lsa's are dropped
        self.seq_seen = {}
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # udp
        self.socket.bind(("0.0.0.0", lsa_port))
        # need this for hello messages (check if there is a link failure)
        self.last_seen = {}
        self.missed_hellos = {}

    def listen(self):  # call this class's method in main
        # threads, since we want hello, periodic lsa and check_dead to run
        # at the same time as receiving messages
        threading.Thread(target=self.send_hello, daemon=True).start()
        threading.Thread(target=self.periodic_lsa, daemon=True).start()
        # from calculating whether it has been a long time we received a last message
        # to how many messages we haven't received like in assignment 3
        threading.Thread(target=self.check_dead, daemon=True).start()

        while True:
            msg = self.receive_msg()
            if msg is None:  # hello or query, already handled
                continue
            changed = self.flood_lsa(msg)
            if changed:
                self.compute_routes()

    def receive_msg(self):  # might receive lsa, hello or query message
        data, sender_add = self.socket.recvfrom(1024)  # 1024 - max buffer size in bytes
        temp = data.decode()

        if temp.startswith("HELLO:"):  # hello message
            sender_id = temp.split(":")[1]
            self.last_seen[sender_id] = time.time()  # need for check_dead
            return None
        elif temp.startswith("QUERY:"):
            destination = temp.split(":")[1]
            self.handle_query(destination, sender_add)
            return None
        else:
            res = LSA.from_json(temp)
            return res

    # if the seq is new meaning that the lsa message hasn't been seen before,
    # we update our topology map (graph). note: pass the whole lsa
    def flood_lsa(self, lsa):
        seq = lsa.seq
        sender_id = lsa.id
        neighbors = lsa.neighbors

        # what if we never saw that sender before? return -1 to not get KeyError
        last = self.seq_seen.get(sender_id, -1)
        if last >= seq:
            return False  # exit

        self.seq_seen[sender_id] = seq
        self.topology[sender_id] = neighbors

        # the lsa was converted to obj in receive_msg,
        # before sending it further, we have to convert it to bytes back
        data = lsa.to_json().encode()
        for neighbor_id in list(self.neighbors):
            add = self.neighbors_add[neighbor_id]
            try:
                self.socket.sendto(data, add)
            except OSError as e:
                print(f"flood {self.id} {neighbor_id} {e}")
        return True

    def compute_routes(self):  # note: this func updates, not creates the rtable
        # this is basically making a rtable upon the topology graph
        G = self.build_graph()

        # Dijkstra, includes routes to itself
        distances, paths = nx.single_source_dijkstra(G, self.id)

        oldver = dict(self.rtable.routes)
        self.rtable.clear_rtable(distances)

        for node in distances:
            if node == self.id:  # because paths[node][1] will not work for itself
                continue
            # destination, next_hop, cost
            self.rtable.update(node, paths[node][1], distances[node])

        if oldver != self.rtable.routes:
            print(f"[{self.id}] rtable updated: {self.rtable.routes}")

            # give the computed routes to the linux routing table
            for dest, (next_hop, cost) in self.rtable.routes.items():
                if dest in self.neighbors:
                    continue  # neighbors keep their direct /32 route
                os.system(
                    f"ip route replace {self.all_ips[dest]}/32 via {self.all_ips[next_hop]}"
                )

            # removing routes to routers that are no longer reachable
            for dest in oldver:
                if dest not in self.rtable.routes:
                    os.system(f"ip route del {self.all_ips[dest]}/32")

        # only r1 writes topology_process.txt, so 17 processes don't write the same file
        # (the database is the same for every router, just updated at different speed)
        if self.id == "R1":
            with open("topology_process.txt", "w", encoding="utf-8") as file:
                for key in self.topology.keys():  # but there will be duplicates (a b and b a)
                    for neighbor, cost in self.topology[key].items():
                        file.write(f"{key} {neighbor} {cost}\n")

    def build_graph(self):
        G = nx.Graph()
        G.add_node(self.id)
        for node, neighbors_dict in self.topology.items():
            for neighbor, cost in neighbors_dict.items():
                # connecting two points and memorizing the dist between them
                G.add_edge(node, neighbor, weight=cost)

        return G

    def send_lsa(self):  # we send to all neighbors, not one specific ip
        temp = LSA(self.id, self.neighbors, self.my_seq)
        res = temp.to_json()

        for neighbor_id in list(self.neighbors):
            add = self.neighbors_add[neighbor_id]
            try:
                self.socket.sendto(res.encode(), add)  # socket accepts bytes
            except OSError as e:
                print(f"LSA {self.id} {neighbor_id} {e}")

    def periodic_lsa(self):
        while True:
            time.sleep(LSA_INTERVAL)
            self.my_seq += 1
            self.send_lsa()

    def send_hello(self):  # aside from lsa we also send hello messages
        hello_msg = "HELLO:" + self.id

        while True:
            time.sleep(HELLO_INTERVAL)
            for neighbor_id in list(self.neighbors):
                add = self.neighbors_add[neighbor_id]
                try:
                    self.socket.sendto(hello_msg.encode(), add)
                except OSError as e:
                    print(f"{self.id} {neighbor_id} {e}")

    # might be too radical to consider "dead" just after the given period has passed, so
    # include counter like in assignment 3
    def check_dead(self):
        while True:
            time.sleep(DEAD_CHECK_INTERVAL)
            curr = time.time()

            for direct_neighbor in list(self.neighbors.keys()):  # we make a copy list
                # bc we cannot iterate and del elements at the same time
                if (curr - self.last_seen.get(direct_neighbor, 0)) > DEAD_CHECK_INTERVAL:
                    self.missed_hellos[direct_neighbor] = (
                        self.missed_hellos.get(direct_neighbor, 0) + 1
                    )
                else:
                    self.missed_hellos[direct_neighbor] = 0

                if self.missed_hellos.get(direct_neighbor, 0) >= MAX_MISSES:
                    del self.neighbors[direct_neighbor]
                    self.topology[self.id] = dict(self.neighbors)
                    self.compute_routes()
                    self.my_seq += 1
                    self.send_lsa()

    def handle_query(self, destination, sender_add):
        G = self.build_graph()

        try:
            path = nx.dijkstra_path(G, self.id, destination, weight="weight")
            res = "ROUTE:" + destination + ":" + " -> ".join(path)
        except nx.NetworkXNoPath:
            res = "UNREACHABLE:" + destination
        except nx.NodeNotFound:  # if there is no such destination
            res = "UNREACHABLE:" + destination
        self.socket.sendto(res.encode(), sender_add)

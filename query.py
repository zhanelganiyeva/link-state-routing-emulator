import socket
import sys
from router import lsa_port

# run on the router you ask, e.g. in mininet:
# R1 python3 query.py "R1" "R4" topology.txt
beginning_router = sys.argv[1]
ending_router = sys.argv[2]
topology_file = sys.argv[3] if len(sys.argv) > 3 else "topology.txt"

with open(topology_file, "r", encoding="utf-8") as file:
    target_ip = None
    for line in file:
        node1, node2, cost, ip1, ip2 = line.split()
        if node1 == beginning_router:
            target_ip = ip1
        elif node2 == beginning_router:
            target_ip = ip2

if target_ip is None:
    print(f"This {beginning_router} doesn't exist!")
    sys.exit()

client = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
client.settimeout(5.0)  # if node fails, then don't wait for it eternally
add = (target_ip, lsa_port)

# sending
msg = "QUERY:" + ending_router
client.sendto(msg.encode(), add)

# it can take forever to receive reply so
try:
    data, _ = client.recvfrom(1024)
    data = data.decode()
    print(data)
except socket.timeout:
    print("No reply")

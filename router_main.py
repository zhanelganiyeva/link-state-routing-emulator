"""
this file will be run on every mininet host. instead of making a sep file for each router
to read, we make one file, and extract the router id from the command line using sys
"""

from router import Router, lsa_port  # already imports other files
import sys  # handling the call of diff routers in terminal

if __name__ == "__main__":
    # if command line python3 router_main.py R1
    my_id = sys.argv[1]  # router id (e.g. R1)
    topology_file = sys.argv[2] if len(sys.argv) > 2 else "topology.txt"
    neighbors = {}
    neighbors_add = {}
    all_ips = {}  # ip of every router, to write routes into the linux table

    with open(topology_file, "r", encoding="utf-8") as file:
        for line in file:
            node1, node2, cost, ip1, ip2 = line.split()  # divide the string by spaces
            all_ips[node1] = ip1
            all_ips[node2] = ip2

            # even if we run just one program, we still specify the port as it's req for udp
            if node1 == my_id:
                neighbors[node2] = int(cost)
                neighbors_add[node2] = (ip2, lsa_port)
            elif node2 == my_id:
                neighbors[node1] = int(cost)
                neighbors_add[node1] = (ip1, lsa_port)

    # initialization
    r = Router(my_id, neighbors, neighbors_add, all_ips)
    r.listen()

import networkx as nx
import matplotlib.pyplot as plt
import sys  # decided to implement highlight of the specific route if user gives

# two routers they want to see the route between

G = nx.Graph()
topology_file = sys.argv[1] if len(sys.argv) > 1 else "topology_process.txt"
# if you don't specify the file this is the default
with open(topology_file, "r", encoding="utf-8") as file:
    # read not the static topology file (it will be used for rtables etc)
    # but the topology written by some of the nodes itself after there are changes
    for line in file:
        node1, node2, cost = line.split()
        G.add_edge(node1, node2, weight=int(cost))

pos = nx.spring_layout(G)  # this is an algorithm to make readable graph (visually)

# just visual settings
nx.draw(G, pos, with_labels=True)
if len(sys.argv) == 4:
    source = sys.argv[2]
    target = sys.argv[3]
    try:
        path = nx.dijkstra_path(G, source, target, weight="weight")
        path_edges = list(zip(path, path[1:]))  # to get links we want to highlight
        nx.draw_networkx_edges(G, pos, edgelist=path_edges, edge_color="red", width=3)
    except nx.NetworkXNoPath:
        print(f"No path between {source} and {target}")
    except nx.NodeNotFound:
        print(f"{source} or {target} is not in the topology")

plt.savefig("topology.png")
plt.show()

# examples of usage
# python3 visualize.py
# python3 visualize.py topology_process.txt
# python3 visualize.py topology_process.txt R1 R5 # will highlight
# but if you don't specify the file you cannot choose routers to highlight!
# inside mininet put names in "" (otherwise mininet replaces them with ips):
# R1 python3 visualize.py topology_process.txt "R1" "R5"

from mininet.net import Mininet
from mininet.cli import CLI
from mininet.link import TCLink
import sys

topology_file = sys.argv[1] if len(sys.argv) > 1 else "topology.txt"

hosts = {}  # router name -> its ip
links = []
hosts_obj = {}  # router name -> mininet host obj made upon it

with open(topology_file, "r", encoding="utf-8") as file:
    # variability (read diff topology.txt)
    for line in file:
        node1, node2, cost, ip1, ip2 = line.split()
        if node1 not in hosts.keys():
            hosts[node1] = set()  # we don't want same ip repeating
            hosts[node1].add(ip1)
        else:
            hosts[node1].add(ip1)

        # bc A, B and B, A are written under one case in the config file
        # so if some router has only 1 connection, it might appear in node2 only
        if node2 not in hosts.keys():
            hosts[node2] = set()
            hosts[node2].add(ip2)
        else:
            hosts[node2].add(ip2)

        links.append((node1, node2))

for node in hosts.keys():
    if len(hosts[node]) > 1:
        raise ValueError(f"{node} has inconsistent IPs!")

for key, values in hosts.items():
    hosts[key] = list(values)[0]  # take the router's single ip out of the set
    # bc in this project we assume 1 router = 1 ip

net = Mininet(link=TCLink)

for host in hosts.keys():
    hosts_obj[host] = net.addHost(host, ip=f"{hosts[host]}/24")  # router name str = obj

# link capacity & noise (delay, loss)
# we know for sure that each pair was written once in the config
for link in links:
    net.addLink(
        hosts_obj[link[0]],
        hosts_obj[link[1]],
        bw=10,
        delay="5ms",
        loss=1,
    )

net.start()

for host in hosts_obj:
    hosts_obj[host].cmd("sysctl -w net.ipv4.ip_forward=1")  # enable forwarding
    for intf in hosts_obj[host].intfList():
        if intf.name != "lo":
            hosts_obj[host].cmd(f"ip addr add {hosts[host]}/24 dev {intf.name}")

# /32 route to each neighbor through the right interface
# (mininet numbers interfaces in the order of addLink)
router_interfaces = {}

for link in links:
    node1 = link[0]
    node2 = link[1]

    hosts_obj[node1].cmd(
        f"ip route add {hosts[node2]}/32 dev {node1}-eth{router_interfaces.get(node1, 0)}"
    )
    hosts_obj[node2].cmd(
        f"ip route add {hosts[node1]}/32 dev {node2}-eth{router_interfaces.get(node2, 0)}"
    )

    router_interfaces[node1] = router_interfaces.get(node1, 0) + 1
    router_interfaces[node2] = router_interfaces.get(node2, 0) + 1

for host in hosts_obj.keys():
    hosts_obj[host].cmd(
        f"python3 -u router_main.py {host} {topology_file} > {host}.log 2>&1 &"
    )  # & so sessions don't delay each other

CLI(net)  # manual testing ping, link down
net.stop()  # exit the terminal

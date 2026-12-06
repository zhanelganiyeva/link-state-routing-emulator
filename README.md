# Link-State Routing Protocol Emulator with Visualizer

## Description

This project demonstrates the working principle of routing protocols visually for better comprehension. The routing protocol implemented in this project was inspired by OSPF, but was simplified in terms of types of LSA and areas of network. Aside from that, this protocol, in comparison to the original OSPF, runs on UDP, so it does use ports. Similarly to OSPF, this protocol is dynamic routing and uses a Dijkstra/SPF for identifying best routes.

This project demonstrates the steps as:

1. each router (on Mininet) exchanging information about its neighbors via LSA messages,
2. each router constructing its own database of who is connected to who (what makes this approach a decentralized way of making routing decisions, having no single controller),
3. as a result of exchange, the databases become identical, and based on them, the shortest routes are calculated using Dijkstra algorithm,
4. these routes are saved in routing tables of each router and installed into the Linux routing table, so ping and traceroute follow them.

The details are described in [Properties](#properties) and [Files & Functions](#files--functions).

## Implementation

1. Mininet on Linux VM
2. MobaXterm to SSH into VM from Win and show GUI
3. Python script to run the program on Mininet hosts
4. Python sockets, threading and JSON
5. networkx for graphs and built-in Dijkstra
6. matplotlib for topology visualization
7. tcpdump/Wireshark to check packets

## Requirements

- Mininet on a Linux VM (root access needed)
- Python 3 with networkx and matplotlib
- Optional: MobaXterm (SSH + GUI from Windows), Wireshark

## Properties

This protocol is:

1. Decentralized way of making routing decisions meaning no single SDN controller, control planes are on their own. The advantage is that there is no single point of failure. The disadvantage is that we have to wait for each router to construct their own table.
2. Dynamic routing protocol and to be specific link-state routing subtype meaning it uses a SPF algorithm and updates routes every time there is a change in topology.
3. Flooding with sequence numbers, so as LSA is sent once and then distributed, whether the node has seen the specific LSA message already or not is checked.
4. Aside from LSA sequence check, there is also a link failure detection through Hello messages sent by routers as an indicator/reminder of being up to use. Not only through the dead interval, but also considering the number of misses.
5. Shortest path by cost, not number of hops.

## Files & Functions

Topology files contain not only hosts and their IP addresses but also connections so when the script is launched it reads the links from the file. Note that this is the overall picture and when routers construct their own tables they read only information about themselves (who are their neighbors or whose neighbors they are) because just like in a real process they have to exchange the information they have so far. Also, in the topology file R1-R2 and R2-R1 (for example) are not duplicated as this is the same link that is written just once.

Classes LSA, Router and Routing Table with routers reading LSA messages and constructing routing tables upon them:

| File        | What it does                                                                                                                                                                                                                                               |
| ----------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `lsa.py`    | stores own id, neighbors along with costs per link to each one, sequence numbers, methods for serialization                                                                                                                                                |
| `rtable.py` | updates by creating if there is not one yet or rewriting the destination-next_hop-cost for the sole router it was called on, clears the table from routers that are no longer returned by Dijkstra (unreachable)                                           |
| `router.py` | the main logic with handling 3 types of messages (Hello, 1 type of LSA, Query). `listen()` receives messages, with threading - for Hello and LSA being able to be handled at the same time. Also installs the computed routes into the Linux routing table |

Other files:

| File                                   | What it does                                                                                                                                                 |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `router_main.py`                       | reads a topology file and creates a router based on entries where it's mentioned                                                                             |
| `mininet_topo.py`                      | script that builds the Mininet network assigning addresses, enabling forwarding and starting all routers                                                     |
| `query.py`                             | script that resembles a traceroute (route lookup), called to know an exact route between 2 given nodes. Must run on the router you want to make a route from |
| `visualize.py`                         | draws the topology known by R1 (`topology_process.txt`)                                                                                                      |
| `topology.txt`, `topology_complex.txt` | 5 routers and 17 routers, format `node1 node2 cost ip1 ip2` (each router has 1 ip)                                                                           |

## How to Run

1. Launch Mininet. I launched on VM because I work from Win.
2. If using VM, SSH through MobaXterm to be able to see the GUI. To be specific, get IP address of VM via `ip -br a`. And start the SSH session, enter password.
3. `cd` into the project folder. If there are ongoing Mininet processes, reset using `sudo mn -c`. Then run:

   ```bash
   sudo python3 mininet_topo.py <insert the topology file you want to run>
   ```

   `mininet_topo.py` is a script written for the Mininet in Python that will run the main program with the specified topology file. Supporting different topologies is for variability (different number of nodes, different dependencies, etc.)

4. Wait for all routers to exchange LSA. Do not exit the Mininet while testing.

## Useful Commands (in Mininet)

```bash
# routing table of a router (or just open R1.log)
R1 tail -n 1 R1.log

# all routing tables
R1 tail -q -n 1 R*.log

# Linux routing table
R1 ip route

# route lookup (routers in "" to not be replaced with IPs)
R1 python3 query.py "R1" "R4" topology.txt

# packet forwarding
R1 ping -c 2 10.0.0.4
R1 traceroute -n 10.0.0.4

# all pairs
pingall

# link failure (must wait around 1 minute because of check_dead's 5 misses)
link R5 R7 down

# watching packets
R2 tcpdump -i any -n -c 10 udp port 5000

# check if a router crashed
R1 grep -l Traceback R*.log

# visualization (saves topology.png)
R1 python3 visualize.py topology_process.txt "R1" "R4"
```

Visualization in a normal VM terminal (not in Mininet CLI) while Mininet is running also highlights the route:

```bash
python3 visualize.py topology_process.txt R1 R4
```

## Test Cases

### `topology.txt`

**Forwarding through R2**

```bash
R1 ip route
R1 ping -c 2 10.0.0.4
R1 traceroute -n 10.0.0.4
```

Expected: route `10.0.0.4 via 10.0.0.2`; traceroute `10.0.0.2 -> 10.0.0.4`

**Wireshark**

```bash
R2 tcpdump -i any -n -w r2.pcap &
R1 ping -c 3 10.0.0.4
R2 pkill tcpdump
wireshark r2.pcap    # second terminal, filter: icmp
```

Expected: each packet appears twice at R2, TTL 64 -> 63

### `topology_complex.txt`

**Flooding**

```bash
R1 tail -q -n 1 R*.log
```

Expected: every router knows all 16 other routers

**R1 -> R15 (same hops, different cost)**

```bash
R1 python3 query.py "R1" "R15" topology_complex.txt
R1 traceroute -n 10.0.0.15
```

Expected: R1 -> R4 -> R15, cost 3

**R11 -> R15 (same cost, different hops)**

```bash
R11 python3 query.py "R11" "R15" topology_complex.txt
R11 traceroute -n 10.0.0.15
```

Expected: one of the cost-6 paths, not R11 -> R13 -> R15 (cost 7)

**R13 -> R4 (cost over hops)**

```bash
R13 python3 query.py "R13" "R4" topology_complex.txt
R13 traceroute -n 10.0.0.4
```

Expected: a cost-5 path, not R13 -> R15 -> R4 (cost 6)

**Link failure, R3 -> R7**

```bash
R3 python3 query.py "R3" "R7" topology_complex.txt
link R1 R5 down          # wait for 1 minute
R3 python3 query.py "R3" "R7" topology_complex.txt
R3 traceroute -n 10.0.0.7
```

Expected: R3 -> R1 -> R5 -> R7 (cost 4) changes to R3 -> R1 -> R4 -> R7 (cost 6)

**R5 loses its links one by one** (after the R3 -> R7 test, R1-R5 is already down)

```bash
link R5 R7 down          # wait for 1 minute
R3 python3 query.py "R3" "R5" topology_complex.txt
link R5 R10 down         # wait for 1 minute
R3 python3 query.py "R3" "R5" topology_complex.txt
```

Expected: reachable via R10 after the first failure; after the last one R5 still appears (known limitation)

**Isolated router** (fresh network)

```bash
link R1 R2 down          # wait for 1 minute
R1 tail -n 1 R1.log
R1 python3 visualize.py topology_process.txt "R17" "R2"
```

Expected (known limitation): R2 stays in the tables and in the picture

## Limitations

1. Instead of raw IP, run on UDP with LSA port 5000 and no multicast enabled -> unicast
2. We only remove neighbors, but not add them back meaning you might put links down as multiple, but for one to be up again, rerun the script
3. When there is an isolated router meaning it could have had one link only which has failed, then because we don't check on two sides, one of router will consider the other one dead -> the "dead" router still appears

## References

1. _Computer Networking: A Top-down Approach_ (Chapter 4) by Jim Kurose and Keith W. Ross

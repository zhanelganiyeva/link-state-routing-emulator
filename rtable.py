"""
after using lsa messages to produce SPT, we build an rtable upon that so
Dijkstra (router's method) -> rtable class to save info -> next routing decisions
"""


class RoutingTable:
    def __init__(self):
        # create an empty dict first, bc we don't need to have a route immediately
        # note: a table must exist even before the Dijkstra is first run bc the working principle is
        # to update a table throughout the life of router
        self.routes = {}

    def update(self, destination, next_hop, cost):
        self.routes[destination] = [next_hop, cost]

    def clear_rtable(self, distances):  # remove routers Dijkstra can no longer reach
        for entry in list(self.routes.keys()):
            if entry not in distances:
                del self.routes[entry]

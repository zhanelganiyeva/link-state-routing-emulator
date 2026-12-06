"""
links are point-to-point -> one lsa type
"""

import json  # py's objects exist in memory, so we convert

# it into text before transmitting over the network


class LSA:
    def __init__(self, id, neighbors, seq):
        # in real ospf lsa's have ip, but that's because they use subnets
        self.id = id
        self.neighbors = neighbors  # dict {neighbor's id: cost}, direct lookup by name
        self.seq = seq  # to keep track of version

    def to_dict(self):
        return {"id": self.id, "neighbors": self.neighbors, "seq": self.seq}

    def to_json(self):  # convert obj -> text
        return json.dumps(self.to_dict())

    @staticmethod  # static: no lsa obj exists yet, we build one from text
    def from_json(text):
        temp = json.loads(text)  # convert text -> dict (opposite of to_dict)

        res = LSA(temp["id"], temp["neighbors"], temp["seq"])
        return res

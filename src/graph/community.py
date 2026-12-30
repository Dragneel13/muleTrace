import networkx as nx

def components(edges,weight):
    graph=nx.MultiDiGraph()
    local=nx.Graph()
    for e in edges:
        a,b=e['src'],e['dst']
        graph.add_edge(a,b,key=e['id'])
        w=local.get_edge_data(a,b,{}).get('weight',0)
        local.add_edge(a,b,weight=w+1 if weight=='count' else 1)
    return {k:sorted(sorted(c) for c in v) for k,v in dict(
        weak=nx.weakly_connected_components(graph),strong=nx.strongly_connected_components(graph),
        communities=nx.community.louvain_communities(local,seed=2027) if edges else []).items()}


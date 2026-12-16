"""A reviewed recap goes directly to production. Only optional local speech synthesis is needed."""

from strands.multiagent.graph import Graph, GraphBuilder

from reelhive.agents.reviewer import ReviewNode
from reelhive.graphs.production import review_passed
from reelhive.nodes.brief_node import BriefNode
from reelhive.nodes.master_node import MasterNode
from reelhive.nodes.recap_node import RecapNode
from reelhive.nodes.render_node import RenderNode


def build_recap_graph() -> Graph:
    graph = GraphBuilder()
    for node in (BriefNode(), RecapNode(), RenderNode(), ReviewNode(), MasterNode()):
        graph.add_node(node, node.name)
    graph.set_entry_point("brief")
    graph.add_edge("brief", "scenes")
    graph.add_edge("scenes", "render")
    graph.add_edge("render", "review")
    graph.add_edge("review", "master", condition=review_passed)
    graph.set_max_node_executions(5)
    return graph.build()

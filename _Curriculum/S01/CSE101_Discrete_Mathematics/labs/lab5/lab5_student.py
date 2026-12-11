"""Lab 5: graphs and Boolean functions. Replace every 'raise NotImplementedError'.

An undirected graph is a dict {vertex: set of neighbours}; every edge is stored twice. No loops, no parallel edges.
A directed graph is a dict {vertex: set of vertices its arrows point to}. Every vertex is a key.
Several functions return a certificate: something that lets anybody check the answer without trusting your program.
"""


def is_connected(graph):
    """True if there is a path between every two vertices. The graph with no vertices counts as connected here."""
    raise NotImplementedError


def is_tree(graph):
    """True if the graph has at least one vertex, is connected and has no cycle."""
    raise NotImplementedError


def two_colour(graph):
    """('bipartite', {vertex: 0 or 1}) with different colours at the two ends of every edge, or
    ('odd cycle', [v0, v1, ..., vk]) with k + 1 different vertices, k + 1 odd, neighbours in the list adjacent, vk adjacent to v0."""
    raise NotImplementedError


def euler_kind(graph):
    """'circuit', 'path' or 'none' for an Eulerian circuit, an open Eulerian path, or neither.
    Vertices without edges do not matter; all edges must lie in one piece. A graph without edges counts as 'circuit'."""
    raise NotImplementedError


def topological_order(digraph):
    """('order', [all vertices]) with every arrow pointing from earlier to later, or
    ('cycle', [v0, ..., vk]) with arrows v0->v1->...->vk->v0 and no vertex twice (a loop v->v gives [v]). The grader has a chain of 301 vertices."""
    raise NotImplementedError


def chromatic_number(graph):
    """The smallest number of colours. The graph with no vertices needs 0. Graphs in the grader have at most 6 vertices, so trying everything is allowed."""
    raise NotImplementedError


def minterms(f, n):
    """The rows (tuples of 0 and 1, in counting order) in which f gives 1."""
    raise NotImplementedError


def evaluate_sop(terms, row):
    """The value (0 or 1) of the sum of products with these minterms in the given row. Calculate it with AND, OR and NOT."""
    raise NotImplementedError


def has_all(permissions, needed):
    """True if every bit of needed is set in permissions."""
    raise NotImplementedError


def has_any(permissions, needed):
    """True if at least one bit of needed is set in permissions."""
    raise NotImplementedError

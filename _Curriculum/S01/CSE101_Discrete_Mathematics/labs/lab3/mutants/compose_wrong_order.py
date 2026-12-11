# Wrong on purpose: first g, then f
def compose(g, f):
    return {x: f[g[x]] for x in g}

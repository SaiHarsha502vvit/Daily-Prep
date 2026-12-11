# Wrong on purpose: a lonely vertex without edges spoils everything
_e = euler_kind


def euler_kind(graph):
    return _e(graph) if is_connected(graph) else 'none'

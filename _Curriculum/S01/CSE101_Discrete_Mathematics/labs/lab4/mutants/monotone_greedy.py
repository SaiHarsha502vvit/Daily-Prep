# Wrong on purpose: takes every larger number greedily
def monotone(seq):
    best = []
    for sign in (1, -1):
        run = [seq[0]]
        for x in seq[1:]:
            if sign * x > sign * run[-1]:
                run.append(x)
        best = max(best, run, key=len)
    return best

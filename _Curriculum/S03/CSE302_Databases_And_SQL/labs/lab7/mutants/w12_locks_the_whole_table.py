"""Lab 7, a WRONG solution for testing the grader: correct results, but every transfer waits for every other"""
import random
import time


def conflict_graph(schedule):
    edges = set()
    for i, (a, op_a, x) in enumerate(schedule):
        for b, op_b, y in schedule[i + 1:]:
            if a != b and x == y and "w" in (op_a, op_b):
                edges.add((a, b))
    return edges


def serial_order(schedule):
    left = {t for t, _, _ in schedule}
    edges = conflict_graph(schedule)
    order = []
    while left:
        free = [t for t in sorted(left) if not any(b == t and a in left for a, b in edges)]
        if not free:
            return None                                   # everybody left has somebody before them: a cycle
        order.append(free[0])
        left.remove(free[0])
    return order


def is_visible(version, snapshot, status, me):
    low, high, running = snapshot

    def in_the_photo(x):
        if x == me:
            return True
        if x >= high or x in running:
            return False                                  # not finished at that moment, whatever happened later
        return status(x) == "committed"
    creator, ender = version
    return in_the_photo(creator) and not (ender is not None and in_the_photo(ender))


class LockManager:
    def __init__(self):
        self.holders = {}                                 # item -> {transaction: mode}
        self.queue = {}                                   # item -> [(transaction, mode), ...] in order of arrival

    @staticmethod
    def conflict(a, b):
        return "X" in (a, b)

    def _fits(self, t, item, mode):
        return not any(o != t and self.conflict(m, mode) for o, m in self.holders.get(item, {}).items())

    def _waits_for(self):
        """Who waits for whom: conflicting holders, and conflicting requests further ahead in the queue."""
        g = {}
        for item, q in self.queue.items():
            for i, (t, mode) in enumerate(q):
                ahead = list(self.holders.get(item, {}).items()) + q[:i]
                g[t] = {o for o, m in ahead if o != t and self.conflict(m, mode)}
        return g

    def _in_a_circle(self, t):
        g, stack, seen = self._waits_for(), [t], set()
        while stack:
            for o in g.get(stack.pop(), ()):
                if o == t:
                    return True
                if o not in seen:
                    seen.add(o)
                    stack.append(o)
        return False

    def acquire(self, t, item, mode):
        holders = self.holders.setdefault(item, {})
        queue = self.queue.setdefault(item, [])
        if holders.get(t) in ("X", mode):
            return "granted"
        upgrade = t in holders
        if self._fits(t, item, mode) and (upgrade or not queue):
            holders[t] = mode
            return "granted"
        queue.insert(0 if upgrade else len(queue), (t, mode))
        if self._in_a_circle(t):
            queue.remove((t, mode))
            return "deadlock"
        return "wait"

    def release_all(self, t):
        granted = []
        for item in sorted(self.queue):
            self.holders[item].pop(t, None)
            queue = self.queue[item]
            queue[:] = [w for w in queue if w[0] != t]
            while queue and self._fits(queue[0][0], item, queue[0][1]):
                w, mode = queue.pop(0)
                self.holders[item][w] = mode
                granted.append((w, item, mode))
        return granted


def in_transaction(session, level, work):
    """Run work() in a transaction and repeat all of it when the server asks for that."""
    for attempt in range(100):
        session.run("begin transaction isolation level " + level)
        try:
            result = work()
            session.run("commit")
            return result
        except Exception as e:
            session.run("rollback")
            if getattr(e, "sqlstate", None) not in ("40001", "40P01"):
                raise
            time.sleep(random.uniform(0, 0.02 * min(attempt + 1, 10)))
    raise RuntimeError("gave up")


def transfer(session, source, target, amount):
    def work():
        session.run("lock table account in share row exclusive mode")
        rows = session.run("select id, balance from account where id in (%d, %d) order by id for update" % (source, target))
        if int(dict(rows)[str(source)]) < amount:
            return False
        session.run("update account set balance = balance - %d where id = %d" % (amount, source))
        session.run("update account set balance = balance + %d where id = %d" % (amount, target))
        return True
    return in_transaction(session, "read committed", work)


def sign_off(session, doctor):
    def work():
        on_call = {r[0] for r in session.run("select name from doctor where on_call order by name for update")}
        if not on_call - {doctor}:
            return False
        session.run("update doctor set on_call = false where name = '%s'" % doctor.replace("'", "''"))
        return True
    return in_transaction(session, "read committed", work)


def book_seat(session, event, holder):
    def work():
        capacity = int(session.run("select capacity from event where id = %d for update" % event)[0][0])
        taken = int(session.run("select count(*) from seat where event_id = %d" % event)[0][0])
        if taken >= capacity:
            return False
        session.run("insert into seat values (%d, '%s')" % (event, holder.replace("'", "''")))
        return True
    return in_transaction(session, "read committed", work)

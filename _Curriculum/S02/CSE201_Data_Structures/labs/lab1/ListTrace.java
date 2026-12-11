import java.util.ArrayList;
import java.util.List;

/**
 * Lecture L03: linked lists drawn after every single pointer assignment, in the right order and in the wrong order,
 * plus the two-stack queue step by step and the sentinel list without its emptiness guard. Every command prints Markdown.
 * Usage: java ListTrace insert | insertwrong | insertsingly | insertsinglywrong | removewrong | removeright | singlytail | twostacks | noguard
 */
public class ListTrace {
    static final class N {
        final String name;
        N next, prev;
        N(String name) { this.name = name; }
    }

    static void row(Object... cells) {
        StringBuilder sb = new StringBuilder("|");
        for (Object c : cells) sb.append(' ').append(c).append(" |");
        System.out.println(sb);
    }

    static void head(String... cols) {
        row((Object[]) cols);
        Object[] d = new Object[cols.length];
        java.util.Arrays.fill(d, "---");
        row(d);
    }

    static String nm(N n) { return n == null ? "null" : n.name; }

    /** follows next (or prev) from start for at most 12 hops; stops at null; marks a repeat with "(repeats)" */
    static String chain(N start, boolean forward, N stopAt) {
        StringBuilder sb = new StringBuilder(start.name);
        N n = start;
        List<N> seen = new ArrayList<N>();
        seen.add(n);
        for (int i = 0; i < 12; i++) {
            n = forward ? n.next : n.prev;
            sb.append(" -> ").append(nm(n));
            if (n == null) return sb.toString();
            if (n == stopAt) return sb.toString();
            if (seen.contains(n)) return sb.append(" -> ... (goes round in a loop)").toString();
            seen.add(n);
        }
        return sb.toString();
    }

    /** the nodes of "all" that the forward chain from start never reaches */
    static String lost(N start, N[] all, N stopAt) {
        List<N> seen = new ArrayList<N>();
        N n = start;
        for (int i = 0; i < 20 && n != null; i++) {
            if (seen.contains(n)) break;
            seen.add(n);
            n = n.next;
            if (n == stopAt) break;
        }
        StringBuilder sb = new StringBuilder();
        for (N a : all) if (!seen.contains(a)) sb.append(sb.length() > 0 ? ", " : "").append(a.name);
        return sb.length() == 0 ? "none" : sb.toString();
    }

    // ------------------------------------------------------------------ circular list with sentinel S
    static void doublyState(String stmt, N s, N a, N b, N c, N[] all) {
        row(stmt, "B.prev = " + nm(b.prev) + ", B.next = " + nm(b.next), "A.next = " + nm(a.next) + ", C.prev = " + nm(c.prev),
                chain(s, true, s), chain(s, false, s), lost(s, all, s));
    }

    static N[] makeAC(N s, N a, N c) {
        s.next = a; a.next = c; c.next = s;
        s.prev = c; c.prev = a; a.prev = s;
        return new N[] {a, c};
    }

    static void insert(boolean right) {
        N s = new N("S"), a = new N("A"), b = new N("B"), c = new N("C");
        makeAC(s, a, c);
        N[] all = {a, b, c};
        head("after this statement", "the new node B", "its neighbours", "forward chain from S (next)", "backward chain from S (prev)", "nodes the forward chain misses");
        doublyState("before: B is not linked in", s, a, b, c, all);
        if (right) {
            N p = a, n = b;
            N q = p.next;           doublyState("`q = p.next`  (q is C; nothing changes in the list)", s, a, b, c, all);
            n.prev = p;             doublyState("`n.prev = p`", s, a, b, c, all);
            n.next = q;             doublyState("`n.next = q`", s, a, b, c, all);
            p.next = n;             doublyState("`p.next = n`", s, a, b, c, all);
            q.prev = n;             doublyState("`q.prev = n`", s, a, b, c, all);
        } else {
            N p = a, n = b;
            p.next = n;             doublyState("`p.next = n`", s, a, b, c, all);
            n.next = p.next;        doublyState("`n.next = p.next`  (p.next is B by now)", s, a, b, c, all);
            n.prev = p;             doublyState("`n.prev = p`", s, a, b, c, all);
            n.next.prev = n;        doublyState("`n.next.prev = n`  (n.next is B itself)", s, a, b, c, all);
        }
    }

    // ------------------------------------------------------------------ singly list
    static void singlyState(String stmt, N h, N[] all) {
        row(stmt, chain(h, true, null), lost(h, all, null));
    }

    static void removeSingly(boolean right) {
        N a = new N("A"), b = new N("B"), c = new N("C");
        a.next = b; b.next = c;
        N[] all = {a, b, c};
        head("after this statement", "chain from the head A", "nodes the chain misses");
        singlyState("before: remove B", a, all);
        if (right) {
            a.next = b.next;        singlyState("`A.next = B.next`  (one statement)", a, all);
            b.next = null;          singlyState("`B.next = null`  (afterwards, so that B no longer holds on to C)", a, all);
        } else {
            b.next = null;          singlyState("`B.next = null`  (cleaning up B first)", a, all);
            a.next = b.next;        singlyState("`A.next = B.next`  (B.next is null by now)", a, all);
        }
    }

    static void insertSingly(boolean right) {
        N a = new N("A"), b = new N("B"), c = new N("C");
        a.next = c;
        N[] all = {a, b, c};
        head("after this statement", "chain from the head A", "nodes the chain misses", "B.next");
        row("before: B is not linked in", chain(a, true, null), lost(a, all, null), nm(b.next));
        if (right) {
            b.next = a.next;  row("`B.next = A.next`", chain(a, true, null), lost(a, all, null), nm(b.next));
            a.next = b;       row("`A.next = B`", chain(a, true, null), lost(a, all, null), nm(b.next));
        } else {
            a.next = b;       row("`A.next = B`", chain(a, true, null), lost(a, all, null), nm(b.next));
            b.next = a.next;  row("`B.next = A.next`  (A.next is B by now)", chain(a, true, null), lost(a, all, null), nm(b.next));
        }
    }

    static void singlyTail() {
        int n = 1000;
        N[] nodes = new N[n];
        for (int i = 0; i < n; i++) { nodes[i] = new N("n" + (i + 1)); if (i > 0) nodes[i - 1].next = nodes[i]; }
        N head = nodes[0], tail = nodes[n - 1];
        long hops = 0;
        N p = head;
        while (p.next != tail) { p = p.next; hops++; }
        System.out.println("singly linked, head and tail, " + n + " nodes: removeLast walks " + hops + " hops to reach the node before the tail (" + p.name + ")");
        System.out.println("addLast: tail.next = new node; tail = new node: 0 hops, 2 pointer writes");
        System.out.println("doubly linked: tail.prev is the node before the tail: 0 hops, 2 pointer writes");
    }

    // ------------------------------------------------------------------ two stacks
    static void twoStacks() {
        List<Integer> in = new ArrayList<Integer>(), out = new ArrayList<Integer>();
        String[] ops = {"enq 1", "enq 2", "enq 3", "enq 4", "deq", "enq 5", "deq", "deq", "deq", "deq"};
        head("operation", "stack in (bottom -> top)", "stack out (bottom -> top)", "returned", "moves in this operation", "moves so far");
        row("start", "[]", "[]", "", 0, 0);
        int total = 0;
        for (String op : ops) {
            int moves = 0;
            String ret = "";
            if (op.startsWith("enq")) in.add(Integer.parseInt(op.substring(4)));
            else {
                if (out.isEmpty()) while (!in.isEmpty()) { out.add(in.remove(in.size() - 1)); moves++; }
                ret = String.valueOf(out.remove(out.size() - 1));
            }
            total += moves;
            row(op, in, out, ret, moves, total);
        }
    }

    // ------------------------------------------------------------------ sentinel deque without the guard
    static final class Deque {
        final N s = new N("S");
        int size = 0;
        final int[] val = new int[100];
        Deque() { s.next = s; s.prev = s; }
        String show() {
            StringBuilder sb = new StringBuilder("[");
            int count = 0;
            for (N n = s.next; n != s && count < 20; n = n.next, count++) sb.append(count == 0 ? "" : ", ").append(n.name);
            return sb.append("]").toString();
        }
        boolean consistent() {
            N p = s; int count = 0;
            for (N n = s.next; n != s; n = n.next) { if (n.prev != p || ++count > size) return false; p = n; }
            return count == size && s.prev == p;
        }
        void addLast(String name) {
            N n = new N(name); N p = s.prev, q = p.next;
            n.prev = p; n.next = q; p.next = n; q.prev = n; size++;
        }
        String removeFirstNoGuard() {
            N n = s.next;
            n.prev.next = n.next; n.next.prev = n.prev; size--;
            return n.name;
        }
    }

    static void noGuard() {
        Deque d = new Deque();
        head("step", "list", "size", "consistent()");
        row("new empty deque", d.show(), d.size, d.consistent());
        String r = d.removeFirstNoGuard();
        row("`removeFirst()` without the guard returns \"" + r + "\" (the sentinel's own name)", d.show(), d.size, d.consistent());
        d.addLast("X");
        row("`addLast(X)`", d.show(), d.size, d.consistent());
    }

    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "";
        if (cmd.equals("insert")) insert(true);
        else if (cmd.equals("insertwrong")) insert(false);
        else if (cmd.equals("insertsingly")) insertSingly(true);
        else if (cmd.equals("insertsinglywrong")) insertSingly(false);
        else if (cmd.equals("removeright")) removeSingly(true);
        else if (cmd.equals("removewrong")) removeSingly(false);
        else if (cmd.equals("singlytail")) singlyTail();
        else if (cmd.equals("twostacks")) twoStacks();
        else if (cmd.equals("noguard")) noGuard();
        else System.out.println("commands: insert insertwrong removeright removewrong singlytail twostacks noguard");
    }
}

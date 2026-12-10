import java.io.BufferedReader;
import java.io.IOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.PriorityQueue;
import java.util.StringTokenizer;

/** Build planner MUTANT: a plausible WRONG solution for testing the checker. Hash table with chaining and a FIXED number of buckets (1024): it never grows, chains get long. */
public class BuildPlanner implements Planner {

    // ---- tasks (index = line order of definition) ----
    private int n;
    private String[] name = new String[16];
    private long[] dur = new long[16];
    private String[] depTok = new String[16];   // raw dependency names, flat, until they are resolved
    private int[] depFrom = new int[17];        // task i owns depTok[depFrom[i] .. depFrom[i+1])
    private int depCount;
    private long work;

    // ---- graph in compressed form: dependencies of v are pred[pStart[v] .. pStart[v+1]); dependants likewise in succ ----
    private int[] pStart, pred, sStart, succ;
    private boolean loaded;

    // ---- the hash table: open addressing, linear probing, capacity a power of two, load factor <= 1/2 ----
    // The hash function is a polynomial in a base BASE modulo the prime P (a universal-style function: two different
    // names collide for few bases), spread over the slots by multiplying with a large odd constant and keeping the top
    // bits (multiplicative hashing), because the low bits of the polynomial alone cluster. It does not use
    // String.hashCode, whose collisions are easy to construct.
    private static final long P = 2147483647L;
    private static final long BASE = 911382323L;
    private String[] keys = new String[16];
    private int[] vals = new int[16];
    private int used;
    private int shift = 60;                     // 64 - log2(capacity): the slot is the TOP bits of hash * golden-ratio constant

    private static int hash(String s) {
        long h = 0;
        for (int i = 0; i < s.length(); i++) h = (h * BASE + s.charAt(i)) % P;
        return (int) h;
    }

    /** Returns the slot holding key, or the empty slot where it belongs. Every inspected slot is one probe. */
    private int findSlot(String key) {
        int mask = keys.length - 1;
        int i = (int) ((hash(key) * 0x9E3779B97F4A7C15L) >>> shift);
        while (true) {
            OpCounter.probe();
            if (keys[i] == null || keys[i].equals(key)) return i;
            i = (i + 1) & mask;
        }
    }

    private void growTable() {
        String[] oldK = keys;
        int[] oldV = vals;
        shift--;
        keys = new String[oldK.length * 2];
        vals = new int[oldK.length * 2];
        for (int j = 0; j < oldK.length; j++) {
            if (oldK[j] != null) {
                int s = findSlot(oldK[j]);
                keys[s] = oldK[j];
                vals[s] = oldV[j];
            }
        }
    }

    private int[] head = fillMinus(new int[1024]);
    private int[] nxt = new int[16];

    private static int[] fillMinus(int[] a) { Arrays.fill(a, -1); return a; }

    private int chainFind(String key) {
        for (int e = head[hash(key) & 1023]; e != -1; e = nxt[e]) {
            OpCounter.probe();
            if (name[e].equals(key)) return e;
        }
        return -1;
    }

    private int lookup(String key) { return chainFind(key); }

    // ---- M1 ----
    @Override public void load(BufferedReader in) throws IOException {
        String line;
        depFrom[0] = 0;
        while ((line = in.readLine()) != null) {
            StringTokenizer st = new StringTokenizer(line);
            if (!st.hasMoreTokens()) continue;
            String nm = st.nextToken();
            if (nm.charAt(0) == '#') continue;
            if (!st.hasMoreTokens()) throw new IllegalArgumentException("task " + nm + " has no duration");
            String d = st.nextToken();
            long dv;
            try {
                dv = Long.parseLong(d);
            } catch (NumberFormatException e) {
                throw new IllegalArgumentException("task " + nm + ": duration is not an integer: " + d);
            }
            if (dv <= 0) throw new IllegalArgumentException("task " + nm + ": duration must be positive: " + d);
            if (chainFind(nm) >= 0) throw new IllegalArgumentException("duplicate task: " + nm);
            if (n == name.length) {
                nxt = Arrays.copyOf(nxt, n * 2);
                name = Arrays.copyOf(name, n * 2);
                dur = Arrays.copyOf(dur, n * 2);
                depFrom = Arrays.copyOf(depFrom, n * 2 + 1);
            }
            name[n] = nm;
            int b = hash(nm) & 1023;
            nxt[n] = head[b];
            head[b] = n;
            dur[n] = dv;
            work += dv;
            while (st.hasMoreTokens()) {
                if (depCount == depTok.length) depTok = Arrays.copyOf(depTok, depCount * 2);
                depTok[depCount++] = st.nextToken();
            }
            n++;
            depFrom[n] = depCount;
        }
        // second step: every name is known, so forward references resolve
        pStart = Arrays.copyOf(depFrom, n + 1);
        pred = new int[depCount];
        int[] outDeg = new int[n + 1];
        for (int v = 0; v < n; v++) {
            for (int e = pStart[v]; e < pStart[v + 1]; e++) {
                int u = lookup(depTok[e]);
                if (u < 0) throw new IllegalArgumentException("unknown dependency: " + depTok[e] + " (needed by " + name[v] + ")");
                pred[e] = u;
                outDeg[u]++;
            }
        }
        depTok = null;
        sStart = new int[n + 1];
        for (int v = 0; v < n; v++) sStart[v + 1] = sStart[v] + outDeg[v];
        succ = new int[depCount];
        int[] fill = Arrays.copyOf(sStart, n);
        for (int v = 0; v < n; v++) {
            for (int e = pStart[v]; e < pStart[v + 1]; e++) succ[fill[pred[e]]++] = v;
        }
        loaded = true;
    }

    @Override public int taskCount() { return n; }

    @Override public long totalWork() { return work; }

    // ---- M2: Tarjan's strongly connected components with an explicit stack ----
    private List<List<String>> cycleCache;

    @Override public List<List<String>> cycles() {
        if (cycleCache != null) return cycleCache;
        List<List<String>> result = new ArrayList<List<String>>();
        int[] index = new int[n];
        int[] low = new int[n];
        Arrays.fill(index, -1);
        boolean[] onStack = new boolean[n];
        boolean[] selfLoop = new boolean[n];
        int[] ptr = Arrays.copyOf(sStart, Math.max(n, 1));
        int[] comp = new int[n];     // Tarjan stack
        int[] call = new int[n];     // explicit call stack
        int sp = 0, cp = 0, counter = 0;
        for (int r = 0; r < n; r++) {
            if (index[r] != -1) continue;
            index[r] = low[r] = counter++;
            comp[sp++] = r;
            onStack[r] = true;
            call[cp++] = r;
            while (cp > 0) {
                int v = call[cp - 1];
                if (ptr[v] < sStart[v + 1]) {
                    int w = succ[ptr[v]++];
                    OpCounter.edge();
                    if (w == v) selfLoop[v] = true;
                    if (index[w] == -1) {
                        index[w] = low[w] = counter++;
                        comp[sp++] = w;
                        onStack[w] = true;
                        call[cp++] = w;
                    } else if (onStack[w]) {
                        if (index[w] < low[v]) low[v] = index[w];
                    }
                } else {
                    if (low[v] == index[v]) {
                        int start = sp;
                        do { start--; } while (comp[start] != v);
                        if (sp - start > 1 || selfLoop[v]) {
                            List<String> group = new ArrayList<String>(sp - start);
                            for (int i = start; i < sp; i++) group.add(name[comp[i]]);
                            result.add(group);
                        }
                        for (int i = start; i < sp; i++) onStack[comp[i]] = false;
                        sp = start;
                    }
                    cp--;
                    if (cp > 0) {
                        int u = call[cp - 1];
                        if (low[v] < low[u]) low[u] = low[v];
                    }
                }
            }
        }
        cycleCache = result;
        return result;
    }

    // ---- M3: Kahn's algorithm, then dynamic programming along the order ----
    private int[] topo;
    private boolean topoDone;

    private int[] topoOrder() {
        if (topoDone) return topo;
        topoDone = true;
        int[] indeg = new int[n];
        for (int v = 0; v < n; v++) indeg[v] = pStart[v + 1] - pStart[v];
        int[] queue = new int[n];
        int head = 0, tail = 0;
        for (int v = 0; v < n; v++) if (indeg[v] == 0) queue[tail++] = v;
        while (head < tail) {
            int v = queue[head++];
            for (int e = sStart[v]; e < sStart[v + 1]; e++) {
                OpCounter.edge();
                int w = succ[e];
                if (--indeg[w] == 0) queue[tail++] = w;
            }
        }
        topo = tail == n ? queue : null;
        return topo;
    }

    @Override public List<String> buildOrder() {
        int[] t = topoOrder();
        if (t == null) return null;
        List<String> out = new ArrayList<String>(n);
        for (int i = 0; i < n; i++) out.add(name[t[i]]);
        return out;
    }

    private long[] finish;     // earliest finish time of each task
    private int[] via;         // the dependency that determines it, or -1
    private int lastTask = -1;

    private boolean computeFinish() {
        if (finish != null) return true;
        int[] t = topoOrder();
        if (t == null) return false;
        long[] f = new long[n];
        int[] b = new int[n];
        long best = -1;
        int bestTask = -1;
        for (int i = 0; i < n; i++) {
            int v = t[i];
            long m = 0;
            int arg = -1;
            for (int e = pStart[v]; e < pStart[v + 1]; e++) {
                OpCounter.edge();
                int u = pred[e];
                if (arg == -1 || f[u] > m) { m = f[u]; arg = u; }
            }
            f[v] = m + dur[v];
            b[v] = arg;
            if (f[v] > best) { best = f[v]; bestTask = v; }
        }
        finish = f;
        via = b;
        lastTask = bestTask;
        return true;
    }

    @Override public long criticalPathLength() {
        if (!computeFinish()) return -1;
        return n == 0 ? 0 : finish[lastTask];
    }

    @Override public List<String> criticalChain() {
        if (!computeFinish()) return null;
        ArrayList<String> chain = new ArrayList<String>();
        for (int v = lastTask; v != -1; v = via[v]) chain.add(name[v]);
        java.util.Collections.reverse(chain);
        return chain;
    }

    // ---- M4: list scheduling ----
    @Override public Schedule schedule(int k) {
        int[] t = topoOrder();
        if (t == null) return null;
        // rank[v] = remaining critical-path length: dur[v] + the largest rank among its dependants
        long[] rank = new long[n];
        for (int i = n - 1; i >= 0; i--) {
            int v = t[i];
            long m = 0;
            for (int e = sStart[v]; e < sStart[v + 1]; e++) {
                OpCounter.edge();
                if (rank[succ[e]] > m) m = rank[succ[e]];
            }
            rank[v] = m + dur[v];
        }
        int[] remaining = new int[n];
        for (int v = 0; v < n; v++) remaining[v] = pStart[v + 1] - pStart[v];
        // ready: largest rank first, then smaller task index; running: earliest finish first, then smaller worker
        PriorityQueue<long[]> ready = new PriorityQueue<long[]>(
            (a, b) -> a[0] != b[0] ? Long.compare(b[0], a[0]) : Long.compare(a[1], b[1]));
        PriorityQueue<long[]> running = new PriorityQueue<long[]>(
            (a, b) -> a[0] != b[0] ? Long.compare(a[0], b[0]) : Long.compare(a[1], b[1]));
        PriorityQueue<Integer> free = new PriorityQueue<Integer>();
        for (int w = 0; w < Math.min(k, Math.max(n, 1)); w++) { free.add(w); OpCounter.heap(); }
        for (int v = 0; v < n; v++) if (remaining[v] == 0) { ready.add(new long[]{rank[v], v}); OpCounter.heap(); }
        String[] tn = new String[n];
        int[] wk = new int[n];
        long[] st = new long[n];
        int placed = 0;
        long now = 0, makespan = 0;
        while (true) {
            while (!ready.isEmpty() && !free.isEmpty()) {
                int v = (int) ready.poll()[1];
                int w = free.poll();
                OpCounter.heap(); OpCounter.heap();
                tn[placed] = name[v]; wk[placed] = w; st[placed] = now; placed++;
                running.add(new long[]{now + dur[v], w, v});
                OpCounter.heap();
            }
            if (running.isEmpty()) break;
            now = running.peek()[0];
            while (!running.isEmpty() && running.peek()[0] == now) {
                long[] r = running.poll();
                OpCounter.heap();
                if (r[0] > makespan) makespan = r[0];
                free.add((int) r[1]);
                OpCounter.heap();
                int v = (int) r[2];
                for (int e = sStart[v]; e < sStart[v + 1]; e++) {
                    OpCounter.edge();
                    int w = succ[e];
                    if (--remaining[w] == 0) { ready.add(new long[]{rank[w], w}); OpCounter.heap(); }
                }
            }
        }
        return new Schedule(makespan, tn, wk, st);
    }
}

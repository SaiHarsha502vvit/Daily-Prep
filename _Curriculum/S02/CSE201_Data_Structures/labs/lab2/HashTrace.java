import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Random;

/**
 * Lectures L04 and L05: small hash tables drawn before and after every step, with the hash computed by hand.
 * Every command prints Markdown. Usage: java HashTrace chain8 | lookup | load | rehash | attack | p7 | p7r | pairs7
 *                                       | probe8 | probelookup | cluster | three | delete | backshift
 */
public class HashTrace {
    static void row(Object... cells) {
        StringBuilder sb = new StringBuilder("|");
        for (Object c : cells) sb.append(' ').append(c).append(" |");
        System.out.println(sb);
    }

    static void head(Object... cols) {
        row(cols);
        Object[] d = new Object[cols.length];
        Arrays.fill(d, "---");
        row(d);
    }

    // ------------------------------------------------------------------ chaining with m = 8
    static List<List<Integer>> newChains(int m) {
        List<List<Integer>> t = new ArrayList<List<Integer>>();
        for (int i = 0; i < m; i++) t.add(new ArrayList<Integer>());
        return t;
    }

    static String cell(List<Integer> c) {
        if (c.isEmpty()) return "-";
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < c.size(); i++) sb.append(i == 0 ? "" : ", ").append(c.get(i));
        return sb.toString();
    }

    static Object[] slotHeader(String first, String second, int m) {
        Object[] h = new Object[m + 2];
        h[0] = first; h[1] = second;
        for (int i = 0; i < m; i++) h[i + 2] = "slot " + i;
        return h;
    }

    static Object[] tableRow(String what, String calc, List<List<Integer>> t) {
        Object[] r = new Object[t.size() + 2];
        r[0] = what; r[1] = calc;
        for (int i = 0; i < t.size(); i++) r[i + 2] = cell(t.get(i));
        return r;
    }

    static void chain8() {
        int m = 8;
        List<List<Integer>> t = newChains(m);
        head(slotHeader("step", "hash computed by hand", m));
        row(tableRow("start", "", t));
        int[] keys = {12, 5, 20, 13, 7, 28};
        for (int k : keys) {
            int b = k % m;
            String note = k + " mod 8 = " + b + (t.get(b).isEmpty() ? "" : " (slot already used: collision)");
            t.get(b).add(0, k);
            row(tableRow("insert " + k, note, t));
        }
        int n = keys.length;
        System.out.println();
        System.out.println("keys n = " + n + ", slots m = 8, keys per slot = " + n + "/" + m + " = " + (double) n / m);
    }

    static void lookup() {
        int m = 8;
        List<List<Integer>> t = newChains(m);
        for (int k : new int[] {12, 5, 20, 13, 7, 28}) t.get(k % m).add(0, k);
        head("call", "bucket = key mod 8", "chain in that bucket (front first)", "keys compared with the search key", "answer");
        for (int k : new int[] {20, 12, 36, 3, 21}) {
            int b = k % m;
            List<Integer> c = t.get(b);
            int cmp = 0;
            boolean found = false;
            StringBuilder seen = new StringBuilder();
            for (int x : c) { cmp++; seen.append(seen.length() > 0 ? ", " : "").append(x); if (x == k) { found = true; break; } }
            row("get(" + k + ")", k + " mod 8 = " + b, cell(c), cmp == 0 ? "none (bucket empty): 0" : seen + ": " + cmp, found ? "found" : "absent");
        }
    }

    static void load() {
        int m = 8;
        int[] all = {10, 23, 37, 41, 58, 62, 79, 85, 96, 101, 114, 127, 133, 148, 152, 169};
        head("keys n", "load = n / 8", "chain lengths of slots 0 to 7", "average comparisons, stored key (counted)", "formula 1 + a/2 - a/(2n)", "average comparisons, absent key (counted, one lookup per slot)", "formula a");
        for (int n : new int[] {4, 8, 16}) {
            List<List<Integer>> t = newChains(m);
            for (int i = 0; i < n; i++) t.get(all[i] % m).add(0, all[i]);
            long succ = 0;
            StringBuilder lens = new StringBuilder();
            long unsucc = 0;
            for (int b = 0; b < m; b++) {
                List<Integer> c = t.get(b);
                lens.append(b == 0 ? "" : " ").append(c.size());
                unsucc += c.size();
                for (int pos = 0; pos < c.size(); pos++) succ += pos + 1;
            }
            double a = (double) n / m;
            row(n, a, lens, String.format("%.2f", (double) succ / n), String.format("%.2f", 1 + a / 2 - a / (2.0 * n)), String.format("%.2f", (double) unsucc / m), String.format("%.2f", a));
        }
        System.out.println();
        System.out.println("keys used, in order: " + Arrays.toString(all));
    }

    static void rehash() {
        int[] keys = {8, 5, 14};
        System.out.println("table with m = 4 slots, h(k) = k mod 4, resize to 8 when n + 1 would exceed 0.75 * m");
        head("key", "slot before: k mod 4", "slot after: k mod 8", "moved?", "kept in the old slot number (the wrong way): found by get?");
        for (int k : keys) {
            int before = k % 4, after = k % 8;
            row(k, k + " mod 4 = " + before, k + " mod 8 = " + after, before == after ? "no" : "yes", before == after ? "yes" : "no: get looks in slot " + after + " and finds nothing");
        }
        System.out.println();
        head("table", "slot 0", "slot 1", "slot 2", "slot 3", "slot 4", "slot 5", "slot 6", "slot 7");
        row("before (m = 4), keys 8, 5, 14", 8, 5, 14, "-", "", "", "", "");
        row("after the right rehash, then 9 (9 mod 8 = 1)", 8, 9, "-", "-", "-", 5, 14, "-");
        row("after the wrong copy (old slot numbers), then 9", 8, "9, 5", 14, "-", "-", "-", "-", "-");
        System.out.println();
        int[] right = new int[8];
        Arrays.fill(right, -1);
        for (int k : new int[] {8, 5, 14, 9}) right[k % 8] = k;
        System.out.println("check by computing: " + Arrays.toString(right));
    }

    // ------------------------------------------------------------------ the attacker, and a random function
    static void attack() {
        int m = 8, p = 101;
        List<Integer> keys = new ArrayList<Integer>();
        for (int k = 0; k <= 96; k += 8) keys.add(k);
        head("function", "slot 0", "slot 1", "slot 2", "slot 3", "slot 4", "slot 5", "slot 6", "slot 7", "longest chain");
        int[] cnt = new int[m];
        for (int k : keys) cnt[k % m]++;
        row("fixed: x mod 8", cnt[0], cnt[1], cnt[2], cnt[3], cnt[4], cnt[5], cnt[6], cnt[7], max(cnt));
        Random r = new Random(11);
        for (int d = 1; d <= 5; d++) {
            int a = 1 + r.nextInt(p - 1), b = r.nextInt(p);
            cnt = new int[m];
            for (int k : keys) cnt[((a * k + b) % p) % m]++;
            row("random draw " + d + ": a = " + a + ", b = " + b, cnt[0], cnt[1], cnt[2], cnt[3], cnt[4], cnt[5], cnt[6], cnt[7], max(cnt));
        }
        System.out.println();
        System.out.println("the " + keys.size() + " keys: " + keys + "  (all multiples of 8; p = 101, m = 8; cells show how many keys land in each slot)");
    }

    static int max(int[] a) { int x = 0; for (int v : a) x = Math.max(x, v); return x; }

    /** the table of (r, s) for p = 7, keys x = 1, y = 2, m = 3 */
    static void p7() {
        int p = 7, m = 3, x = 1, y = 2;
        Object[] h = new Object[p + 1];
        h[0] = "a \\ b";
        for (int b = 0; b < p; b++) h[b + 1] = "b = " + b;
        head(h);
        int coll = 0, total = 0;
        boolean[][] seen = new boolean[p][p];
        boolean distinct = true;
        for (int a = 1; a < p; a++) {
            Object[] r = new Object[p + 1];
            r[0] = "a = " + a;
            for (int b = 0; b < p; b++) {
                int rr = (a * x + b) % p, ss = (a * y + b) % p;
                boolean c = rr % m == ss % m;
                if (c) coll++;
                total++;
                if (rr == ss || seen[rr][ss]) distinct = false;
                seen[rr][ss] = true;
                r[b + 1] = rr + ", " + ss + (c ? " **collide**" : "");
            }
            row(r);
        }
        System.out.println();
        System.out.println("functions: " + total + " = 7 * 6; r != s and every pair (r, s) occurs exactly once: " + distinct);
        System.out.println("pairs (r, s) with r mod 3 == s mod 3, i.e. h(1) == h(2): " + coll + " of " + total + " = " + (double) coll / total + "; bound 1/m = " + 1.0 / m + " gives " + total / m);
    }

    static void p7r() {
        int p = 7, m = 3, total = 0;
        head("r (the first intermediate value)", "values s with s != r and s mod 3 = r mod 3", "how many");
        for (int r = 0; r < p; r++) {
            StringBuilder sb = new StringBuilder();
            int c = 0;
            for (int s = 0; s < p; s++) if (s != r && s % m == r % m) { sb.append(c > 0 ? ", " : "").append(s); c++; }
            total += c;
            row(r, sb.length() == 0 ? "none" : sb, c);
        }
        System.out.println();
        System.out.println("total " + total + " of the 42 pairs (r, s); ceil(7/3) - 1 = " + ((p + m - 1) / m - 1) + " per r, so at most 7 * " + ((p + m - 1) / m - 1) + " = " + p * ((p + m - 1) / m - 1));
    }

    static void pairs7() {
        int p = 7, m = 3;
        head("pair x, y", "functions (a, b) with h(x) = h(y), out of 42", "probability", "bound 1/3");
        int worst = 0;
        for (int x = 0; x < p; x++) for (int y = x + 1; y < p; y++) {
            int coll = 0;
            for (int a = 1; a < p; a++) for (int b = 0; b < p; b++) if (((a * x + b) % p) % m == ((a * y + b) % p) % m) coll++;
            worst = Math.max(worst, coll);
            row(x + ", " + y, coll, String.format("%.4f", coll / 42.0), "0.3333");
        }
        System.out.println();
        System.out.println("largest count over all 21 pairs: " + worst + " (the bound allows 14)");
        int fixedColl = 0;
        for (int x = 0; x < p; x++) for (int y = x + 1; y < p; y++) if (x % m == y % m) fixedColl++;
        System.out.println("for comparison, the fixed function x mod 3 makes " + fixedColl + " of the 21 pairs collide with probability 1");
    }

    // ------------------------------------------------------------------ linear probing with m = 8
    static int[] tab = new int[8];   // -1 empty, -2 tombstone

    static String slots() {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < tab.length; i++) sb.append(i == 0 ? "" : " ").append(tab[i] == -1 ? "." : tab[i] == -2 ? "x" : String.valueOf(tab[i]));
        return sb.append("]").toString();
    }

    static void clear() { Arrays.fill(tab, -1); }

    /** inserts with linear probing, returns the probes used; assumes the key is absent */
    static int put(int k) {
        int i = k % 8, probes = 0;
        while (true) {
            probes++;
            if (tab[i] == -1) { tab[i] = k; return probes; }
            i = (i + 1) % 8;
        }
    }

    static String path(int k, boolean stopAtTomb) {
        StringBuilder sb = new StringBuilder();
        int i = k % 8;
        for (int s = 0; s < 8; s++) { sb.append(s == 0 ? "" : ", ").append(i); if (tab[i] == -1) break; i = (i + 1) % 8; }
        return sb.toString();
    }

    static void probe8() {
        clear();
        head("step", "start slot = key mod 8", "slots examined", "probes", "slots 0 to 7 (. empty, x tombstone)");
        row("start", "", "", 0, slots());
        for (int k : new int[] {3, 11, 19, 4, 27}) {
            String p = path(k, false);
            int probes = put(k);
            row("insert " + k, k + " mod 8 = " + k % 8, p, probes, slots());
        }
    }

    static void probeLookup() {
        clear();
        for (int k : new int[] {3, 11, 19, 4, 27}) put(k);
        head("call", "slots examined, in order", "what each slot says", "probes", "answer");
        for (int k : new int[] {19, 4, 35}) {
            int i = k % 8, probes = 0;
            StringBuilder where = new StringBuilder(), says = new StringBuilder();
            String ans = "absent";
            for (int s = 0; s < 8; s++) {
                probes++;
                where.append(s == 0 ? "" : ", ").append(i);
                if (tab[i] == -1) { says.append(s == 0 ? "" : ", ").append("empty: stop"); break; }
                if (tab[i] == k) { says.append(s == 0 ? "" : ", ").append("holds " + k + ": found"); ans = "found"; break; }
                says.append(s == 0 ? "" : ", ").append("holds " + tab[i] + ": go on");
                i = (i + 1) % 8;
            }
            row("get(" + k + ")", where, says, probes, ans);
        }
    }

    static void cluster() {
        clear();
        head("step", "slots 0 to 7 (. empty, x tombstone)", "longest run of full slots", "start slots that would make the run longer (the slot before it, the run's slots, the slot after it)", "chance that the next random key does so");
        row("start", slots(), 0, "-", "-");
        for (int k : new int[] {3, 11, 19, 4, 27}) {
            put(k);
            int best = 0, bestStart = 0;
            for (int s = 0; s < 8; s++) {
                int len = 0;
                while (len < 8 && tab[(s + len) % 8] != -1) len++;
                int before = (s + 7) % 8;
                if (len > best && tab[before] == -1) { best = len; bestStart = s; }
            }
            StringBuilder st = new StringBuilder();
            st.append((bestStart + 7) % 8).append(" (before)");
            for (int j = 0; j < best; j++) st.append(", ").append((bestStart + j) % 8);
            st.append(", ").append((bestStart + best) % 8).append(" (after)");
            // check by simulation: how many of the 8 start slots lengthen the run?
            int count = 0;
            for (int s = 0; s < 8; s++) {
                int[] save = tab.clone();
                int landed = -1, i = s;
                while (tab[i] != -1) i = (i + 1) % 8;
                landed = i;
                tab[landed] = 99;
                int len = 0, a = landed;
                while (tab[(a + 7) % 8] != -1 && len < 8) { a = (a + 7) % 8; len++; }
                int total = 0;
                int z = a;
                while (tab[z] != -1 && total < 8) { total++; z = (z + 1) % 8; }
                if (total > best) count++;
                tab = save;
            }
            row("insert " + k, slots(), best, st, (best + 2) + "/8 (checked by trying all 8 start slots: " + count + "/8)");
        }
    }

    static void three() {
        int[] order = {3, 11, 19, 4, 27, 12};
        head("keys n", "load = n / 8", "slots 0 to 7", "average probes, stored key (counted)", "Knuth: 1/2 (1 + 1/(1-a))", "average probes, absent key, one lookup per start slot (counted)", "Knuth: 1/2 (1 + 1/(1-a)^2)");
        for (int n : new int[] {2, 4, 6}) {
            clear();
            for (int i = 0; i < n; i++) put(order[i]);
            long succ = 0;
            for (int i = 0; i < n; i++) {
                int k = order[i], j = k % 8, pr = 0;
                while (true) { pr++; if (tab[j] == k) break; j = (j + 1) % 8; }
                succ += pr;
            }
            long uns = 0;
            for (int s = 0; s < 8; s++) {
                int j = s, pr = 0;
                while (true) { pr++; if (tab[j] == -1) break; j = (j + 1) % 8; }
                uns += pr;
            }
            double a = n / 8.0;
            row(n, a, slots(), String.format("%.2f", (double) succ / n), String.format("%.2f", 0.5 * (1 + 1 / (1 - a))), String.format("%.2f", (double) uns / 8), String.format("%.2f", 0.5 * (1 + 1 / ((1 - a) * (1 - a)))));
        }
        System.out.println();
        System.out.println("keys inserted in this order: " + Arrays.toString(order));
    }

    static void delete() {
        for (int mode = 0; mode < 2; mode++) {
            clear();
            for (int k : new int[] {3, 11, 19, 4}) put(k);
            System.out.println(mode == 0 ? "naive deletion: the slot of 11 is emptied" : "tombstone: the slot of 11 is marked x");
            head("step", "slots 0 to 7 (. empty, x tombstone)", "get(19): slots examined", "get(4): slots examined", "get(11): slots examined");
            row("start", slots(), find(19), find(4), find(11));
            tab[4] = mode == 0 ? -1 : -2;
            row("remove(11)", slots(), find(19), find(4), find(11));
            System.out.println();
        }
        clear();
        for (int k : new int[] {3, 11, 19, 4}) put(k);
        tab[4] = -2;
        System.out.println("put(19) again, after the tombstone is in slot 4 (19 is stored in slot 5)");
        head("way to insert", "slots 0 to 7 (. empty, x tombstone)", "result");
        int[] save = tab.clone();
        tab[4] = 19;
        row("write 19 into the first tombstone at once", slots(), "key 19 is stored twice (slots 4 and 5): wrong");
        tab = save;
        int i = 3, firstTomb = -1, found = -1;
        for (int s = 0; s < 8; s++) {
            if (tab[i] == -1) break;
            if (tab[i] == -2 && firstTomb < 0) firstTomb = i;
            if (tab[i] == 19) { found = i; break; }
            i = (i + 1) % 8;
        }
        row("remember the tombstone (slot " + firstTomb + "), keep searching: 19 found in slot " + found, slots(), "update the value in slot " + found + ", leave the tombstone alone: right");
        System.out.println();
        System.out.println("put(27) (start slot 3), after the tombstone is in slot 4");
        i = 3; firstTomb = -1; int empty = -1;
        StringBuilder sb = new StringBuilder();
        for (int s = 0; s < 8; s++) {
            sb.append(s == 0 ? "" : ", ").append(i);
            if (tab[i] == -1) { empty = i; break; }
            if (tab[i] == -2 && firstTomb < 0) firstTomb = i;
            i = (i + 1) % 8;
        }
        System.out.println("slots examined: " + sb + "; the first empty slot is " + empty + ", so 27 is absent; the first tombstone was slot " + firstTomb);
        tab[firstTomb] = 27;
        System.out.println("after writing 27 into the tombstone: " + slots());
    }

    static String find(int k) {
        int i = k % 8;
        StringBuilder sb = new StringBuilder();
        String ans = "absent";
        for (int s = 0; s < 8; s++) {
            sb.append(s == 0 ? "" : ", ").append(i);
            if (tab[i] == -1) break;
            if (tab[i] == k) { ans = "found"; break; }
            i = (i + 1) % 8;
        }
        return sb + " -> " + ans;
    }

    static void backshift() {
        clear();
        for (int k : new int[] {3, 11, 19, 4}) put(k);
        head("step", "slots 0 to 7 (. empty, x tombstone)", "what is checked");
        row("start", slots(), "");
        int hole = 4;
        tab[hole] = -1;
        row("remove(11): slot 4 becomes a hole", slots(), "hole = 4");
        int j = (hole + 1) % 8;
        while (tab[j] != -1) {
            int start = tab[j] % 8;
            // the key may move into the hole if its start slot is not in the cyclic interval (hole, j]
            boolean inside = hole < j ? (start > hole && start <= j) : (start > hole || start <= j);
            if (!inside) {
                tab[hole] = tab[j];
                tab[j] = -1;
                row("look at slot " + j + " (key " + tab[hole] + ", start slot " + start + ")", slots(), "start " + start + " is not after the hole " + hole + ": move the key into slot " + hole + "; the hole is now slot " + j);
                hole = j;
            } else {
                row("look at slot " + j + " (key " + tab[j] + ", start slot " + start + ")", slots(), "start slot lies after the hole: the key stays");
            }
            j = (j + 1) % 8;
        }
        row("slot " + j + " is empty: stop", slots(), "");
        System.out.println();
        for (int k : new int[] {3, 19, 4, 11}) System.out.println("get(" + k + "): " + find(k));
    }

    public static void main(String[] args) {
        String c = args.length > 0 ? args[0] : "";
        if (c.equals("chain8")) chain8();
        else if (c.equals("lookup")) lookup();
        else if (c.equals("load")) load();
        else if (c.equals("rehash")) rehash();
        else if (c.equals("attack")) attack();
        else if (c.equals("p7")) p7();
        else if (c.equals("pairs7")) pairs7();
        else if (c.equals("p7r")) p7r();
        else if (c.equals("probe8")) probe8();
        else if (c.equals("probelookup")) probeLookup();
        else if (c.equals("cluster")) cluster();
        else if (c.equals("three")) three();
        else if (c.equals("delete")) delete();
        else if (c.equals("backshift")) backshift();
        else System.out.println("commands: chain8 lookup load rehash attack p7 pairs7 probe8 probelookup cluster three delete backshift");
    }
}

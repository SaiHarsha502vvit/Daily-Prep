import java.lang.reflect.Field;
import java.util.*;

/** L04 demo (JDK 8): String collisions, bins seen through reflection, the spread function, treeification. Run on JDK 8 only. */
public class JdkCollisions {
    static Object[] table(HashMap<?, ?> m) throws Exception {
        Field f = HashMap.class.getDeclaredField("table"); f.setAccessible(true);
        return (Object[]) f.get(m);
    }
    static Object next(Object node) throws Exception {
        Class<?> c = node.getClass();
        while (!c.getSimpleName().equals("Node")) c = c.getSuperclass();
        Field f = c.getDeclaredField("next"); f.setAccessible(true);
        return f.get(node);
    }
    static int binLength(Object node) throws Exception { int c = 0; for (Object p = node; p != null; p = next(p)) c++; return c; }
    /** returns {table length, longest bin, number of non-empty bins, longest bin's first node class} */
    static String summary(HashMap<?, ?> m) throws Exception {
        Object[] t = table(m); int mx = 0, used = 0; String cls = "-";
        for (Object b : t) if (b != null) { used++; int l = binLength(b); if (l > mx) { mx = l; cls = b.getClass().getSimpleName(); } }
        return "table length " + t.length + ", non-empty bins " + used + ", longest bin " + mx + " (" + cls + ")";
    }

    /** All strings of 2k characters built from the blocks "Aa" and "BB": 2^k strings with the same hashCode. */
    static List<String> blocks(int k) {
        List<String> cur = new ArrayList<>(Arrays.asList("")); 
        for (int i = 0; i < k; i++) { List<String> nxt = new ArrayList<>(); for (String s : cur) { nxt.add(s + "Aa"); nxt.add(s + "BB"); } cur = nxt; }
        return cur;
    }

    /** A key whose hashCode is constant; counts equals and compareTo calls. */
    static long eq = 0, cmp = 0;
    static class Bad implements Comparable<Bad> {
        final int id; Bad(int id) { this.id = id; }
        @Override public int hashCode() { return 7; }
        @Override public boolean equals(Object o) { eq++; return o instanceof Bad && ((Bad) o).id == id; }
        @Override public int compareTo(Bad o) { cmp++; return Integer.compare(id, o.id); }
    }
    static class BadNC { // same, but not Comparable
        final int id; BadNC(int id) { this.id = id; }
        @Override public int hashCode() { return 7; }
        @Override public boolean equals(Object o) { eq++; return o instanceof BadNC && ((BadNC) o).id == id; }
    }

    public static void main(String[] args) throws Exception {
        System.out.println("java.version = " + System.getProperty("java.version"));
        System.out.println("1. String.hashCode: s[0]*31^(n-1) + ... + s[n-1]");
        System.out.println("   \"Aa\".hashCode() = " + "Aa".hashCode() + "   \"BB\".hashCode() = " + "BB".hashCode()
            + "   (65*31+97 = " + (65 * 31 + 97) + ", 66*31+66 = " + (66 * 31 + 66) + ")");
        System.out.println("   \"AaAa\" " + "AaAa".hashCode() + "  \"AaBB\" " + "AaBB".hashCode() + "  \"BBAa\" " + "BBAa".hashCode() + "  \"BBBB\" " + "BBBB".hashCode());
        System.out.println("   \"hello\".hashCode() = " + "hello".hashCode() + "   (same in every JVM run: no random seed in JDK 8)");
        for (int k : new int[]{1, 4, 10, 16}) {
            List<String> l = blocks(k); Set<Integer> hs = new HashSet<>();
            for (String s : l) hs.add(s.hashCode());
            System.out.println("   k = " + k + ": " + l.size() + " strings of length " + 2 * k + ", distinct hashCodes: " + hs.size() + " (value " + hs.iterator().next() + ")");
        }

        System.out.println();
        System.out.println("2. HashMap<String,Integer> holding 2^10 = 1024 colliding strings (reflection on HashMap.table)");
        HashMap<String, Integer> hm = new HashMap<>();
        for (String s : blocks(10)) hm.put(s, 1);
        System.out.println("   " + summary(hm));

        System.out.println();
        System.out.println("3. when does a bin become a tree? insert colliding keys one at a time into a default HashMap (16 buckets)");
        HashMap<Bad, Integer> t = new HashMap<>();
        for (int i = 1; i <= 12; i++) {
            t.put(new Bad(i), i);
            System.out.println("   after " + String.format("%2d", i) + " keys: " + summary(t));
        }

        System.out.println();
        System.out.println("4. counting equals()/compareTo() calls: get() of every one of n colliding keys (all hashCode 7)");
        for (int n : new int[]{256, 1024, 4096}) {
            HashMap<Bad, Integer> a = new HashMap<>(); HashMap<BadNC, Integer> b = new HashMap<>();
            Bad[] ka = new Bad[n]; BadNC[] kb = new BadNC[n];
            for (int i = 0; i < n; i++) { ka[i] = new Bad(i); kb[i] = new BadNC(i); a.put(ka[i], i); b.put(kb[i], i); }
            eq = 0; cmp = 0; for (Bad x : ka) a.get(x);
            long ea = eq, ca = cmp;
            eq = 0; cmp = 0; for (BadNC x : kb) b.get(x);
            System.out.printf("   n = %5d  Comparable key: %,9d equals + %,9d compareTo calls (%.1f per get)   non-Comparable key: %,10d equals calls (%.0f per get)%n",
                n, ea, ca, (ea + ca) / (double) n, eq, eq / (double) n);
        }

        System.out.println();
        System.out.println("5. HashMap.hash(h) = h ^ (h >>> 16) before the mask: Integer keys that are multiples of 1024");
        HashMap<Integer, Integer> im = new HashMap<>();
        for (int i = 0; i < 4096; i++) im.put(i * 1024, i);
        System.out.println("   keys i*1024, 4096 of them: " + summary(im));
        int mask = table(im).length - 1;
        Set<Integer> without = new HashSet<>();
        for (int i = 0; i < 4096; i++) without.add((i * 1024) & mask);
        System.out.println("   without the spread (index = key & " + mask + ") they would use " + without.size() + " bin(s)");
        HashMap<Integer, Integer> adv = new HashMap<>();
        for (int i = 0; i < 4096; i++) adv.put(i * 65537, i);     // h ^ (h>>>16) has its low 16 bits equal to 0 ... see lecture
        System.out.println("   keys i*65537, 4096 of them: " + summary(adv));
    }
}

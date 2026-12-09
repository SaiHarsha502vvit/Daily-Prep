import java.util.*;

/** L05 demo: one cuckoo insertion traced by hand-chosen hash values (two tables of 4 slots). */
public class CuckooTrace {
    static final Map<Character, int[]> H = new HashMap<>();   // key -> {h1, h2}
    static char[] t1 = new char[4], t2 = new char[4];
    static String show() {
        StringBuilder sb = new StringBuilder("T1 [");
        for (char c : t1) sb.append(c == 0 ? '.' : c);
        sb.append("]  T2 [");
        for (char c : t2) sb.append(c == 0 ? '.' : c);
        return sb.append("]").toString();
    }
    static void insert(char x) {
        System.out.println("insert " + x + "   (h1 = " + H.get(x)[0] + ", h2 = " + H.get(x)[1] + ")");
        for (int step = 0; step < 20; step++) {
            int a = H.get(x)[0];
            char y = t1[a]; t1[a] = x;
            System.out.println("  put " + x + " in T1[" + a + "]" + (y == 0 ? " (empty): done" : ", evicting " + y) + "     " + show());
            if (y == 0) return;
            x = y;
            int b = H.get(x)[1];
            y = t2[b]; t2[b] = x;
            System.out.println("  put " + x + " in T2[" + b + "]" + (y == 0 ? " (empty): done" : ", evicting " + y) + "     " + show());
            if (y == 0) return;
            x = y;
        }
        System.out.println("  too many evictions: rebuild with new hash functions");
    }
    public static void main(String[] args) {
        H.put('A', new int[]{1, 2}); H.put('B', new int[]{3, 2}); H.put('C', new int[]{0, 1});
        H.put('D', new int[]{1, 2}); H.put('E', new int[]{1, 1});
        for (char c : new char[]{'A', 'B', 'C', 'D'}) insert(c);
        insert('E');
    }
}

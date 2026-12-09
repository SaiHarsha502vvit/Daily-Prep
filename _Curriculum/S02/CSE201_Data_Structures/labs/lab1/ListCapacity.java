import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Vector;

/** Lecture L02: what growth rule does the JDK use? Reads the real capacity through reflection (JDK 8 layout). */
public class ListCapacity {
    static int capacityOf(ArrayList<Integer> list) throws Exception {
        Field f = ArrayList.class.getDeclaredField("elementData");
        f.setAccessible(true);
        return ((Object[]) f.get(list)).length;
    }

    public static void main(String[] args) throws Exception {
        ArrayList<Integer> list = new ArrayList<Integer>();
        StringBuilder sb = new StringBuilder("ArrayList capacity after 0 appends: " + capacityOf(list) + "; changes at append #: ");
        int last = capacityOf(list);
        for (int i = 1; i <= 200; i++) {
            list.add(i);
            int c = capacityOf(list);
            if (c != last) { sb.append(i).append("->").append(c).append("  "); last = c; }
        }
        System.out.println(sb);
        for (int i = 0; i < 190; i++) list.remove(list.size() - 1);
        System.out.println("after removing 190 of 200 elements the capacity is still " + capacityOf(list));
        list.trimToSize();
        System.out.println("after trimToSize() it is " + capacityOf(list));

        Vector<Integer> v = new Vector<Integer>();
        StringBuilder sv = new StringBuilder("Vector capacity at start: " + v.capacity() + "; changes at append #: ");
        int lastV = v.capacity();
        for (int i = 1; i <= 200; i++) {
            v.add(i);
            if (v.capacity() != lastV) { lastV = v.capacity(); sv.append(i).append("->").append(lastV).append("  "); }
        }
        System.out.println(sv);
    }
}

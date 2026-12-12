import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

final class ParkingLotCheck {
    private static final ParkingLot.Size SMALL = ParkingLot.Size.SMALL;
    private static final ParkingLot.Size MEDIUM = ParkingLot.Size.MEDIUM;
    private static final ParkingLot.Size LARGE = ParkingLot.Size.LARGE;

    private static void check(boolean condition, String explanation) {
        if (!condition) {
            throw new AssertionError(explanation);
        }
    }

    private static void rejects(Class<? extends RuntimeException> expected, Runnable action) {
        try {
            action.run();
        } catch (RuntimeException error) {
            if (expected.isInstance(error)) {
                return;
            }
            throw new AssertionError("Unexpected exception", error);
        }
        throw new AssertionError("Expected " + expected.getSimpleName());
    }

    private static void inventoryAndFit() {
        var inventory = new ArrayList<>(List.of(new ParkingLot.Spot("M2", MEDIUM),
                                                new ParkingLot.Spot("M1", MEDIUM),
                                                new ParkingLot.Spot("L1", LARGE)));
        var lot = new ParkingLot(inventory);
        inventory.clear();
        rejects(IllegalArgumentException.class, () -> new ParkingLot(List.of(
            new ParkingLot.Spot("M1", MEDIUM), new ParkingLot.Spot("M1", LARGE))));
        rejects(IllegalArgumentException.class, () -> new ParkingLot(List.of(new ParkingLot.Spot(" ", MEDIUM))));
        rejects(IllegalArgumentException.class, () -> lot.park(" ", MEDIUM));
        check(lot.available(MEDIUM) == 2, "Keep inventory independent of callers");
        rejects(IllegalStateException.class, () -> lot.park("small", SMALL));
        check(lot.available(LARGE) == 1, "A small vehicle cannot consume a large spot");
        var first = lot.park("one", MEDIUM);
        var second = lot.park("two", MEDIUM);
        check(first.spotId().equals("M1") && second.spotId().equals("M2"), "Use lexicographic spot order");
        check(first.plate().equals("one") && second.plate().equals("two"), "Keep each ticket's plate");
        rejects(IllegalStateException.class, () -> lot.park("three", MEDIUM));
    }

    private static void ticketLifecycle() {
        var lot = new ParkingLot(List.of(new ParkingLot.Spot("M1", MEDIUM),
                                         new ParkingLot.Spot("M2", MEDIUM),
                                         new ParkingLot.Spot("L1", LARGE)));
        var issuedIds = new HashSet<Long>();
        for (int i = 0; i < 25; i++) {
            var first = lot.park("one", MEDIUM);
            check(issuedIds.add(first.id()), "Never reuse a previously issued ticket ID");
            rejects(IllegalStateException.class, () -> lot.park("one", MEDIUM));
            rejects(IllegalStateException.class, () -> lot.park("one", LARGE));
            check(lot.available(MEDIUM) == 1 && lot.available(LARGE) == 1, "A rejected request preserves availability");
            lot.vacate(first.id());
            var replacement = lot.park("two", MEDIUM);
            check(issuedIds.add(replacement.id()), "A new parking session needs a fresh ID");
            check(first.spotId().equals(replacement.spotId()), "Reuse the freed spot");
            for (long expiredId : issuedIds) {
                if (expiredId != replacement.id()) {
                    rejects(IllegalArgumentException.class, () -> lot.vacate(expiredId));
                }
            }
            check(lot.available(MEDIUM) == 1, "A stale ticket cannot free the new session");
            lot.vacate(replacement.id());
        }
        check(lot.available(MEDIUM) == 2, "Both medium spots are free");
    }

    private static void simultaneousRequestsForOneSpot() throws Exception {
        var workers = Executors.newFixedThreadPool(2);
        try {
            for (int run = 0; run < 40; run++) {
                var lot = new ParkingLot(List.of(new ParkingLot.Spot("M1", MEDIUM)));
                var start = new CountDownLatch(1);
                var left = workers.submit(() -> contend(lot, start, "left"));
                var right = workers.submit(() -> contend(lot, start, "right"));
                start.countDown();
                var first = left.get(3, TimeUnit.SECONDS);
                var second = right.get(3, TimeUnit.SECONDS);
                check((first == null) != (second == null), "One request must win the last spot");
                check(lot.available(MEDIUM) == 0, "The spot is occupied");
                lot.vacate(first != null ? first.id() : second.id());
                check(lot.available(MEDIUM) == 1, "The winning ticket frees the spot");
            }
        } finally {
            workers.shutdownNow();
        }
    }

    private static ParkingLot.Ticket contend(ParkingLot lot, CountDownLatch start, String plate)
            throws InterruptedException {
        start.await();
        try {
            return lot.park(plate, MEDIUM);
        } catch (IllegalStateException full) {
            return null;
        }
    }

    public static void main(String[] args) throws Exception {
        inventoryAndFit();
        ticketLifecycle();
        simultaneousRequestsForOneSpot();
        System.out.println("Parking lot checks passed.");
    }
}

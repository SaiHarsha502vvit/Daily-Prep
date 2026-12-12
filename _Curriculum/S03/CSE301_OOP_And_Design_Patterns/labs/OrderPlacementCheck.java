import java.util.ArrayList;
import java.util.List;

final class OrderPlacementCheck {
    private static void check(boolean condition, String explanation) {
        if (!condition) {
            throw new AssertionError(explanation);
        }
    }

    private static void rejectPlacement(OrderPlacement service, OrderPricing.Order order) {
        try {
            service.place(order);
        } catch (IllegalStateException expected) {
            return;
        }
        throw new AssertionError("Expected rejected placement");
    }

    public static void main(String[] args) {
        var order = new OrderPricing.Order(2000);
        var calls = new ArrayList<String>();
        var observed = new ArrayList<OrderPlacement.OrderPlaced>();
        var offline = new IllegalArgumentException("listener offline");
        var listeners = new ArrayList<OrderPlacement.Listener>();
        listeners.add(event -> {
            check(order.isPlaced(), "Listeners must see placed state");
            calls.add("audit");
            observed.add(event);
        });
        listeners.add(event -> {
            calls.add("notification");
            throw offline;
        });
        listeners.add(event -> {
            calls.add("metrics");
            observed.add(event);
        });
        var service = new OrderPlacement(listeners);
        listeners.clear();

        rejectPlacement(service, order);
        check(calls.isEmpty() && !order.isPlaced(), "Empty order must emit nothing");
        order.addLine("book", 2, 450);
        var failures = service.place(order);
        check(calls.equals(List.of("audit", "notification", "metrics")),
              "Notify each listener once, in order, even after a failure");
        check(failures.size() == 1 && failures.getFirst().listenerIndex() == 1
              && failures.getFirst().error() == offline, "Report the failed observer");
        try {
            failures.clear();
            throw new AssertionError("Failure report must be immutable");
        } catch (UnsupportedOperationException expected) {
            check(failures.size() == 1, "Failure report stays intact");
        }
        check(observed.get(0).equals(observed.get(1)), "Listeners receive the same placed values");
        check(observed.getFirst().lines().equals(order.lines())
              && observed.getFirst().totalCents() == 900, "Event represents the placed order");

        try {
            observed.getFirst().lines().clear();
            throw new AssertionError("Event lines must be immutable");
        } catch (UnsupportedOperationException expected) {
            check(order.lines().size() == 1, "Observer cannot mutate the order");
        }
        rejectPlacement(service, order);
        check(calls.size() == 3 && order.isPlaced(), "A duplicate placement must emit nothing");

        var noListeners = new OrderPlacement(List.of());
        var another = new OrderPricing.Order(100);
        another.addLine("pen", 1, 100);
        check(noListeners.place(another).isEmpty() && another.isPlaced(), "Listeners are optional");
        var secondFailure = new IllegalStateException("another listener offline");
        var twoFailures = new OrderPlacement(List.of(event -> { throw offline; },
                                                  event -> { throw secondFailure; }));
        var third = new OrderPricing.Order(0);
        third.addLine("free", 1, 0);
        check(twoFailures.place(third).equals(List.of(new OrderPlacement.DeliveryFailure(0, offline),
                                                    new OrderPlacement.DeliveryFailure(1, secondFailure))),
              "Keep all failures in listener order");
        System.out.println("Order placement checks passed.");
    }
}

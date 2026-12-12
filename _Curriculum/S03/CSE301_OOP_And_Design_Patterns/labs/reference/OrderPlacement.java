import java.util.ArrayList;
import java.util.List;

final class OrderPlacement {
    record OrderPlaced(List<OrderPricing.Line> lines, long totalCents) {}
    record DeliveryFailure(int listenerIndex, RuntimeException error) {}

    interface Listener {
        void onPlaced(OrderPlaced event);
    }

    private final List<Listener> listeners;

    OrderPlacement(List<Listener> listeners) {
        this.listeners = List.copyOf(listeners);
    }

    List<DeliveryFailure> place(OrderPricing.Order order) {
        order.place();
        var event = new OrderPlaced(order.lines(), order.totalCents());
        var failures = new ArrayList<DeliveryFailure>();
        for (int index = 0; index < listeners.size(); index++) {
            try {
                listeners.get(index).onPlaced(event);
            } catch (RuntimeException error) {
                failures.add(new DeliveryFailure(index, error));
            }
        }
        return List.copyOf(failures);
    }
}

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

final class ParkingLot {
    enum Size { SMALL, MEDIUM, LARGE }

    record Spot(String id, Size size) {}

    record Ticket(long id, String spotId, String plate) {}

    private final Map<String, Size> spots = new TreeMap<>();
    private final Map<String, Ticket> occupied = new HashMap<>();
    private long lastTicketId;

    ParkingLot(List<Spot> inventory) {
        for (Spot spot : inventory) {
            if (spot.id().isBlank() || spots.putIfAbsent(spot.id(), spot.size()) != null) {
                throw new IllegalArgumentException("Invalid or duplicate spot ID");
            }
        }
    }

    synchronized Ticket park(String plate, Size vehicleSize) {
        if (plate.isBlank()) {
            throw new IllegalArgumentException("Plate must not be blank");
        }
        for (Ticket ticket : occupied.values()) {
            if (ticket.plate().equals(plate)) {
                throw new IllegalStateException("Vehicle is already parked");
            }
        }
        for (var spot : spots.entrySet()) {
            if (spot.getValue() == vehicleSize && !occupied.containsKey(spot.getKey())) {
                var ticket = new Ticket(Math.incrementExact(lastTicketId), spot.getKey(), plate);
                occupied.put(spot.getKey(), ticket);
                lastTicketId = ticket.id();
                return ticket;
            }
        }
        throw new IllegalStateException("No compatible spot");
    }

    synchronized void vacate(long ticketId) {
        var entries = occupied.values().iterator();
        while (entries.hasNext()) {
            if (entries.next().id() == ticketId) {
                entries.remove();
                return;
            }
        }
        throw new IllegalArgumentException("Ticket is not active");
    }

    synchronized int available(Size size) {
        int count = 0;
        for (var spot : spots.entrySet()) {
            if (spot.getValue() == size && !occupied.containsKey(spot.getKey())) {
                count++;
            }
        }
        return count;
    }
}

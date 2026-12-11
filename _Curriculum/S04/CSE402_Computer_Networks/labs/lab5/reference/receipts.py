def reserve(connection, request_id, quantity):
    """The caller supplies an idle SQLite connection and a valid positive quantity."""
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT quantity, decision, remaining FROM receipt WHERE request_id = ?",
            (request_id,),
        ).fetchone()
        if row is not None:
            if quantity != row[0]:
                raise ValueError("request ID already used for a different quantity")
            return row[1], row[2]

        remaining, = connection.execute("SELECT remaining FROM stock WHERE id = 1").fetchone()
        decision = "refused"
        if quantity <= remaining:
            remaining -= quantity
            connection.execute("UPDATE stock SET remaining = ? WHERE id = 1", (remaining,))
            decision = "accepted"
        connection.execute(
            "INSERT INTO receipt(request_id, quantity, decision, remaining) VALUES (?, ?, ?, ?)",
            (request_id, quantity, decision, remaining),
        )
        return decision, remaining

# Workshop records

- **Orders** registers the engraved positions and the actual named work. Its journal browser controls the historical cursor.
- **Sweeps** owns original sample identities, normalization, visibility and evidence coverage. Equal retransmission is idempotent.
- **Survey** assesses the seat and stores immutable certificates. Measured bench evidence uses the same certificate register.
- **Seats** installs a certificate and the native receiving opening. The active seat can change without changing physical order names.
- **Plates** prepares the physical form and records its cut inventory; readers validate the actual specimen bytes.
- **Takes** records one receipt per transmitted order and supports exact token retry. It exposes readback and remaining stock.
- **Checks** reads receipts against historical seats, registered orders and stored material.

The SQLite write-ahead journal uses normal synchronization and assigns one increasing step number to each committed change. Commands that write acquire an immediate transaction before reading or writing. The server and CLI share the same desk and journal format. `audit` can query the seat that was installed when a receipt was written, without modifying that receipt.

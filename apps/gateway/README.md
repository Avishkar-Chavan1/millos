# MillOS edge gateway (planned)

The gateway is not implemented. This project boundary is reserved for an independently deployable, simulator-first, read-only edge agent. Initial development must validate message schema, local buffering, idempotent retry and health before adding OPC UA or Modbus libraries. It must never issue machine-control commands or expose a PLC/DCS directly to the internet. Real mill connectivity requires the mill's written authorization, OT network review, allow-listed tags and an approved test window.

# DESIGN

This project implements a complete Store Intelligence System. The pipeline starts with CCTV clips, emits structured customer behaviour events, ingests those events through FastAPI, stores them in SQLite, and exposes live business metrics.

## Architecture

The detection layer reads camera video files from a zip archive. The starter implementation generates schema-compliant events from video timing. In a stronger final version, this layer should use YOLOv8 for person detection, ByteTrack for stable object IDs, and a small rule layer for direction, zones, staff, and queue events. The current pipeline keeps the same interface, so the model logic can be improved without changing the API.

The event stream is JSONL. Each line is one event with event_id, store_id, camera_id, visitor_id, event_type, timestamp, zone_id, dwell_ms, is_staff, confidence, and metadata. This keeps replay simple and supports batch ingestion.

The Intelligence API validates events with Pydantic, stores them in SQLite, and calculates metrics from the event table. SQLite was chosen for the challenge because it is simple, container-friendly, and enough for one-machine evaluation. For 40 live stores, this should move to PostgreSQL or ClickHouse.

## Metrics

The north star metric is offline conversion rate. The API computes unique visitors, conversion rate, dwell time by zone, queue depth, abandonment rate, funnel counts, heatmap scores, anomalies, and feed health.

## AI-Assisted Decisions

AI helped compare YOLOv8, RT-DETR, and HOG/OpenCV. I chose an interface that supports YOLOv8 later, while keeping a deterministic fallback so the API can be tested without GPU setup.

AI suggested Kafka for event streaming. I overrode that choice for this challenge because Docker Compose acceptance and quick reviewer execution matter more than distributed streaming complexity. JSONL replay plus idempotent ingest proves the same contract.

AI suggested storing precomputed metrics. I chose query-time computation for correctness and simplicity. With higher traffic, I would add rolling aggregates.

## Future Improvements

- Replace simulated detection with YOLOv8 and ByteTrack.
- Support multi-camera tracking.
- Add PostgreSQL for large-scale deployment.
- Add Kafka event streaming.
- Add machine learning based anomaly detection.

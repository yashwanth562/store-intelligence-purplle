# CHOICES

## 1. Detection model choice

Options considered: YOLOv8 with ByteTrack, RT-DETR, OpenCV HOG, and a simulated event generator. AI suggested YOLOv8 because it has strong person detection support, simple Python usage, and many examples. I agree that YOLOv8 plus ByteTrack is the best production direction.

For this submission scaffold, I kept the detector interface simple and used a deterministic video-to-event generator. This lets the full system run without GPU, model downloads, or heavy setup. The trade-off is weaker detection accuracy. The next improvement is to replace `simulate_from_video()` with YOLO frame inference and ByteTrack identity assignment.

## 2. Event schema design

Options considered: raw detections only, session-level summaries only, or behavioural events. I chose behavioural events because the API needs metrics like entry, exit, dwell, billing queue, abandonment, and re-entry. Raw detections are too low-level for business metrics. Session summaries lose details needed for heatmaps and anomalies.

The schema includes confidence even for weak detections. This matters because the challenge asks not to suppress low-confidence events silently. It also includes is_staff so staff movement can be excluded from customer metrics.

## 3. API architecture choice

Options considered: FastAPI with SQLite, FastAPI with PostgreSQL, Node.js with Express, and Kafka plus stream processors. AI suggested FastAPI because the scoring harness has strong Python support and the challenge FAQ recommends Python.

I chose FastAPI with SQLite for the first version. This keeps setup small and makes `docker compose up` reliable. Idempotency is handled by a primary key on event_id. For production, I would move storage to PostgreSQL for transactions or ClickHouse for analytics, add Redis for live counters, and use Kafka for replayable event streaming.

## 4. Database choice

Options considered: SQLite, PostgreSQL, ClickHouse.

SQLite was selected because it requires no external setup, works well inside Docker, and is sufficient for challenge-scale evaluation.

For production deployment across multiple stores, PostgreSQL or ClickHouse would provide better scalability and concurrency.

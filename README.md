# Store Intelligence System

## Run in 5 commands

```bash
git clone https://github.com/yashwanth562/store-intelligence-purplle.git
cd store-intelligence-purplle
docker compose up --build
python pipeline/detect.py --zip "CAM 1 (1).zip" --out events.jsonl --store-id STORE_BLR_002
python pipeline/replay.py --file events.jsonl
```

API: http://localhost:8000/docs

## Main endpoints

- POST `/events/ingest`
- GET `/stores/{id}/metrics`
- GET `/stores/{id}/funnel`
- GET `/stores/{id}/heatmap`
- GET `/stores/{id}/anomalies`
- GET `/health`

## Live dashboard

```bash
python pipeline/dashboard.py --store-id STORE_BLR_002
```

## Data rule

Do not commit video files or raw datasets. Keep them outside the repo or list them in `.gitignore`.

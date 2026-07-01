# Frame Art Creator

A small FastAPI app that reformats an uploaded picture for **Samsung Frame TVs**
(3840×2160, 16:9) and returns a **short-lived (24h) URL** to the result. No user
data is persisted beyond the temporary image, which is stored in S3-compatible
object storage and expires automatically.

## How images are formatted

The output is always a 3840×2160 JPEG. You choose how the image is fit:

- **`cover` — crop to fill the screen.** The image is scaled **up or down** to fill
  the canvas and the overflow is cropped. No border, no fill needed.
- **`contain` — show the whole image with a border.** The image is scaled to fit
  (large images shrink; smaller ones keep their native size, never upscaled), centred,
  and padded with a chosen fill: white, black, a custom colour, or a decorative frame.

## Send straight to a Frame TV (local network)

The upload page can push the formatted image directly to a Samsung Frame's **Art
Mode** over the local network, using
[`samsung-tv-ws-api`](https://github.com/xchwarze/samsung-tv-ws-api). Enter the TV's
IP address and click **Send to TV**.

**This is server-side**, so the app must run on the **same network as the TV** (a
laptop, Raspberry Pi, or home server on the same Wi-Fi). A remote/cloud deployment
cannot reach a TV on your home LAN.

The first send makes the TV show an allow/deny prompt. Accept it; the resulting
pairing token is returned to your browser and stored in `localStorage`, so later sends
skip the prompt. Set `ARTCREATOR_TV_TOKEN_FILE` to persist the token server-side
instead.

## Storage & expiry

Reformatted images live in an S3-compatible bucket (MinIO for local dev). Each link
is valid for 24h: the app enforces the exact TTL on read, and a bucket lifecycle
rule removes the objects physically.

## Run locally

```bash
make up          # app on http://localhost:8000, MinIO on :9000
```

Open http://localhost:8000 for the upload page.

## API

- `POST /api/images` — multipart upload. Fields: `file`, `fit` (`cover|contain`,
  default `cover`), and — only when `fit=contain` — `fill` (`white|black|color|frame`),
  `color` (hex, when `fill=color`), `frame_id` (when `fill=frame`). Returns
  `{ url, expires_at, width, height, size_bytes }`.
- `GET /i/{token}` — serves the formatted JPEG, or 404 once expired.
- `GET /api/frames` — available decorative frames.
- `POST /api/frame/send` — JSON `{ token, host, tv_token?, matte?, show? }`. Uploads the
  stored image to the Frame TV at `host` and (by default) displays it. Returns
  `{ content_id, tv_token, displayed }`. Requires the server to share the TV's LAN.
- `GET /healthz` — liveness.

## Tests

Integration tests run against MinIO in Docker:

```bash
make test                                   # full suite
TESTS=tests/test_imaging.py make test       # a file
TESTS="-k expired" make test                # by keyword
```

The pure image-pipeline tests (`tests/test_imaging.py`, `tests/test_frames.py`) need
only Pillow and skip the object store; storage/API tests skip automatically when no
S3 endpoint is configured.

## Configuration

Environment variables (prefix `ARTCREATOR_`), see `.env.example`:

| Variable | Default | Purpose |
| --- | --- | --- |
| `S3_ENDPOINT_URL` | _unset_ | S3 endpoint (e.g. `http://localhost:9000` for MinIO) |
| `S3_BUCKET` | `frame-images` | Bucket for reformatted images |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | `minioadmin` | Credentials |
| `S3_REGION` | `us-east-1` | Region |
| `PUBLIC_BASE_URL` | `http://localhost:8000` | Base URL used to build returned links |
| `TTL_SECONDS` | `86400` | Link lifetime |
| `MAX_UPLOAD_BYTES` | `26214400` | Upload size limit (25 MiB) |
| `TV_PORT` | `8002` | Frame TV secure WebSocket port |
| `TV_TIMEOUT` | `10.0` | TV connection timeout (seconds) |
| `TV_TOKEN_FILE` | _unset_ | Optional path to persist the TV pairing token |

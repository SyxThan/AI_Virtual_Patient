# AI Virtual Patient (AVP)

**[Mở ứng dụng](https://benhnhanao.vercel.app) · [Chọn ca thực hành](https://benhnhanao.vercel.app/cases) · [Hướng dẫn chạy tại máy](#local-development)**

AI Virtual Patient giúp sinh viên y khoa luyện hỏi bệnh bằng tiếng Việt. Bạn trò chuyện với người bệnh mô phỏng, sau đó xem kết quả theo bảng kiểm OSCE và đọc phản hồi có trích dẫn để biết những nội dung cần luyện thêm.

Dự án của **TRINITY · PTIT** tham gia P-Innovation.

> **Phạm vi giáo dục** — Kết quả chỉ dùng để tự luyện tập, không có giá trị chứng nhận hay đánh giá chính thức. Nội dung ca bệnh cần được chuyên gia lâm sàng thẩm định. Vui lòng không nhập thông tin nhận dạng người bệnh thật.

## Thực hành trên bản online

1. **Đăng nhập** để bắt đầu thực hành. Nếu mới đăng ký, hãy xác nhận email trước khi đăng nhập.
2. **Chọn ca bệnh** trong thư viện, chọn chế độ thực hành và xác nhận đồng ý để bắt đầu.
3. **Đặt câu hỏi bằng văn bản.** Ô nhập hiển thị số ký tự và số lượt hỏi đã dùng. Nếu rời trang giữa chừng, chọn **Tiếp tục ca đang mở** khi hệ thống nhắc.
4. **Kết thúc ca** để xem điểm theo bảng kiểm, đọc phản hồi và theo dõi XP, huy hiệu trong hồ sơ. XP ghi nhận tiến độ luyện tập, còn bảng kiểm giúp xác định kỹ năng cần cải thiện.

## Giới hạn trên Production

| Phạm vi | Hạn mức |
| --- | --- |
| Mỗi tài khoản | 5 ca mới mỗi ngày, chỉ mở 1 ca cùng lúc |
| Mỗi ca | 30 lượt hỏi có phản hồi |
| Mỗi câu hỏi | 500 ký tự |
| Tần suất gửi của mỗi tài khoản | 10 lượt trong 60 giây |
| Toàn hệ thống | 100 ca mới mỗi ngày |

Hạn mức ngày được làm mới lúc **00:00 giờ Việt Nam (UTC+7)**. Xóa ca không hoàn lại lượt mở ca. Khi đủ 30 lượt hỏi, bạn vẫn có thể kết thúc ca để xem đánh giá.

Nếu AI không trả lời được, lần gửi đó vẫn tính vào giới hạn 60 giây nhưng không trừ lượt hỏi của ca. Hãy chờ phản hồi trước khi gửi câu tiếp theo.

## Kiến trúc triển khai

| Thành phần | Vai trò |
| --- | --- |
| Next.js trên Vercel | Giao diện thực hành, xem phản hồi và theo dõi tiến độ |
| FastAPI trên Azure | Kiểm tra quyền truy cập, quản lý ca, áp dụng hạn mức và điều phối các tác vụ AI |
| Supabase Auth và PostgreSQL | Xác thực tài khoản, lưu phiên thực hành, kết quả và tiến độ |
| Gemini | Mô phỏng hội thoại, hỗ trợ chấm theo bảng kiểm và tạo phản hồi |

**Bản online hiện chỉ hỗ trợ văn bản.** Nhận dạng giọng nói (STT) và đọc câu trả lời (TTS) đang tắt trên Production. Các hướng dẫn cấu hình giọng nói bên dưới dành cho môi trường chạy tại máy.

## Local development

The sections above describe the deployed application. Production uses a separate deployment bundle. Running this branch locally may give you different authentication, usage limits and progress tracking.

## Layout
| Path | What |
|---|---|
| `apps/api` | FastAPI backend: agents, guardrails, sessions, jobs (all business logic) |
| `apps/web` | Next.js frontend (App Router, TypeScript strict): UI only |
| `data/`, `schemas/` | Cases and the case JSON schema |
| `docs/` | Specs, ADRs (`docs/adr/`), API contract (`docs/specs/openapi.yaml`) |
| `evals/`, `scripts/` | Evaluation harness and helper scripts |

Architecture is recorded in `docs/adr/` and `CLAUDE.md`. The API contract is
`docs/specs/openapi.yaml` until `apps/api` generates the live schema.

## Prerequisites
- Python 3.12+
- Node.js 22+ and npm
- (Optional) GNU `make`. On Windows without make, use the native commands below.

## Backend (`apps/api`)
```bash
cd apps/api
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows (PowerShell):
#   .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m pytest -q                 # run tests
python -m uvicorn avp_api.main:app --reload --port 8000
```
Check: open http://localhost:8000/api/v1/health → `{"status":"ok"}`.
Docs (dev): http://localhost:8000/docs.

## Frontend (`apps/web`)
```bash
cd apps/web
npm install
npm run dev                         # http://localhost:3000
```
Set `NEXT_PUBLIC_API_URL` / `NEXT_PUBLIC_WS_URL` (see `.env.example`) to point at
the API. The browser never queries the database directly (ADR-0007).

## Environment
Copy `.env.example` to `.env` and fill it in. Secrets never go in git. Only
`NEXT_PUBLIC_*` variables reach the browser; a Supabase service-role key is never
one of them.

## Common commands
With `make` (see `Makefile` for all targets):
```bash
make test        # backend tests
make lint        # ruff + eslint
make dev         # start API and web
make check-llm   # every configured model (patient, evaluator, fallback, embedding) answers?
```
If Auto-OSCE scoring or the cited debrief fails with `PROVIDER_ERROR`, run
`cd apps/api && python ../../scripts/check_llm.py`: a `ClientError(404)` means a
model id was retired, `429` can indicate a rate or quota limit.
On Windows, double-click `run.bat` (or run `run` from the repo root): it opens
one window for the API (http://127.0.0.1:8000, auto-reload) and one for the web
(http://localhost:3000), installs web packages on first run, then opens the
browser. Close a window to stop that part. `set API_PORT=8001` / `set WEB_PORT=3001`
change the ports, `set NO_BROWSER=1` skips the browser, `set DRY_RUN=1` only
prints the commands. With VieNeu and/or the local STT server configured (below) it
opens one more window for each.

## Optional local speech synthesis with VieNeu-TTS
The patient's replies (voice and typed turns) can be spoken by
[VieNeu-TTS](https://github.com/pnnbao97/VieNeu-TTS) (Apache-2.0), self-hosted:
free, no cloud account, audio never leaves your machine. It runs as its own
process; `apps/api` only calls its HTTP API. Use its built-in voices only; do not
clone a real person's voice (model card terms).

1. Install [uv](https://docs.astral.sh/uv/), then (any folder outside this repo):
   ```powershell
   git clone https://github.com/pnnbao97/VieNeu-TTS.git D:\VieNeu-TTS
   cd D:\VieNeu-TTS
   uv sync                 # CPU (ONNX). NVIDIA GPU: uv sync --extra cuda
   ```
   The model (about 600 MB) downloads on first start into `HF_HOME`. If drive C:
   is short on space, set `VIENEU_HF_HOME` below to a folder on another drive.
2. In `apps/api/.env`:
   ```
   TTS_PROVIDER=vieneu
   TTS_BASE_URL=http://127.0.0.1:8880
   TTS_VOICE_ID=           # a built-in voice name; blank = server default
   TTS_TIMEOUT_S=30        # deadline for the whole reply (the last part)
   VIENEU_DIR=D:\VieNeu-TTS
   VIENEU_HF_HOME=D:\VieNeu-TTS\hf-home
   VIENEU_BACKEND=onnx     # or pytorch (GPU); see "Streaming and backend" below
   ```
   No quotes around values. Port 8880 (not 8000, which is this API); change both
   `TTS_BASE_URL` and `set VIENEU_PORT=...` together.
3. Run `run.bat`. List the voices (name, gender, region) once the VieNeu window
   says it is ready: `curl http://127.0.0.1:8880/v1/voices`.

**Streaming and backend (AVP-167).** Voice turns stream the reply: the API reads
VieNeu's PCM while it is being synthesized and sends it in parts, and the browser
plays the first part at once and the rest back to back (lip-sync follows). Only the
final reply that passed the Patient guardrails is spoken. Repeated lines come from
an in-process cache. Choose the VieNeu backend with `VIENEU_BACKEND` in
`apps/api/.env` (`run.bat` passes it on):
- `onnx` (CPU, recommended when Whisper uses the GPU): stays faster than real time
  and leaves the GPU to Whisper.
- `pytorch` (GPU, after `uv sync --extra cuda`): starts its first chunk a little
  sooner, but on the 6 GB test laptop a whole reply was not faster than ONNX and
  slowed down over a longer session, so it is not the default here.
- blank: VieNeu chooses (pytorch when the CUDA extra is installed).

`evals/latency.py` reports `tts_first_ms` (TTS start to the first part) and
`first_audio_ms` (question sent to the first part): compare backends with it.

Without `TTS_PROVIDER=vieneu`, nothing changes: voice turns use the offline fake
(a beep) and typed turns stay text only. Microphone input (STT) is separate: see
the next section.

## Optional local speech recognition with Whisper
The student's speech can be transcribed by a small self-hosted Whisper server
(`scripts/stt_server`, [faster-whisper](https://github.com/SYSTRAN/faster-whisper),
MIT): free, no cloud account, and the student's audio never leaves your machine
(it listens on 127.0.0.1 only and logs no audio or text). It runs in its own
virtualenv, outside `apps/api`, and speaks the OpenAI-compatible
`POST /v1/audio/transcriptions`, so any compatible server works too.

1. Create its virtualenv (any folder; here on drive D:) and install it:
   ```powershell
   uv venv --python 3.12 D:\avp-stt\.venv          # tested with Python 3.12
   uv pip install --python D:\avp-stt\.venv\Scripts\python.exe -r scripts\stt_server\requirements.txt
   ```
   The model downloads on first start into `HF_HOME` (`small` is about 480 MB).
   If drive C: is short on space, set `STT_HF_HOME` below to a folder on another drive.
2. In `apps/api/.env`:
   ```
   STT_PROVIDER=whisper
   STT_BASE_URL=http://127.0.0.1:8890
   STT_MODEL=small            # any faster-whisper model name; changing it needs no code change
   STT_TIMEOUT_S=30           # CPU transcribes the whole question first
   STT_SERVER_PYTHON=D:\avp-stt\.venv\Scripts\python.exe
   STT_HF_HOME=D:\avp-stt\hf-home
   ```
   No quotes around values. Port 8890 (not 8000, which is this API); change both
   `STT_BASE_URL` and `set STT_PORT=...` together. `STT_API_KEY` stays empty
   unless you start the server with `STT_SERVER_API_KEY`.
3. Run `run.bat`: it opens an "AVP STT" window. When it prints `ready`, check it:
   `curl http://127.0.0.1:8890/health`.

**NVIDIA GPU (AVP-167, tested on a 6 GB laptop GPU).** Install the CUDA 12 cuBLAS
and cuDNN 9 wheels into the same virtualenv (`server.py` puts their DLL folders on
`PATH` itself, no CUDA toolkit needed):
```powershell
uv pip install --python D:\avp-stt\.venv\Scripts\python.exe nvidia-cublas-cu12 "nvidia-cudnn-cu12==9.*"
```
then in `apps/api/.env` (`run.bat` passes them to the server as `WHISPER_*`):
```
STT_MODEL=large-v3-turbo
STT_DEVICE=cuda
STT_COMPUTE_TYPE=int8_float16
STT_BEAM_SIZE=1
STT_TIMEOUT_S=8
```
The server runs one warm-up transcription at start-up, so the first question is not
slow. `large-v3-turbo` on the GPU was both faster and more accurate than `small` on
the CPU here; Whisper and VieNeu together fit on a 6 GB card. Measure your machine
with `cd apps/api; python ../../evals/latency.py --providers env --mode voice` (it
writes `evals/results/latency-voice-*.json`; quote only those numbers). Blank
`STT_DEVICE` = CPU `int8`, beam 5 (as before). Without `STT_PROVIDER=whisper`,
nothing changes.

Windows equivalents (no make):
```powershell
# backend
cd apps/api; python -m pytest -q; python -m ruff check .
# web (separate terminal)
cd apps/web; npm run lint; npm run dev
```
See the [Makefile](Makefile) for case validation, database setup, client generation and evaluation commands.

## Contributing
One task = one branch = one PR; see `docs/git-workflow.md`. Start every task with
`python scripts/git_task.py preflight AVP-xxx`. CI (`.github/workflows/ci.yml`)
runs backend lint+tests and the web lint+build on every PR.

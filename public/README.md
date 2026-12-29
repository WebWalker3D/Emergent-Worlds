# Public observer

[The public site](https://civ.kairo.icu/) shows the original Alderfall run. Visitors can inspect the simulation without installing the desktop app. The landing page fetches a snapshot on load. The [live observer](https://civ.kairo.icu/live/) receives an ongoing stream.

The files here include the Kairo landing page, the shared navigation for both views, a static build script and a read-only relay. The [turn 37 story](https://civ.kairo.icu/live/#turn/5/37) and the archive screenshots refer to this specific world. When hosting another world, change those references and the branding before publishing.

## Local preview with nginx

1. Point a loopback-only observer at port 18776, for example with `python3 go.py --no-browser --port 18776`. Verify the port printed by Go. You can also use a dedicated SSH forward to the remote observer.
2. Run `python3 public/build.py build/www` from the repository root with a fresh destination. This builds an explicit list of public assets. Use that output as the document root. Keep the data folder, source checkout, model server and gift controls outside it.
3. Start `python3 public/relay.py` to serve only the observer's GET endpoints on loopback port 18777. Viewers share one upstream event stream. The world snapshot is shared for up to 650 milliseconds.
4. Copy `public/civ.conf` into an nginx HTTP configuration directory and adjust the document root. The example listens on `127.0.0.1:8080`. Test the configuration before reloading. For external hosting, terminate HTTPS on your own edge, restrict access to that edge and configure trusted proxy addresses for per-client limits.

## What visitors can see

Anyone with access can view simulated residents, their messages, prompts, model output, requests, errors, gift receipts and turn histories. Only use records intended for public viewing. The observer exposes no control interface. The application forwards only specific read requests and never forwards incoming cookies, credentials or request bodies to the simulation.

Check `/`, `/live/` and `/live/api/world` for HTTP 200, and verify that `/live/api/live` sends fresh events. Expect 404 on `/live/keeper.html` and `/live/api/status`, and 405 on POST to `/live/api/gifts`. The observer lists receipts at that last path using GET.

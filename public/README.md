# Public observer

[The public site](https://civ.kairo.icu/) shows the current Alderfall run alongside excerpts from the original. Visitors can inspect the simulation without installing the desktop app. The landing page fetches a snapshot on load. The [live observer](https://civ.kairo.icu/live/) receives an ongoing stream.

The files here include the Kairo landing page, shared navigation, a static archive and a read-only relay. A background worker draws the current settlement on supported browsers. Visitors with JavaScript or data loading disabled see the labeled day 12 map.

## What belongs to this world

The [resident archive](https://civ.kairo.icu/residents/) records the first 84 turns of the original world. Those three seasons contain 8,400 decisions. Each profile shows five selected decisions, changes in belief and motivation, and relationships. The archive stays fixed as the current world develops a history of its own. In either run, a resident’s numeric address stays the same if their name changes.

`founding.json` contains selected public facts and quotes. The builder renders them as HTML and keeps the source JSON out of the web root. The [model guide](https://civ.kairo.icu/how-it-works/), [technology guide](https://civ.kairo.icu/technology/), [watermill story](https://civ.kairo.icu/stories/watermills/), portraits and screenshots also refer to Alderfall. Replace these materials, the branding and the origin in `metadata.py` before publishing a different world.

The build generates canonical links, social previews, structured data, [robots.txt](https://civ.kairo.icu/robots.txt) and a [sitemap](https://civ.kairo.icu/sitemap.xml) from the same routes. The sitemap lists HTML documents only. The example nginx configuration tells crawlers to exclude API responses and keeps live data out of browser caches. Run `python3 -m unittest test_public test_seo` to check the public build, discovery files, links and read-only boundary without a running model.

## Local preview with nginx

1. Point a loopback-only observer at port 18776, for example with `python3 go.py --no-browser --port 18776`. Verify the port printed by Go. You can also use a dedicated SSH forward to the remote observer.
2. Run `python3 public/build.py build/www` from the repository root with a fresh destination. This builds an explicit list of public assets. Use that output as the document root. Keep the data folder, source checkout, model server and gift controls outside it.
3. Start `python3 public/relay.py` to serve only the observer's GET endpoints on loopback port 18777. Viewers share one upstream event stream. The world snapshot is shared for up to 650 milliseconds.
4. Copy `public/civ.conf` into an nginx HTTP configuration directory and adjust the document root. The example listens on `127.0.0.1:8080`. Test the configuration before reloading. For external hosting, terminate HTTPS on your own edge, restrict access to that edge and configure trusted proxy addresses for per-client limits.

## What visitors can see

Anyone with access can view simulated residents, their messages, prompts, model output, requests, errors, gift receipts and turn histories. Only use records intended for public viewing. The observer exposes no control interface. The application forwards only specific read requests and never forwards incoming cookies, credentials or request bodies to the simulation.

Check `/`, `/live/` and `/live/api/world` for HTTP 200, and verify that `/live/api/live` sends fresh events. Expect 404 on `/live/keeper.html` and `/live/api/status`, and 405 on POST to `/live/api/gifts`. The observer lists receipts at that last path using GET.

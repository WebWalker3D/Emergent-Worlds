"""One-button launcher. The three services stay on this computer."""
import argparse
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from urllib.parse import urlsplit
import webbrowser
from contextlib import ExitStack
from html import escape

import archive
import bootstrap
import observer
import simulate
import keeper

VC_RUNTIME='https://aka.ms/vs/17/release/vc_redist.x64.exe'


def check_windows_runtime():
    if os.name=='nt':
        import ctypes
        if getattr(sys,'frozen',False):
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        for library in ('msvcp140.dll','vcruntime140.dll','vcruntime140_1.dll'):
            try:
                ctypes.WinDLL(str(Path(os.environ['SystemRoot'])/'System32'/library))
            except OSError as exc:
                raise RuntimeError(f'Windows needs {library}. Install the Microsoft Visual C++ '
                                   f'x64 Redistributable from {VC_RUNTIME} and reopen Go.') from exc


def check_ollama(url, model):
    """Resolve an installed tag before opening the save. Adapted from sentarou."""
    parts = urlsplit(url)
    if (parts.scheme not in ('http', 'https') or not parts.hostname
            or parts.username is not None or parts.query or parts.fragment):
        raise ValueError('Use an HTTP(S) Ollama base URL without credentials, query or fragment.')
    try:
        with urllib.request.urlopen(url + '/api/tags', timeout=10) as response:
            installed = {entry['name'] for entry in json.load(response)['models']}
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise RuntimeError(f'Cannot list models at {url}. Is Ollama running? {exc}') from exc
    for candidate in (model, model + ':latest'):
        if candidate in installed:
            return candidate
    raise RuntimeError(f'Model {model!r} is missing from {url}. Install it with ollama pull {model}.')


class Browser(observer.Handler):
    status = "Preparing the simulation…"
    ready = False
    failed = False

    def do_GET(self):
        if self.ready or self.path.split('?')[0] != '/':
            return super().do_GET()
        refresh = '' if self.failed else '<meta http-equiv="refresh" content="2">'
        body = f"""<!doctype html><html lang="en"><meta charset="utf-8">{refresh}
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <title>Starting Emergent Worlds</title>
        <style>body{{margin:12vh auto;padding:24px;max-width:580px;background:#0e1219;color:#c2ccdc;
        font:16px/1.65 system-ui}}h1{{font:40px Georgia;color:#efca88}}strong{{color:#eee}}
        progress{{width:100%;accent-color:#79daac}}</style>
        <img src="/mark.svg" width="52" alt=""><h1>Emergent Worlds</h1>
        <strong>{escape(self.status).replace(VC_RUNTIME, f'<a style="color:#efca88" href="{VC_RUNTIME}">Microsoft</a>')}</strong>
        {'' if self.failed else '<p><progress></progress></p>'}
        <p>With the default backend, Go downloads the model and inference engine.
        Keep the Go window open while you watch. Your world is saved on this computer.</p>
        <p><a style="color:inherit" href="https://github.com/WebWalker3D/Emergent-Worlds">Emergent Worlds by Blaine Bouvier</a></p></html>""".encode()
        self.send_response(200)
        self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def status(text):
    Browser.status = str(text)
    print(text, flush=True)


def self_test():
    with tempfile.TemporaryDirectory() as temp:
        archive.DB = Path(temp).resolve()/'test.sqlite3'
        db = archive.connect()
        archive.initialize(db, simulate.society.genesis)
        assert len(observer.overview(db)['people']) == 100
        db.close()
        for name in observer.FILES:
            assert (observer.WEB / name).is_file(), name
        assert keeper.PAGE.is_file() and keeper.PAGE.name not in observer.FILES
        with observer.ThreadingHTTPServer(('127.0.0.1',0), observer.Handler) as http:
            threading.Thread(target=http.serve_forever,daemon=True).start()
            url = 'http://127.0.0.1:%s/' % http.server_port
            with urllib.request.urlopen(url+'api/world',timeout=8) as r:
                assert len(json.load(r)['people']) == 100
            with urllib.request.urlopen(url,timeout=8) as r:
                assert b'app.js' in r.read()
            with urllib.request.urlopen(url+'app.js',timeout=8) as r:
                assert r.headers.get_content_type()=='text/javascript'
            http.shutdown()
    print('Observer, simulation, save file and bundled assets OK.')


def stop(proc):
    if proc is not None and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(6)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def child_process(*args, **kwargs):
    # Only the launcher should receive console interrupts. A signal to the entire
    # terminal can otherwise interrupt a worker twice while SQLite is settling.
    if os.name == 'nt':
        kwargs['creationflags'] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs['start_new_session'] = True
    return subprocess.Popen(*args, **kwargs)


def native_env(folder):
    env = os.environ.copy()
    # Let the external executable resolve its own libraries outside PyInstaller.
    if sys.platform.startswith('linux'):
        env['LD_LIBRARY_PATH'] = os.pathsep.join(filter(None,[
            str(folder),env.get('LD_LIBRARY_PATH_ORIG',env.get('LD_LIBRARY_PATH') if not
                            getattr(sys,'frozen',False) else None)]))
    return env


def start_engine(bundle, slots, port, key, logfile):
    server, model, backend = bundle
    threads = max(1,min(8,(os.cpu_count() or 4)//2))
    cmd = [str(server),'-m',str(model),'-a',archive.MODEL,'--host','127.0.0.1',
           '--port',str(port),'--api-key',key,'-np',str(slots),'-c',str(2048*slots),
           '-t',str(threads),'-ngl','0' if backend=='cpu' else '99',
           '-fa','auto','--cache-ram','0','--no-webui']
    status(f'Loading Qwen3 on {backend.upper()} · Parallel requests: {slots}')
    proc = child_process(cmd, cwd=server.parent, env=native_env(server.parent),
                            stdout=logfile, stderr=subprocess.STDOUT)
    try:
        for _ in range(300):
            if proc.poll() is not None:
                break
            try:
                request=urllib.request.Request(f'http://127.0.0.1:{port}/health',
                                               headers={'Authorization':'Bearer '+key})
                with urllib.request.urlopen(request,timeout=1) as res:
                    if json.load(res).get('status')=='ok' and proc.poll() is None:
                        return proc
            except (OSError,ValueError):
                pass
            time.sleep(.5)
        raise RuntimeError('The inference engine could not start. See engine.log in the data folder.')
    except BaseException:
        stop(proc)
        raise


def run(args, directory, http, savedir):
    archive.DB=savedir/'alder.sqlite3'
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    key=secrets.token_hex(24)
    worker=engine=None
    services=ExitStack()
    frozen=getattr(sys,'frozen',False)
    command=[sys.executable]+([] if frozen else [str(Path(__file__).resolve())])+['--worker']
    try:
        if args.backend == 'ollama':
            url = args.ollama_url.rstrip('/')
            status('Checking installed Ollama models…')
            archive.MODEL = check_ollama(url, args.model)
            env = dict(os.environ, EW_DB=str(archive.DB), EW_PARALLEL=str(args.parallel or 4),
                       EW_OLLAMA_URL=url, EW_MODEL=archive.MODEL)
            env.pop('EW_MODEL_KEY', None)
        else:
            for cpu in ([True] if args.cpu else [False, True]):
                try:
                    bundle=bootstrap.prepare(directory,status,cpu=cpu)
                    backend=bundle[2]
                    slots=args.parallel or {'cpu':2,'cuda':8,'metal':4}[backend]
                    logpath=directory/'engine.log'
                    with logpath.open('wb') as log:
                        engine=start_engine(bundle,slots,port,key,log)
                    break
                except (OSError,RuntimeError,ValueError) as e:
                    if cpu or ('backend' in locals() and backend=='cpu'):
                        raise
                    status(f'Acceleration unavailable ({e}). Trying CPU mode.')
            env=dict(os.environ,EW_DB=str(archive.DB),EW_PARALLEL=str(slots),
                     EW_MODEL_PORT=str(port),EW_MODEL_KEY=key)
        env.update(EW_RUN_TURNS=str(args.turns or 0), EW_RUN_SEED='' if args.seed is None else str(args.seed))
        env.update(EW_COMMUNITY=str(int(args.society)), EW_BACKEND=args.backend, EW_RESIDENT_LANGUAGE=args.resident_language)
        status('Opening the saved world…')
        worker=child_process(command,env=env)
        started=time.monotonic()
        failures=[]
        while True:
            if worker.poll() is not None:
                if args.turns and worker.returncode==0:
                    status('Experiment complete.')
                    return
                raise RuntimeError('The simulation stopped. Check the Go console for details.')
            if not Browser.ready and archive.DB.exists():
                try:
                    db=archive.connect(True)
                    try:
                        Browser.ready=bool(db.execute('SELECT 1 FROM worlds LIMIT 1').fetchone())
                    finally:
                        db.close()
                except archive.sqlite3.Error:
                    pass
                if Browser.ready:
                    status(f'Watching at http://127.0.0.1:{http.server_port}/ · Press Ctrl+C to stop.')
                    if not args.test_model and not args.turns:
                        private = services.enter_context(keeper.desktop(directory))
                        status(f'Private gift controls: open {private} · Do not share this file.')
                        if args.gifts and not args.no_browser:
                            webbrowser.open(private.as_uri())
            if not Browser.ready and time.monotonic()-started>90:
                raise RuntimeError('The database could not be opened.')
            if args.test_model and Browser.ready:
                db=archive.connect(True)
                try:
                    world=observer.overview(db)
                    if len(world['people'])==100 and world['feed']:
                        first=world['feed'][0]
                        row=db.execute('SELECT response FROM attempts WHERE id=?',(first['id'],)).fetchone()
                        reply=archive.unpack(row[0])
                        if reply['usage']['completion_tokens'] > 0 and reply['chunks']:
                            status('Verified 100 residents and a live, recorded model decision.')
                            return
                finally:
                    db.close()
                if time.monotonic()-started>300:
                    raise RuntimeError('Timed out waiting for a model decision.')
            if engine is not None and engine.poll() is not None:
                failures=[ts for ts in failures if time.monotonic()-ts<90]
                if len(failures)>=3:
                    raise RuntimeError('Repeated engine failures. Restart with --cpu --parallel 1.')
                failures.append(time.monotonic())
                status('Restarting inference. Completed decisions are saved.')
                with logpath.open('wb') as log:
                    engine=start_engine(bundle,slots,port,key,log)
            time.sleep(.5)
    finally:
        stop(worker)
        stop(engine)
        services.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--turns',type=int,help='stop after N additional settled turns or extinction')
    parser.add_argument('--seed',type=int,help='paired decision sampling seed')
    parser.add_argument('--society', action='store_true',
                        help='enable persistent civic rules at the next settlement')
    parser.add_argument('--cpu',action='store_true',help='use only the CPU')
    parser.add_argument('--parallel',type=int,choices=range(1,17),metavar='1..16')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--gifts', action='store_true', help='open the private gift panel')
    parser.add_argument('--data',type=Path,default=Path.home()/'.emergent-worlds')
    parser.add_argument('--port',type=int,default=17881)
    parser.add_argument('--self-test',action='store_true')
    parser.add_argument('--test-model',action='store_true',
                        help='download and run the model for one decision in a temporary world')
    parser.add_argument('--backend', choices=('llama.cpp','ollama'), default='llama.cpp')
    parser.add_argument('--model', help='installed Ollama model name or tag')
    parser.add_argument('--ollama-url', help='Ollama base URL (default http://127.0.0.1:11434)')
    parser.add_argument('--language', choices=('en','es'), default='en', help='observer labels')
    parser.add_argument('--resident-language', choices=('en','es'), default='en',
                        help='language requested for resident responses')
    args=parser.parse_args()
    if args.turns is not None and (args.turns<1 or args.test_model or args.gifts or args.self_test):
        parser.error('--turns needs a positive count and cannot be combined with gifts or self-tests')
    if args.backend == 'ollama':
        if not args.model or not args.model.strip() or args.cpu:
            parser.error('Ollama requires --model NAME and manages its own CPU/GPU settings.')
        args.ollama_url = args.ollama_url or 'http://127.0.0.1:11434'
    elif args.model is not None or args.ollama_url is not None:
        parser.error('--model and --ollama-url require --backend ollama')
    observer.BACKEND = args.backend
    observer.LANGUAGE = args.language
    if args.self_test:
        return self_test()
    if args.test_model:
        args.no_browser=True
        args.port=0
        args.parallel=1
    directory=args.data.expanduser().resolve()
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    status(f'Emergent Worlds by Blaine Bouvier · Data folder: {directory}')
    try:
        lock=simulate.lock_file(directory/'go.lock')
    except OSError:
        url=(directory/'observer.url.txt').read_text()
        if not url.startswith('http://127.0.0.1:'):
            raise RuntimeError('This data directory is already in use.')
        status('Already running at '+url)
        if not args.no_browser:
            shortcut = directory/'Gifts.html'
            if args.gifts and not shortcut.is_file():
                status('Open Gifts again after the simulation finishes starting.')
            else:
                webbrowser.open(shortcut.as_uri() if args.gifts else url)
        return
    with lock:
        try:
            http=observer.ThreadingHTTPServer(('127.0.0.1',args.port),Browser)
        except OSError:
            http=observer.ThreadingHTTPServer(('127.0.0.1',0),Browser)
        with http:
            url=f'http://127.0.0.1:{http.server_port}/'
            (directory/'observer.url.txt').write_text(url)
            threading.Thread(target=http.serve_forever,daemon=True).start()
            status('Observer: '+url)
            if not args.no_browser:
                webbrowser.open(url)
            try:
                if args.backend == 'llama.cpp':
                    check_windows_runtime()
                if args.test_model:
                    with tempfile.TemporaryDirectory(dir=directory) as temp:
                        run(args,directory,http,Path(temp))
                else:
                    run(args,directory,http,directory)
            except Exception as exc:
                Browser.ready=False
                Browser.failed=True
                status(f'Startup error: {exc}')
                if not args.no_browser and sys.stdin.isatty():
                    input('Press Enter to close.')
                elif not args.no_browser:
                    time.sleep(8)
                raise
            finally:
                http.shutdown()


if __name__=='__main__':
    if sys.argv[1:]==['--worker']:
        # Terminate immediately on parent shutdown, even with a model call in
        # flight. The next worker recovers the unfinished attempt from SQLite.
        simulate.RUN_TURNS = int(os.environ.get('EW_RUN_TURNS',0))
        simulate.RUN_SEED = os.environ.get('EW_RUN_SEED') or None
        simulate.COMMUNITY = os.environ.get('EW_COMMUNITY') == '1'
        simulate.RESIDENT_LANGUAGE = os.environ.get('EW_RESIDENT_LANGUAGE', 'en')
        if os.environ.get('EW_BACKEND') == 'ollama':
            archive.MODEL = os.environ['EW_MODEL']
            simulate.OLLAMA_URL = os.environ['EW_OLLAMA_URL'] + '/api/chat'
        simulate.main()
        sys.exit()
    closing_now=False
    def shutdown(*_):
        global closing_now
        # The PyInstaller bootloader can forward the same console signal.
        # Repeated interrupts must not abort the cleanup of either child.
        if closing_now:
            return
        closing_now=True
        raise KeyboardInterrupt
    signal.signal(signal.SIGINT,shutdown)
    signal.signal(signal.SIGTERM,shutdown)
    if hasattr(signal,'SIGHUP'):
        signal.signal(signal.SIGHUP,shutdown)
    try:
        main()
    except KeyboardInterrupt:
        print('Stopped. Launch Go again to resume.')

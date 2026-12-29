"""Provision a pinned local llama.cpp server and model using Python 3.12+."""
import hashlib
from http.client import HTTPException
from pathlib import Path, PureWindowsPath
import platform
import re
import shutil
import ssl
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener
import zipfile

RELEASE = "https://github.com/ggml-org/llama.cpp/releases/download/b11000/"
# Sizes and SHA-256s pinned from ggml-org/llama.cpp's GitHub release API.
ASSETS = {
    "llama-b11000-bin-ubuntu-x64.tar.gz":
        (16852050, "b11fb94cb1f42dfd1db0833427f194185e590e5b93b586d43ef8abbb0c74e861"),
    "llama-b11000-bin-ubuntu-cuda-12.8-x64.tar.gz":
        (168843275, "527d7047adf8f6500f09d7545bd8eb6869358b07ab5a0f3373c40c0b4a8d0c72"),
    "cudart-llama-b11000-bin-ubuntu-cuda-12.8-x64.tar.gz":
        (594373377, "c4a48714bcd0998944cd7566d805bb72f2567848aa2b54fb003355e537b7f2e9"),
    "llama-b11000-bin-win-cpu-x64.zip":
        (18434702, "b6f6896d2e98c8af9ec89b2e05db05f469f295019a62446aa7472ce2b52abb29"),
    "llama-b11000-bin-win-cuda-12.4-x64.zip":
        (254222472, "f90e829483b17499311e515966d652337fc414c35c92b5b7bf892c3673d1b6f1"),
    "cudart-llama-bin-win-cuda-12.4-x64.zip":
        (391443627, "8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6"),
    "llama-b11000-bin-macos-arm64.tar.gz":
        (11153632, "118600a1f2a285a60be799cf5940856c36a3e09d37508142571cd9c69b7daa44"),
    "llama-b11000-bin-macos-x64.tar.gz":
        (11201247, "ea703ecf830b64bfe4cd9204127a97557e6d5e637f86aed7d9b69d55ff52e1ef"),
}
MODEL_URL = ("https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/"
             "a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf")
MODEL = (2497281120, "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597")
MIB = 1024 * 1024


def _cuda(system):
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=driver_version,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for line in result.stdout.splitlines():
            driver, memory = line.split(",")
            # Some nominal 8 GiB cards report a few MiB less after reservations.
            if int(memory) >= 8000 and int(driver.split(".")[0]) >= (552 if system == "Windows" else 570):
                return True
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return False


def _platform(cpu):
    system, arch = platform.system(), platform.machine().lower()
    if arch in ("amd64", "x86_64", "x64"):
        arch = "x64"
    if system == "Darwin" and arch in ("arm64", "x64"):
        return f"macos-{arch}", "cpu" if cpu else "metal"
    if system not in ("Windows", "Linux") or arch != "x64":
        raise RuntimeError("Use x64 Linux, x64 Windows, or an Apple silicon or Intel Mac.")
    cuda = not cpu and _cuda(system)
    if system == "Windows":
        return ("win-cuda-12.4-x64", "cuda") if cuda else ("win-cpu-x64", "cpu")
    return ("ubuntu-cuda-12.8-x64", "cuda") if cuda else ("ubuntu-x64", "cpu")


class _SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"):
            raise ValueError("Refusing a download redirect without HTTPS.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _opener():
    context = ssl.create_default_context()
    # A packaged Python may have no root certificates at its build-time path.
    # The desktop workflow bundles a CA file. Source installs use system roots.
    if getattr(sys, "frozen", False):
        import certifi
        context.load_verify_locations(cafile=certifi.where())
    elif sys.platform == "darwin" and Path("/etc/ssl/cert.pem").is_file():
        context.load_verify_locations(cafile="/etc/ssl/cert.pem")
    return build_opener(_SecureRedirect, HTTPSHandler(context=context))


def _valid(path, size, digest):
    if path.stat().st_size != size:
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == digest


def _transfer(url, part, size, status):
    offset = part.stat().st_size if part.exists() else 0
    headers = {"User-Agent": "Local-simulation-bootstrap/1", "Accept-Encoding": "identity"}
    if offset:
        headers["Range"] = f"bytes={offset}-"
    with _opener().open(Request(url, headers=headers), timeout=60) as response:
        if response.status == 200:
            offset = 0  # The server ignored Range. Start over, never append a full file.
        elif response.status == 206:
            value = response.headers.get("Content-Range", "")
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", value)
            if (not match or int(match[1]) != offset or int(match[3]) != size
                    or not offset <= int(match[2]) < size):
                raise ValueError("The download server returned an unexpected byte range.")
        else:
            raise ValueError(f"Unexpected HTTP status {response.status}.")
        last_update = 0
        with part.open("ab" if offset else "wb") as out:
            while block := response.read(MIB):
                offset += len(block)
                if offset > size:
                    raise ValueError("File exceeds its pinned size.")
                out.write(block)
                if time.monotonic() - last_update >= 0.5 or offset == size:
                    status(f"Downloading {part.stem} · {offset * 100 // size}% "
                           f"({offset // MIB} of {size // MIB} MiB)")
                    last_update = time.monotonic()
        if offset < size:
            raise ConnectionError("Incomplete download")


def _download(url, path, expected, status):
    """Resume interrupted transfers. Only publish files matching the pinned digest."""
    if not url.startswith("https://"):
        raise ValueError("HTTPS is required.")
    part = path.with_name(path.name + ".part")
    size, digest = expected
    for file in (path, part):
        if file.is_symlink() or (file.exists() and (not file.is_file() or file.stat().st_nlink != 1)):
            raise ValueError(f"Expected a regular file for {file.name}.")
    if path.exists():
        status(f"Checking {path.name}…")
        if _valid(path, size, digest):
            return path
        raise ValueError(f"Checksum failed for {path.name}. Move it out of the cache and try again.")
    failures = 0
    corrupt = False
    while True:
        before = part.stat().st_size if part.exists() else 0
        if before < size:
            try:
                _transfer(url, part, size, status)
            except (URLError, HTTPException, ConnectionError, TimeoutError) as exc:
                if isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
                    raise RuntimeError(f"Could not download {path.name} (HTTP {exc.code}).") from exc
                if part.exists() and part.stat().st_size > before:
                    failures = 0
                failures += 1
                if failures > 4:
                    raise RuntimeError(f"Download interrupted. Check your network and retry to resume {path.name}.") from exc
                status(f"Connection interrupted. Retrying {path.name}…")
                time.sleep(2 ** (failures - 1))
                continue
        status(f"Checking {path.name}…")
        if _valid(part, size, digest):
            part.replace(path)
            return path
        part.unlink()
        if corrupt:
            raise ValueError(f"Checksum failed twice for {path.name}.")
        corrupt = True
        status(f"Discarded a damaged download. Restarting {path.name}…")


def _name(raw):
    """Flatten release directories and reject path traversal on either OS."""
    path = PureWindowsPath(raw)
    if (path.anchor or ".." in path.parts or "\\" in raw or ":" in raw or
            not re.fullmatch(r"[A-Za-z0-9_.+-]+", path.name) or path.name.endswith(".") or
            re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", path.name)):
        raise ValueError(f"Unsafe archive entry: {raw!r}")
    return path.name


def _extract(archive, dest):
    # No archive paths are used as directories. Write regular files exclusively
    # and resolve local Unix library aliases after all files have been copied.
    aliases = {}
    def copy(name, source):
        with source, (dest / name).open("xb") as out:
            shutil.copyfileobj(source, out, MIB)

    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                name = _name(item.filename)
                if stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError("Unexpected symlink in Windows archive.")
                if not item.is_dir():
                    copy(name, z.open(item))
    else:
        with tarfile.open(archive, "r:gz") as tar:
            for item in tar:
                name = _name(item.name)
                if item.isfile():
                    copy(name, tar.extractfile(item))
                elif item.issym() or item.islnk():
                    aliases[name] = _name(item.linkname)
                elif not item.isdir():
                    raise ValueError("Unexpected special file in runtime archive.")
    for name, target in aliases.items():
        seen = {name}
        while target in aliases and target not in seen:
            seen.add(target)
            target = aliases[target]
        if target in seen or not (dest / target).is_file():
            raise ValueError("Invalid library link in runtime archive.")
        (dest / name).symlink_to(target)


def _runtime(directory, status, cpu):
    variant, backend = _platform(cpu)
    windows = variant.startswith("win")
    executable = "llama-server.exe" if windows else "llama-server"
    dest = directory / f"llama-b11000-{variant}"
    filename = f"llama-b11000-bin-{variant}" + (".zip" if windows else ".tar.gz")
    files = [filename]
    if backend == "cuda":
        runtime = filename.replace("-b11000", "") if windows else filename
        files.append("cudart-" + runtime)
    archives = [_download(RELEASE + f, directory / f, ASSETS[f], status) for f in files]
    status(f"Preparing llama.cpp b11000 ({backend.upper()})…")
    # Rebuild from verified archives each time, including all dynamic libraries.
    # Never unpack into an existing directory or follow preexisting links.
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        stage = Path(tmp) / "new"
        stage.mkdir()
        for archive in archives:
            _extract(archive, stage)
        if not (stage / executable).is_file():
            raise ValueError("The runtime archive is missing llama-server.")
        (stage / executable).chmod(0o755)
        (stage / ".installed").touch()
        old = Path(tmp) / "old"
        if dest.is_symlink() or dest.is_junction() or (dest.exists() and not (dest / ".installed").is_file()):
            raise ValueError(f"Unexpected directory at {dest}. Choose an empty cache.")
        if dest.exists():
            dest.rename(old)
        try:
            stage.rename(dest)
        except OSError:
            if old.exists():
                old.rename(dest)
            raise
    return dest / executable, backend


def prepare(directory, status, cpu=False):
    """Return (server_path, model_path, backend). Pass cpu=True for CPU fallback."""
    directory = Path(directory).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    server, backend = _runtime(directory, status, cpu)
    model = _download(MODEL_URL, directory / "model.gguf", MODEL, status)
    return server, model, backend

#!/usr/bin/env python3
r"""
deploy.py — build + deploy this watchface to https://face.miwatch.de

Usage:
    python deploy.py                       # build (compile/compile.cmd) + create-or-update on server
    python deploy.py --id 1234             # update existing Face.id
    python deploy.py --no-build            # skip compile, just upload
    python deploy.py --name "notify cmd"   # override face name
    python deploy.py --gen-id 666          # device genId (default 666 = Mi Band 11)
    python deploy.py --token XXXX          # Bearer token (or set FACE_DEPLOY_TOKEN env)

Config file deploy*.yaml (same dir, first match; deploy.yaml preferred) may hold:
    token: ...
    face_id: 1234          # Face.id to always update
    gen_id: 666
    name: notify_cmd
    model: miwear.watch.q66cn    # faceModel; leave empty for genId 567 (mb10pro)
    author: m0tral               # publishName
    intro: text                  # description
    face: C:\path\to\x.face      # overrides output/notify_cmd.face
    icon: C:\path\to\y.png       # overrides output/preview.png
    aod: C:\path\to\z.bin        # optional AOD package
    compile: "<cmd>"             # build command; must print "No Errors".
                                 # If unset, falls back to compile.cmd next
                                 # to this script; if that is also missing,
                                 # the build step is skipped.
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import uuid

BASE_URL = "https://face.miwatch.de"
ENDPOINT = BASE_URL + "/face_deploy.php"

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "watchface.fprj")
COMPILE = os.path.join(HERE, "compile.cmd")
FACE_FILE = os.path.join(HERE, "output", "notify_cmd.face")
ICON_FILE = os.path.join(HERE, "output", "preview.png")
if not os.path.exists(ICON_FILE):
    ICON_FILE = os.path.join(HERE, "images", "preview.png")


def _cfg_path():
    """First deploy*.yaml next to this script (deploy.yaml, then
    per-app names like deploy_config_mb10p_app.yaml)."""
    names = sorted(n for n in os.listdir(HERE)
                   if n.startswith("deploy") and n.endswith((".yaml", ".yml")))
    if "deploy.yaml" in names:
        names.remove("deploy.yaml")
        names.insert(0, "deploy.yaml")
    return os.path.join(HERE, names[0]) if names else os.path.join(HERE, "deploy.yaml")


def load_cfg():
    """Flat key: value YAML — no PyYAML dependency."""
    path = _cfg_path()
    cfg = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip() if not line.lstrip().startswith("#") else ""
                if not line or ":" not in line:
                    continue
                k, _, v = line.partition(":")
                cfg[k.strip()] = v.strip().strip("'\"")
    except OSError:
        pass
    return cfg


def save_cfg(values):
    path = _cfg_path()
    with open(path, "w", encoding="utf-8") as f:
        f.write("# deploy.py config — token grants deploy access, keep out of git\n")
        for k, v in values.items():
            if v in (None, ""):
                continue
            f.write(f"{k}: {v}\n")


def mime_for(path):
    ext = os.path.splitext(path)[1].lower()
    return {
        ".png": "image/png",
        ".gif": "image/gif",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".zip": "application/zip",
    }.get(ext, "application/octet-stream")


def post_multipart(url, token, fields, files):
    boundary = "----deploy" + uuid.uuid4().hex
    body = bytearray()

    for name, value in fields.items():
        if value is None or value == "":
            continue
        body += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()

    for name, path in files.items():
        if path is None:
            continue
        fname = os.path.basename(path)
        body += (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="{name}"; filename="{fname}"\r\n'
            f'Content-Type: {mime_for(path)}\r\n\r\n'
        ).encode()
        with open(path, "rb") as f:
            body += f.read()
        body += b"\r\n"

    body += f"--{boundary}--\r\n".encode()

    req = urllib.request.Request(url, data=bytes(body), method="POST")
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Accept", "application/json")

    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def main():
    cfg = load_cfg()

    ap = argparse.ArgumentParser(description="Build & deploy watchface to face.miwatch.de")
    ap.add_argument("--id", type=int, help="Face.id (row id) to update")
    ap.add_argument("--name", default=cfg.get("name", "notify_cmd"), help="face name (create)")
    ap.add_argument("--gen-id", type=int, default=int(cfg.get("gen_id", 666)), help="device genId (default 666 = MB11)")
    ap.add_argument("--model", default=cfg.get("model", "miwear.watch.q66cn"), help="faceModel (versionName)")
    ap.add_argument("--author", default=cfg.get("author", ""), help="publishName override")
    ap.add_argument("--intro", default=cfg.get("intro", ""), help="description text")
    ap.add_argument("--type", dest="app_type", type=int, default=int(cfg.get("app_type", 0)), help="app_type")
    ap.add_argument("--price", type=float, default=0.0)
    ap.add_argument("--priceE", type=float, default=0.0)
    ap.add_argument("--face", default=cfg.get("face") or FACE_FILE, help="path to .face/.bin/.zip to upload")
    ap.add_argument("--icon", default=cfg.get("icon") or ICON_FILE, help="path to preview image")
    ap.add_argument("--aod", default=cfg.get("aod"), help="optional AOD package")
    ap.add_argument("--token", default=os.environ.get("FACE_DEPLOY_TOKEN") or cfg.get("token", ""))
    ap.add_argument("--no-build", action="store_true", help="skip compile.cmd")
    ap.add_argument("--save-config", action="store_true", help="write used values to deploy.yaml")
    args = ap.parse_args()

    if not args.token:
        sys.exit("error: no token — pass --token, set FACE_DEPLOY_TOKEN, or put token: in deploy.yaml")

    if not args.no_build:
        compile_cmd = cfg.get("compile", "")
        if compile_cmd:
            print("[build]", compile_cmd)
            r = subprocess.run(compile_cmd, shell=True, capture_output=True, text=True)
            sys.stdout.write(r.stdout)
            if r.returncode != 0 or "No Errors" not in r.stdout:
                sys.stderr.write(r.stderr)
                sys.exit(f"error: build failed (rc={r.returncode})")
        elif os.path.exists(COMPILE):
            print("[build] compile.cmd ...")
            r = subprocess.run(["cmd", "/c", COMPILE], cwd=HERE, capture_output=True, text=True)
            sys.stdout.write(r.stdout)
            if r.returncode != 0 or "No Errors" not in r.stdout:
                sys.stderr.write(r.stderr)
                sys.exit(f"error: build failed (rc={r.returncode})")
        else:
            print("[build] no compile configured — skipping")

    if not os.path.exists(args.face):
        sys.exit(f"error: face file not found: {args.face}")
    if not os.path.exists(args.icon):
        sys.exit(f"error: icon not found: {args.icon}")

    fields = {
        "faceName": args.name,
        "genId": args.gen_id,
        "faceModel": args.model,
        "faceAuthor": args.author,
        "faceIntro": args.intro,
        "faceType": args.app_type,
        "price": args.price,
        "priceE": args.priceE,
    }
    upd_id = args.id or cfg.get("face_id", "")
    if upd_id:
        fields["id"] = upd_id

    files = {"faceFile": args.face, "faceIcon": args.icon}
    if args.aod:
        if not os.path.exists(args.aod):
            sys.exit(f"error: aod file not found: {args.aod}")
        files["faceAod"] = args.aod

    print(f"[deploy] {os.path.basename(args.face)} -> {ENDPOINT}")
    code, raw = post_multipart(ENDPOINT, args.token, fields, files)
    try:
        resp = json.loads(raw)
    except ValueError:
        sys.exit(f"error: server answered {code}: {raw[:400]!r}")

    print(json.dumps(resp, indent=2, ensure_ascii=False))
    if code != 200 or not resp.get("success"):
        sys.exit(f"error: deploy failed ({code})")

    print(f"[done] {resp.get('action')} faceId={resp.get('faceId')} id={resp.get('id')} url={resp.get('faceUrl')}")

    if args.save_config:
        save_cfg({
            "token": args.token,
            "face_id": resp.get("id") or "",
            "gen_id": resp.get("genId") or args.gen_id,
            "name": args.name,
            "model": args.model,
            "author": args.author,
            "intro": args.intro,
        })
        print("[cfg] saved deploy.yaml")


if __name__ == "__main__":
    main()

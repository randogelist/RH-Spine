#!/usr/bin/env python3
"""One-time administrator setup for TEST000001. No Lean/Lake invocation.

Run only in an authenticated Netcup root console, not a GitHub job.
Use --install-bwrap to authorize distribution package installation if absent.
The exact plan and worker are embedded, not obtained from the runner checkout.
This prepares and tests isolation; activation stays disabled. With
--install-relay, start only a restricted socket service and synthetic smoke.
No proof request is submitted.
"""
import argparse
import hashlib
import json
import os
import pathlib
import pwd
import grp
import re
import socket
import stat
import subprocess
import sys

HOST="v2202607376101477840"
ACCOUNT="netcup-spine-worker"
PROFILE=pathlib.Path("/srv/netcup-spine-worker/TEST000001")
CONF=pathlib.Path("/etc/netcup-spine-worker")
OUT=pathlib.Path("/var/lib/netcup-spine-worker/TEST000001")
LIBEXEC=pathlib.Path("/usr/local/libexec/netcup-spine-worker")
PLAN_BLOB="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
RELAY_BROKER="#!/usr/bin/env python3\n\"\"\"Fixed TEST000001 work-only broker, socket-activated outside GitHub Actions.\"\"\"\nimport base64\nimport hashlib\nimport json\nimport os\nimport pathlib\nimport re\nimport socket\nimport stat\nimport struct\nimport subprocess\nimport tempfile\nimport threading\nimport time\n\nHOST=\"v2202607376101477840\"\nRID=\"FD-FC-PGRH-WORK-0001\"\nPLAN=\"7e5fc928fee50d2079a7eefa7b3065f8c1f5377e\"\nSOURCE=\"f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc\"\nOLD_PIN=\"911540d4d2909ed1a99291b609a07e242167a61a\"\nROOT=pathlib.Path(\"/var/lib/netcup-spine-worker/TEST000001\")\nSTATE=ROOT/\"relay-state.json\"\nCONFIG=pathlib.Path(\"/etc/netcup-spine-worker/TEST000001.json\")\nWORKER=\"/usr/local/libexec/netcup-spine-worker/cached-test000001-worker.py\"\nMAX_LOG=32*1024*1024\nMAX_JSON=1024*1024\nLOCK=threading.RLock()\n\ndef need(ok,msg):\n    if not ok: raise ValueError(msg)\n\ndef read_regular(path,limit):\n    with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),\"rb\") as f:\n        s=os.fstat(f.fileno())\n        need(stat.S_ISREG(s.st_mode) and s.st_size<=limit,\"invalid file type/size\")\n        data=f.read(limit+1)\n        need(len(data)<=limit,\"file too large\")\n        return data\n\ndef atomic(path,obj):\n    data=(json.dumps(obj,sort_keys=True,indent=2)+\"\\n\").encode()\n    fd,tmp=tempfile.mkstemp(prefix=\".relay-\",dir=path.parent)\n    try:\n        with os.fdopen(fd,\"wb\") as f:\n            f.write(data); f.flush(); os.fsync(f.fileno())\n        os.replace(tmp,path)\n        d=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)\n        try: os.fsync(d)\n        finally: os.close(d)\n    finally:\n        if os.path.exists(tmp): os.unlink(tmp)\n\ndef config():\n    for path in (CONFIG,CONFIG.parent):\n        s=path.lstat()\n        need(s.st_uid==0 and not(s.st_mode&0o022) and not path.is_symlink(),\"untrusted activation\")\n    a=json.loads(read_regular(CONFIG,MAX_JSON))\n    need(a.get(\"schema\")==\"netcup-cached-work-activation-v1\" and\n         a.get(\"worker_uid\")==os.getuid() and os.getuid()!=0 and\n         a.get(\"worker_account\")==\"netcup-spine-worker\" and\n         a.get(\"plan_git_blob\")==PLAN and a.get(\"source_inventory_digest\")==SOURCE,\n         \"activation identity mismatch\")\n    return a\n\ndef authorized(a):\n    pin=a.get(\"adopted_provider_commit\")\n    return (a.get(\"enabled\") is True and isinstance(pin,str) and\n        re.fullmatch(r\"[0-9a-f]{40}\",pin) is not None and pin!=OLD_PIN and\n        a.get(\"downstream_provider_commit\")==pin and\n        all(a.get(k) is True for k in (\"provider_sync_reviewed\",\"isolation_reviewed\",\"work_request_authorized\")))\n\ndef load_state():\n    if not STATE.exists():\n        return {\"status\":\"IDLE\",\"request_id\":RID}\n    s=json.loads(read_regular(STATE,MAX_JSON))\n    need(s.get(\"request_id\")==RID,\"state identity mismatch\")\n    return s\n\ndef public_state(s):\n    return {k:s[k] for k in (\"request_id\",\"status\",\"classification\",\"started_unix\",\n            \"completed_unix\",\"result_sha256\",\"failure_kind\") if k in s}\n\ndef result_files(s):\n    # Only a result written by the fixed worker, never a caller-supplied path.\n    name=s.get(\"job_directory\",\"\")\n    need(isinstance(name,str) and re.fullmatch(r\"work-[a-z0-9_]+\",name),\"invalid job name\")\n    d=ROOT/name\n    meta=d.lstat()\n    need(stat.S_ISDIR(meta.st_mode) and meta.st_uid==os.getuid(),\"invalid job directory\")\n    result=read_regular(d/\"result.json\",MAX_JSON)\n    log=read_regular(d/\"combined.log\",MAX_LOG)\n    r=json.loads(result)\n    need(r.get(\"request_id\")==RID and r.get(\"plan_git_blob\")==PLAN and\n         r.get(\"source_inventory_digest\")==SOURCE and r.get(\"hostname\")==HOST and\n         r.get(\"finalized\") is False and r.get(\"published\") is False,\n         \"worker result identity mismatch\")\n    need(hashlib.sha256(log).hexdigest()==r.get(\"combined_log_sha256\"),\"log hash mismatch\")\n    return r,result,log\n\ndef worker_run():\n    try:\n        p=subprocess.run([\"/usr/bin/python3\",\"-I\",WORKER],capture_output=True,\n           timeout=1900,env={\"PATH\":\"/usr/bin:/bin\",\"HOME\":\"/nonexistent\"})\n        # Worker stdout is a small machine-readable receipt, not a shell command.\n        need(len(p.stdout)<=MAX_JSON,\"oversized worker response\")\n        summary=json.loads(p.stdout)\n        path=pathlib.Path(summary[\"result_path\"])\n        need(path.name==\"result.json\" and path.parent.parent==ROOT,\"unexpected result path\")\n        s=load_state()\n        s[\"job_directory\"]=path.parent.name\n        r,raw,log=result_files(s)\n        need(r[\"status\"] in (\"PASS\",\"FAILED\"),\"unexpected compiler result\")\n        expected=\"NETCUP_WORK_PASS\" if r[\"status\"]==\"PASS\" else \"NETCUP_WORK_FAILED\"\n        need(r.get(\"classification\")==expected and (p.returncode==0)==(r[\"status\"]==\"PASS\"),\n             \"worker exit/status mismatch\")\n        if r[\"status\"]==\"PASS\":\n            cmds=r.get(\"compiler_commands\",[])\n            need([c.get(\"module\") for c in cmds]==[\"Statements\",\"ConditionalSpine\",\"Audit\"]\n                 and all(c.get(\"returncode\")==0 for c in cmds),\"missing compiler step\")\n            need(all(re.fullmatch(r\"[0-9a-f]{64}\",r.get(\"binary_inventory\",{}).get(m+e,\"\"))\n                 for m in (\"Statements\",\"ConditionalSpine\",\"Audit\") for e in (\".olean\",\".ilean\")),\n                 \"incomplete binary inventory\")\n        s.update(status=r[\"status\"],classification=expected,\n                 completed_unix=int(time.time()),result_sha256=hashlib.sha256(raw).hexdigest())\n        with LOCK: atomic(STATE,s)\n    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:\n        with LOCK:\n            s=load_state()\n            s.update(status=\"FAILED\",classification=\"NETCUP_WORK_FAILED\",\n                     failure_kind=type(e).__name__,completed_unix=int(time.time()))\n            atomic(STATE,s)\n\ndef handle(req):\n    need(isinstance(req,dict),\"request object required\")\n    op=req.get(\"operation\")\n    need(op in (\"health\",\"smoke\",\"status\",\"submit\",\"result\",\"diagnostics\"),\"operation not allowed\")\n    expected={\"operation\"} if op in (\"health\",\"smoke\") else {\"operation\",\"request_id\"}\n    if op==\"submit\": expected|={\"plan_git_blob\",\"source_inventory_digest\"}\n    if op==\"diagnostics\": expected|={\"offset\",\"limit\"}\n    need(set(req)==expected,\"unexpected request fields\")\n    if op not in (\"health\",\"smoke\"): need(req.get(\"request_id\")==RID,\"request ID not authorized\")\n    with LOCK:\n        a=config()\n        s=load_state()\n        if op==\"health\":\n            return {\"status\":\"OK\",\"host\":HOST,\"service\":\"TEST000001_WORK_RELAY_V1\",\n                    \"activation_enabled\":authorized(a),\"request_state\":public_state(s),\n                    \"classification_ceiling\":\"NETCUP_WORK_PASS\",\"finalization_supported\":False,\n                    \"publication_supported\":False}\n        if op==\"smoke\":\n            need(not a.get(\"enabled\") and s[\"status\"]==\"IDLE\",\"smoke requires inactive idle profile\")\n            p=subprocess.run([\"/usr/bin/python3\",\"-I\",WORKER,\"--smoke-only\"],capture_output=True,\n                  timeout=180,env={\"PATH\":\"/usr/bin:/bin\",\"HOME\":\"/nonexistent\"})\n            need(p.returncode==0 and len(p.stdout)<=MAX_JSON,\"synthetic worker smoke blocked\")\n            r=json.loads(p.stdout)\n            need(r.get(\"status\")==\"NETCUP_DEDICATED_WORKER_SMOKE_PASS\" and\n                 r.get(\"lean_execution\")==\"NONE\" and r.get(\"source_inventory_digest\")==SOURCE,\n                 \"smoke receipt mismatch\")\n            return r\n        if op==\"status\": return public_state(s)\n        if op==\"submit\":\n            need(req[\"plan_git_blob\"]==PLAN and req[\"source_inventory_digest\"]==SOURCE,\"candidate pin mismatch\")\n            # No arbitrary source, executable, command, filesystem path or extra work.\n            if not authorized(a):\n                return {\"status\":\"BLOCKED\",\"reason\":\"SERVER_ACTIVATION_DISABLED\",\n                        \"request_id\":RID,\"classification_ceiling\":\"TRANSPORT_ONLY\"}\n            if s[\"status\"]!=\"IDLE\": return public_state(s)\n            s={\"status\":\"RUNNING\",\"request_id\":RID,\"started_unix\":int(time.time())}\n            atomic(STATE,s)\n            threading.Thread(target=worker_run,daemon=True).start()\n            return public_state(s)\n        need(s[\"status\"] in (\"PASS\",\"FAILED\") and \"job_directory\" in s,\"result unavailable\")\n        r,raw,log=result_files(s)\n        need(hashlib.sha256(raw).hexdigest()==s.get(\"result_sha256\"),\"result changed\")\n        if op==\"result\": return r\n        offset,limit=req[\"offset\"],req[\"limit\"]\n        need(type(offset) is int and type(limit) is int and 0<=offset<=len(log) and 1<=limit<=65536,\"invalid diagnostic range\")\n        chunk=log[offset:offset+limit]\n        return {\"request_id\":RID,\"offset\":offset,\"next_offset\":offset+len(chunk),\n                \"total_bytes\":len(log),\"combined_log_sha256\":r[\"combined_log_sha256\"],\n                \"base64\":base64.b64encode(chunk).decode(\"ascii\")}\n\ndef main():\n    need(socket.gethostname()==HOST and os.getuid()!=0,\"wrong worker host/identity\")\n    need(not os.getenv(\"GITHUB_ACTIONS\") and not os.getenv(\"RUNNER_TRACKING_ID\"),\"not an independent service\")\n    config()\n    need(os.getenv(\"LISTEN_PID\")==str(os.getpid()) and os.getenv(\"LISTEN_FDS\")==\"1\",\"systemd socket required\")\n    # On service restart, never repeat an interrupted request automatically.\n    s=load_state()\n    if s[\"status\"]==\"RUNNING\":\n        s.update(status=\"INTERRUPTED\",classification=\"NETCUP_WORK_FAILED\",\n                 failure_kind=\"SERVICE_RESTART\",completed_unix=int(time.time()))\n        atomic(STATE,s)\n    server=socket.socket(fileno=3)\n    while True:\n        conn,_=server.accept()\n        with conn:\n            conn.settimeout(15)\n            try:\n                _,uid,_=struct.unpack(\"3i\",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))\n                need(uid==1001,\"unauthorized peer\")\n                with conn.makefile(\"rb\") as stream:\n                    raw=stream.readline(4097)\n                need(len(raw)<=4096 and raw.endswith(b\"\\n\"),\"invalid request framing\")\n                result=handle(json.loads(raw))\n            except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:\n                result={\"status\":\"BLOCKED\",\"failure_kind\":type(e).__name__}\n            try:\n                conn.sendall((json.dumps(result,sort_keys=True)+\"\\n\").encode())\n            except OSError:\n                pass\n\nif __name__==\"__main__\":\n    main()\n"
RELAY_CLIENT="#!/usr/bin/env python3\n\"\"\"Fixed local relay client. No compiler, shell, SSH, or privilege invocation.\"\"\"\nimport argparse\nimport base64\nimport hashlib\nimport json\nimport pathlib\nimport socket\nimport sys\n\nSOCKET=\"/run/netcup-test000001-relay.sock\"\nRID=\"FD-FC-PGRH-WORK-0001\"\nPLAN=\"7e5fc928fee50d2079a7eefa7b3065f8c1f5377e\"\nSOURCE=\"f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc\"\n\ndef call(op,**extra):\n    req={\"operation\":op,**extra}\n    if op not in (\"health\",\"smoke\"): req[\"request_id\"]=RID\n    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:\n        s.settimeout(200 if op==\"smoke\" else 30)\n        s.connect(SOCKET)\n        s.sendall((json.dumps(req)+\"\\n\").encode())\n        with s.makefile(\"rb\") as f:\n            raw=f.readline(1024*1024+1)\n    if len(raw)>1024*1024 or not raw.endswith(b\"\\n\"):\n        raise RuntimeError(\"invalid response\")\n    return json.loads(raw)\n\ndef main():\n    p=argparse.ArgumentParser(description=__doc__)\n    p.add_argument(\"operation\",choices=[\"health\",\"smoke\",\"status\",\"submit\",\"retrieve\"])\n    p.add_argument(\"--out\",type=pathlib.Path)\n    a=p.parse_args()\n    if a.operation==\"submit\":\n        r=call(\"submit\",plan_git_blob=PLAN,source_inventory_digest=SOURCE)\n    elif a.operation==\"retrieve\":\n        if a.out is None: raise ValueError(\"--out required\")\n        r=call(\"result\")\n        if r.get(\"request_id\")!=RID or r.get(\"source_inventory_digest\")!=SOURCE or r.get(\"plan_git_blob\")!=PLAN:\n            raise RuntimeError(\"result unavailable or identity mismatch\")\n        data=bytearray()\n        expected=r[\"combined_log_sha256\"]\n        while True:\n            c=call(\"diagnostics\",offset=len(data),limit=65536)\n            if c.get(\"offset\")!=len(data) or c.get(\"combined_log_sha256\")!=expected:\n                raise RuntimeError(\"diagnostic identity mismatch\")\n            raw=base64.b64decode(c[\"base64\"],validate=True)\n            data.extend(raw)\n            if c[\"next_offset\"]!=len(data) or len(data)>32*1024*1024:\n                raise RuntimeError(\"diagnostic range mismatch\")\n            if len(data)==c[\"total_bytes\"]: break\n            if not raw or len(data)>c[\"total_bytes\"]: raise RuntimeError(\"incomplete diagnostic stream\")\n        if hashlib.sha256(data).hexdigest()!=expected:\n            raise RuntimeError(\"diagnostic hash mismatch\")\n        a.out.mkdir(parents=True,exist_ok=False)\n        (a.out/\"result.json\").write_text(json.dumps(r,sort_keys=True,indent=2)+\"\\n\")\n        (a.out/\"combined.log\").write_bytes(data)\n    else:\n        r=call(a.operation)\n    print(json.dumps(r,sort_keys=True))\n    return 1 if r.get(\"status\")==\"BLOCKED\" else 0\n\nif __name__==\"__main__\":\n    try:\n        sys.exit(main())\n    except (OSError,ValueError,KeyError,RuntimeError,TypeError) as e:\n        print(\"NETCUP_RELAY_BLOCKED:\",type(e).__name__,file=sys.stderr)\n        sys.exit(1)\n"
RELAY_SERVICE="[Unit]\nDescription=Fixed Netcup TEST000001 work relay (no finalizer)\nRequires=netcup-test000001-relay.socket\nAfter=netcup-test000001-relay.socket\n\n[Service]\nType=simple\nUser=netcup-spine-worker\nGroup=netcup-spine-worker\nExecStart=/usr/bin/python3 -I /usr/local/libexec/netcup-spine-worker/test000001-relay.py\nEnvironment=HOME=/nonexistent\nUMask=0077\nNoNewPrivileges=yes\nProtectSystem=strict\nProtectHome=yes\nPrivateTmp=yes\nPrivateNetwork=yes\nReadWritePaths=/var/lib/netcup-spine-worker/TEST000001\nKillMode=control-group\nTimeoutStopSec=30\nRestart=on-failure\nRestartSec=5\n"
RELAY_SOCKET="[Unit]\nDescription=Netcup TEST000001 local request socket\n\n[Socket]\nListenStream=/run/netcup-test000001-relay.sock\nSocketUser=ghrunner\nSocketGroup=ghrunner\nSocketMode=0600\nAccept=no\nRemoveOnStop=yes\n\n[Install]\nWantedBy=sockets.target\n"
PLAN_BYTES="{\n  \"schema\": \"netcup-cached-work-plan-v1\",\n  \"enabled\": false,\n  \"status\": \"STAGED_NOT_EXECUTED\",\n  \"request_id\": \"FD-FC-PGRH-WORK-0001\",\n  \"test_id\": \"TEST000001\",\n  \"project\": \"FD-FC-PGRH\",\n  \"source_repository\": \"randogelist/Finite-Dirichlet-Factorization-Closure-of-GRH\",\n  \"source_commit\": \"3fd7ad98eba140d63c76cbb7a351477605deddbb\",\n  \"source_mode\": \"BASE_COMMIT_PLUS_EXACT_OVERLAY\",\n  \"static_preflight_receipt\": \"evidence/infrastructure/NETCUP_PINNED_CACHE_ATTACHMENT_45534510001.json\",\n  \"source_inventory_digest\": \"f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc\",\n  \"source_root\": \"/home/ghrunner/netcup-spines/preflight/FD-FC-PGRH/TEST000001/f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc\",\n  \"source_inventory_sha256\": {\n    \"Audit.lean\": \"0495c8b832808c5b063b709e6bd297a043ab180bce31c31ba2cf3c9ddc3dc714\",\n    \"ConditionalSpine.lean\": \"3ea6e67f09100d161a30c0525ca0403a2fdd23851a6ea6b833607eb380a3b4c5\",\n    \"Statements.lean\": \"79ef7ca776e42abe1f46caee13ea09bd19f1e2d0b1620d8d5d200258f33b47bf\",\n    \"cache-profile.json\": \"27fe408cb6487eeb0acb46d204dc7b8935de2a55e8775f4c2b81f976a754d5c9\",\n    \"lean-toolchain\": \"3aac669c7a910ec2389f4e4f921b605adf6ebf2d1e0c9b9cd0be4d33f3f5db71\",\n    \"upstream-lake-manifest.json\": \"fee57ee9ed399d0a638ca955e5ad40a37a36eeb9b6dfd9f5964114fa7bbe4774\"\n  },\n  \"toolchain\": \"leanprover/lean4:v4.33.1\",\n  \"toolchain_root\": \"/home/ghrunner/.elan/toolchains/leanprover--lean4---v4.33.1\",\n  \"lean_executable_sha256\": \"e8baaa71855a616dc351028f3ad2200051b0671f423a1696a100e809302d5550\",\n  \"packages_root\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages\",\n  \"packages\": [\n    {\n      \"name\": \"mathlib\",\n      \"revision\": \"0df444a360eaa60ab8c11dca51a86af692955474\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/mathlib/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 8322\n    },\n    {\n      \"name\": \"plausible\",\n      \"revision\": \"b7eb3304aeae834b12dda98993a37f6a41f6f0bb\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/plausible/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 13\n    },\n    {\n      \"name\": \"LeanSearchClient\",\n      \"revision\": \"5f4d51b81cbd3f6b32b156bfad9056621a040404\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/LeanSearchClient/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 4\n    },\n    {\n      \"name\": \"importGraph\",\n      \"revision\": \"16f02aa7642864af59f1ff0e384a015994db9118\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/importGraph/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 10\n    },\n    {\n      \"name\": \"proofwidgets\",\n      \"revision\": \"4be2e3d5087eeb272cf5a8853b8f9dd025ef5957\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/proofwidgets/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 13\n    },\n    {\n      \"name\": \"aesop\",\n      \"revision\": \"3448c0bcc5ce01b2d1546e483ec3620e32df3d0e\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/aesop/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 132\n    },\n    {\n      \"name\": \"Qq\",\n      \"revision\": \"92c15be17b7caf78c2ad767ec40f89052d908d81\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/Qq/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 14\n    },\n    {\n      \"name\": \"batteries\",\n      \"revision\": \"4488d40d070b9700d4d5a6aa342f0d40c31b2a2d\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/batteries/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 192\n    },\n    {\n      \"name\": \"Cli\",\n      \"revision\": \"6130a47896ce867c6a4a55373441e59e565bad0f\",\n      \"build_path\": \"/home/ghrunner/.cache/rh-published-rightzf-premise-free/riemann-hypothesis/.lake/packages/Cli/.lake/build/lib/lean\",\n      \"minimum_olean_count\": 0\n    }\n  ],\n  \"modules\": [\n    \"Statements\",\n    \"ConditionalSpine\",\n    \"Audit\"\n  ],\n  \"isolation\": {\n    \"required\": true,\n    \"kind\": \"rootless_bubblewrap_or_reviewed_equivalent\",\n    \"network\": \"NONE\",\n    \"dependency_mounts\": \"READ_ONLY\",\n    \"runner_credentials\": \"NOT_MOUNTED\",\n    \"receipt_signing_key\": \"NOT_MOUNTED\",\n    \"fresh_output\": true,\n    \"availability\": \"NOT_VERIFIED\"\n  },\n  \"forbidden\": [\n    \"lake update\",\n    \"lake build\",\n    \"lake exe cache get\",\n    \"upstream provider build\",\n    \"Main import\",\n    \"GitHub job Lean invocation\"\n  ],\n  \"provider_pin\": \"911540d4d2909ed1a99291b609a07e242167a61a\",\n  \"provider_adoption\": \"PENDING\",\n  \"explicit_execution_authorization\": \"PENDING\",\n  \"classification_ceiling\": \"NETCUP_WORK_PASS\",\n  \"finalize\": false,\n  \"publish\": false\n}\n"
WORKER_BYTES="#!/usr/bin/env python3\n\"\"\"Fixed Netcup-only three-module work candidate. Not installed or activated.\nRequires a separately provisioned worker identity and root-owned activation.\nNever invoke this from GitHub Actions. No Lake, no network, no finalizer.\n\"\"\"\nimport argparse\nimport hashlib\nimport json\nimport os\nimport pathlib\nimport re\nimport socket\nimport stat\nimport subprocess\nimport sys\nimport tempfile\nimport time\n\nHOST = \"v2202607376101477840\"\nPLAN_BLOB = \"7e5fc928fee50d2079a7eefa7b3065f8c1f5377e\"\nSOURCE_DIGEST = \"f27b373a592da10bfe296396c1341138a9d6f81a1ad9fb7390a0802d0d6e10cc\"\nCONFIG = pathlib.Path(\"/etc/netcup-spine-worker/TEST000001.json\")\nATTESTATION = pathlib.Path(\"/etc/netcup-spine-worker/TEST000001-cache.json\")\nPROFILE = pathlib.Path(\"/srv/netcup-spine-worker/TEST000001\")\nPLAN = pathlib.Path(\"/etc/netcup-spine-worker/TEST000001-plan.json\")\nOUTROOT = pathlib.Path(\"/var/lib/netcup-spine-worker/TEST000001\")\nMODULES = (\"Statements\", \"ConditionalSpine\", \"Audit\")\nHEX40 = re.compile(r\"[0-9a-f]{40}\\Z\")\nHEX64 = re.compile(r\"[0-9a-f]{64}\\Z\")\nSTANDARD_PIN = \"911540d4d2909ed1a99291b609a07e242167a61a\"\n\ndef need(value, msg):\n    if not value:\n        raise RuntimeError(msg)\n\ndef digest(p):\n    h = hashlib.sha256()\n    with p.open(\"rb\") as f:\n        for block in iter(lambda:f.read(1024*1024),b\"\"):\n            h.update(block)\n    return h.hexdigest()\n\ndef blob(p):\n    b = p.read_bytes()\n    return hashlib.sha1(b\"blob \"+str(len(b)).encode()+b\"\\0\"+b).hexdigest()\n\ndef trusted_config(smoke=False):\n    for p in (CONFIG, CONFIG.parent):\n        st = p.lstat()\n        need(st.st_uid == 0 and not (st.st_mode & 0o022) and not p.is_symlink(),\n             \"activation must be controlled by the server administrator\")\n    need(CONFIG.is_file(), \"activation must be a regular file\")\n    a = json.loads(CONFIG.read_text())\n    need(a.get(\"schema\") == \"netcup-cached-work-activation-v1\", \"activation schema mismatch\")\n    need(smoke or a.get(\"enabled\") is True, \"activation disabled\")\n    need(type(a.get(\"worker_uid\")) is int and a[\"worker_uid\"] == os.getuid() and os.getuid() != 0,\n         \"wrong dedicated worker identity\")\n    need(a.get(\"worker_account\") == \"netcup-spine-worker\",\n         \"dedicated worker account not approved\")\n    import pwd\n    need(pwd.getpwuid(os.getuid()).pw_name == \"netcup-spine-worker\", \"wrong worker account\")\n    need(a.get(\"plan_git_blob\") == PLAN_BLOB and a.get(\"source_inventory_digest\") == SOURCE_DIGEST,\n         \"authorization does not match the exact candidate\")\n    if smoke:\n        return a\n    pc = a.get(\"adopted_provider_commit\", \"\")\n    need(isinstance(pc,str) and HEX40.fullmatch(pc) and pc != STANDARD_PIN and\n         a.get(\"downstream_provider_commit\") == pc and a.get(\"provider_sync_reviewed\") is True,\n         \"reviewed exact provider adoption/sync required\")\n    need(a.get(\"isolation_reviewed\") is True and a.get(\"work_request_authorized\") is True,\n         \"worker or request not authorized\")\n    return a\n\ndef root_controlled_file(path):\n    for p in (path,path.parent):\n        st=p.lstat()\n        need(st.st_uid==0 and not (st.st_mode & 0o022) and not p.is_symlink(),\n             \"not root-controlled: \"+str(p))\n    need(path.is_file(),\"missing file: \"+str(path))\n\ndef read_only(path):\n    return bool(os.statvfs(path).f_flag & os.ST_RDONLY)\n\ndef get_mapped_libs(plan):\n    root_controlled_file(ATTESTATION)\n    a=json.loads(ATTESTATION.read_text())\n    need(a.get(\"schema\")==\"netcup-worker-cache-attestation-v1\" and\n         a.get(\"plan_git_blob\")==PLAN_BLOB and a.get(\"source_inventory_digest\")==SOURCE_DIGEST,\n         \"cache preflight identity mismatch\")\n    need(a.get(\"package_revisions\")=={p[\"name\"]:p[\"revision\"] for p in plan[\"packages\"]},\n         \"cache revision attestation mismatch\")\n    need(a.get(\"dependency_content_full_audit\") is False,\"unexpected attestation level\")\n    libs=[]\n    for p in plan[\"packages\"]:\n        name=p[\"name\"]\n        need(re.fullmatch(r\"[A-Za-z0-9_]+\",name),\"bad package name\")\n        if p[\"minimum_olean_count\"]:\n            lib=PROFILE/\"deps\"/name\n            need(lib.is_dir() and read_only(lib),\"dependency mount not read-only: \"+name)\n            need(sum(1 for _ in lib.rglob(\"*.olean\"))>=p[\"minimum_olean_count\"],\n                 \"missing dependency objects: \"+name)\n            libs.append((name,lib))\n    need((PROFILE/\"deps/mathlib/Mathlib.olean\").is_file(),\"missing Mathlib root\")\n    return libs\n\ndef smoke_test(cmd, libs, job):\n    inside = \"\"\"import json,os,pathlib,sys\nmounts=['/toolchain','/src']+sys.argv[1:]\np=pathlib.Path('/out/synthetic.txt')\np.write_text('synthetic-only')\nprint(json.dumps({'read_only':{m:bool(os.statvfs(m).f_flag & os.ST_RDONLY) for m in mounts},'writable_output':p.read_text()=='synthetic-only','network_namespace':os.readlink('/proc/self/ns/net'),'runner_home_visible':pathlib.Path('/home/ghrunner').exists(),'root_home_visible':pathlib.Path('/root').exists(),'activation_visible':pathlib.Path('/etc/netcup-spine-worker/TEST000001.json').exists(),'mathlib_root_present':pathlib.Path('/deps/mathlib/Mathlib.olean').is_file(),'source_present':pathlib.Path('/src/Statements.lean').is_file()}))\n\"\"\"\n    p=subprocess.run(cmd+[\"/usr/bin/python3\",\"-I\",\"-c\",inside]+[\"/deps/\"+n for n,_ in libs],\n        capture_output=True,text=True,timeout=90,\n        env={\"PATH\":\"/usr/bin:/bin\",\"HOME\":\"/nonexistent\"})\n    need(p.returncode==0,\"sandbox synthetic probe failed: \"+p.stderr[:2000])\n    d=json.loads(p.stdout)\n    good=(all(d[\"read_only\"].values()) and d[\"writable_output\"]\n          and d[\"network_namespace\"]!=os.readlink(\"/proc/self/ns/net\")\n          and not d[\"runner_home_visible\"] and not d[\"root_home_visible\"]\n          and not d[\"activation_visible\"] and d[\"mathlib_root_present\"] and d[\"source_present\"])\n    need(good,\"sandbox checks failed\")\n    receipt={\"schema\":\"netcup-worker-smoke-v1\",\"status\":\"NETCUP_DEDICATED_WORKER_SMOKE_PASS\",\n             \"worker_uid\":os.getuid(),\"plan_git_blob\":PLAN_BLOB,\"source_inventory_digest\":SOURCE_DIGEST,\n             \"checks\":d,\"lean_execution\":\"NONE\",\"proof_evidence_promotion\":\"NONE\"}\n    (job/\"smoke.json\").write_text(json.dumps(receipt,sort_keys=True,indent=2)+\"\\n\")\n    print(json.dumps(receipt,sort_keys=True))\n    return 0\n\ndef main():\n    parser=argparse.ArgumentParser(description=__doc__)\n    parser.add_argument(\"--smoke-only\",action=\"store_true\")\n    args=parser.parse_args()\n    need(socket.gethostname() == HOST,\"wrong host\")\n    need(not os.environ.get(\"GITHUB_ACTIONS\") and not os.environ.get(\"RUNNER_TRACKING_ID\"),\n         \"worker must not run inside GitHub Actions\")\n    a=trusted_config(args.smoke_only)\n    root_controlled_file(PLAN)\n    need(blob(PLAN)==PLAN_BLOB,\"plan Git blob mismatch\")\n    plan=json.loads(PLAN.read_text())\n    need(plan[\"source_inventory_digest\"]==SOURCE_DIGEST and tuple(plan[\"modules\"])==MODULES,\n         \"plan mismatch\")\n    source=PROFILE/\"source\"\n    need(source.lstat().st_uid==0 and not (source.stat().st_mode & 0o022),\"untrusted source snapshot\")\n    inventory=plan[\"source_inventory_sha256\"]\n    need(source.is_dir() and not source.is_symlink(),\"missing staged source\")\n    need(set(p.name for p in source.iterdir())==set(inventory),\"unexpected source files\")\n    need(all((source/n).is_file() and not (source/n).is_symlink() and digest(source/n)==h\n             for n,h in inventory.items()),\"staged source inventory mismatch\")\n    computed=hashlib.sha256((json.dumps(inventory,sort_keys=True,separators=(\",\",\":\"))+\"\\n\").encode()).hexdigest()\n    need(computed==SOURCE_DIGEST,\"source inventory digest mismatch\")\n    need(blob(source/\"Statements.lean\")==\"1cd1bce93344065936b2b392b23306254e0785ef\",\"pinned Statements changed\")\n    tc=PROFILE/\"toolchain\"\n    need(read_only(tc),\"toolchain mount not read-only\")\n    need(digest(tc/\"bin/lean\")==plan[\"lean_executable_sha256\"],\"Lean executable mismatch\")\n    libs=get_mapped_libs(plan)\n    # The sandbox cannot see runner home, Git credentials or receipt signing keys.\n    # No writable shared dependency mounts. Never fall back if namespaces fail.\n    bwrap=pathlib.Path(\"/usr/bin/bwrap\")\n    st=bwrap.stat()\n    need(st.st_uid==0 and not (st.st_mode & 0o022) and bwrap.is_file(),\"trusted bubblewrap unavailable\")\n    need(OUTROOT.is_dir() and not OUTROOT.is_symlink(),\"worker output root missing\")\n    job=pathlib.Path(tempfile.mkdtemp(prefix=\"work-\",dir=OUTROOT))\n    os.chmod(job,0o700)\n    out=job/\"lib\"\n    out.mkdir()\n    cmd=[str(bwrap),\"--unshare-all\",\"--cap-drop\",\"ALL\",\"--die-with-parent\",\"--new-session\",\"--clearenv\",\n         \"--proc\",\"/proc\",\"--dev\",\"/dev\",\"--tmpfs\",\"/tmp\",\n         \"--dir\",\"/deps\",\"--ro-bind\",str(tc),\"/toolchain\",\n         \"--ro-bind\",str(source),\"/src\",\"--bind\",str(out),\"/out\",\n         \"--chdir\",\"/src\",\"--setenv\",\"HOME\",\"/tmp\",\"--setenv\",\"PATH\",\"/toolchain/bin:/usr/bin:/bin\",\n         \"--setenv\",\"LEAN_PATH\",\":\".join([\"/out\"]+[\"/deps/\"+n for n,_ in libs])]\n    for name in (\"/usr\",\"/bin\",\"/lib\",\"/lib64\",\"/etc/ld.so.cache\"):\n        p=pathlib.Path(name)\n        if p.is_symlink():\n            cmd += [\"--symlink\",os.readlink(p),name]\n        elif p.exists():\n            cmd += [\"--ro-bind\",name,name]\n    for name,lib in libs:\n        cmd += [\"--ro-bind\",str(lib),\"/deps/\"+name]\n    if args.smoke_only:\n        return smoke_test(cmd,libs,job)\n    logs=job/\"combined.log\"\n    records=[]\n    started=time.monotonic()\n    status=\"FAILED\"\n    try:\n        with logs.open(\"wb\") as log:\n            for module in MODULES:\n                argv=[\"/toolchain/bin/lean\",\"--root=/src\",\"-DwarningAsError=true\",\n                      \"-o\",\"/out/\"+module+\".olean\",\"-i\",\"/out/\"+module+\".ilean\",\n                      \"/src/\"+module+\".lean\"]\n                log.write((\"\\n===== \"+module+\" =====\\n\").encode());log.flush()\n                t=time.monotonic()\n                result=subprocess.run(cmd+argv,stdout=log,stderr=subprocess.STDOUT,timeout=600,\n                                      env={\"PATH\":\"/usr/bin:/bin\",\"HOME\":\"/nonexistent\"})\n                records.append({\"module\":module,\"argv\":argv,\"returncode\":result.returncode,\n                                \"elapsed_seconds\":round(time.monotonic()-t,3)})\n                if result.returncode != 0:\n                    break\n            if len(records)==3 and all(r[\"returncode\"]==0 for r in records):\n                need(all((out/(m+s)).is_file() for m in MODULES for s in (\".olean\",\".ilean\")),\n                     \"compiler output missing\")\n                status=\"PASS\"\n    except (OSError,RuntimeError,subprocess.SubprocessError) as e:\n        with logs.open(\"ab\") as log:\n            log.write((\"\\nWORKER_FAILURE: \"+type(e).__name__+\"\\n\").encode())\n    receipt={\"schema\":\"netcup-cached-work-result-v1\",\"request_id\":plan[\"request_id\"],\n             \"status\":status,\"classification\":\"NETCUP_WORK_PASS\" if status==\"PASS\" else \"NETCUP_WORK_FAILED\",\n             \"hostname\":HOST,\"source_mode\":plan[\"source_mode\"],\"source_commit\":plan[\"source_commit\"],\n             \"source_inventory_digest\":SOURCE_DIGEST,\"plan_git_blob\":PLAN_BLOB,\n             \"toolchain\":plan[\"toolchain\"],\"lean_executable_sha256\":plan[\"lean_executable_sha256\"],\n             \"dependency_package_revisions\":plan[\"packages\"],\n             \"compiler_commands\":records,\"combined_log_sha256\":digest(logs),\n             \"binary_inventory\":{p.name:digest(p) for p in sorted(out.iterdir()) if p.is_file() and not p.is_symlink()},\n             \"elapsed_seconds\":round(time.monotonic()-started,3),\n             \"dependency_content_full_audit\":False,\"audit_log_reviewed\":False,\n             \"upstream_witness_admitted\":False,\"finalized\":False,\"published\":False}\n    (job/\"result.json\").write_text(json.dumps(receipt,sort_keys=True,indent=2)+\"\\n\")\n    print(json.dumps({\"status\":status,\"result_path\":str(job/\"result.json\"),\n                      \"classification\":receipt[\"classification\"]},sort_keys=True))\n    return 0 if status==\"PASS\" else 1\n\nif __name__==\"__main__\":\n    try:\n        sys.exit(main())\n    except (OSError,RuntimeError,ValueError,KeyError,subprocess.SubprocessError) as e:\n        print(\"CACHED_WORK_BLOCKED:\",type(e).__name__,str(e),file=sys.stderr)\n        sys.exit(1)\n"

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def run(args,timeout=120,**kw):
    return subprocess.run(args,check=True,timeout=timeout,**kw)

def hashfile(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""): h.update(block)
    return h.hexdigest()

def root_dir(p,mode=0o755):
    if not p.exists(): p.mkdir(mode=mode)
    s=p.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022,
         "unsafe root-controlled directory: "+str(p))

def root_file(p,data,mode=0o644):
    if p.exists() or p.is_symlink():
        s=p.lstat()
        need(stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022
             and p.read_bytes()==data,"existing file differs; manual review: "+str(p))
        return
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,"wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())

def exact_source_path(p):
    need(p.is_absolute() and p.resolve(strict=True)==p,"source path has symlink/alias: "+str(p))
    return p

def ensure_ro_bind(source,dest):
    exact_source_path(source)
    need(source.is_dir(),"source directory missing")
    # On rerun after reboot, empty root-owned mountpoints remain. Never
    # overlay an existing unrelated directory or remount an unknown target.
    if os.path.ismount(dest) or subprocess.run(["findmnt","-rn","--mountpoint",str(dest)],
          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
        a,b=source.stat(),dest.stat()
        need((a.st_dev,a.st_ino)==(b.st_dev,b.st_ino),"existing mount is not the pinned source")
        need(os.statvfs(dest).f_flag & os.ST_RDONLY,"existing mount is writable; manual review")
        return
    root_dir(dest)
    need(not any(dest.iterdir()),"nonempty mountpoint")
    run(["mount","--bind",str(source),str(dest)])
    try:
        run(["mount","--make-private",str(dest)])
        run(["mount","-o","remount,bind,ro,nosuid,nodev",str(dest)])
        need(os.statvfs(dest).f_flag & os.ST_RDONLY,"read-only mount not established")
    except Exception:
        # Undo only the mount created by this invocation.
        subprocess.run(["umount",str(dest)],check=False,timeout=30)
        raise

def read_git_as_runner(path):
    return run(["runuser","-u","ghrunner","--","/usr/bin/env","-i",
      "PATH=/usr/bin:/bin","HOME=/nonexistent","GIT_CONFIG_GLOBAL=/dev/null",
      "GIT_CONFIG_NOSYSTEM=1","GIT_OPTIONAL_LOCKS=0","GIT_NO_LAZY_FETCH=1",
      "/usr/bin/git","-C",str(path),"rev-parse","--verify","HEAD"],
      capture_output=True,text=True,timeout=30).stdout.strip()

def account():
    try: a=pwd.getpwnam(ACCOUNT)
    except KeyError:
        nologin=next((p for p in ("/usr/sbin/nologin","/sbin/nologin") if pathlib.Path(p).is_file()),None)
        need(nologin,"no nologin executable")
        run(["useradd","--system","--no-create-home","--user-group","--home-dir","/nonexistent","--shell",nologin,ACCOUNT])
        a=pwd.getpwnam(ACCOUNT)
    need(a.pw_uid not in (0,1001) and pathlib.Path(a.pw_shell).name=="nologin",
         "existing worker account is not restricted")
    groups=set(os.getgrouplist(ACCOUNT,a.pw_gid))
    need(groups=={a.pw_gid} and grp.getgrgid(a.pw_gid).gr_name==ACCOUNT,"worker has unexpected group memberships")
    return a

def obj_bytes(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--install-bwrap",action="store_true")
    p.add_argument("--install-relay",action="store_true")
    a=p.parse_args()
    need(os.geteuid()==0 and socket.gethostname()==HOST,"run on authorized Netcup as root")
    need(not os.environ.get("GITHUB_ACTIONS") and not os.environ.get("RUNNER_TRACKING_ID"),
         "administrator console only")
    os.environ["PATH"]="/usr/sbin:/usr/bin:/sbin:/bin"
    os.umask(0o022)
    raw=PLAN_BYTES.encode("utf-8")
    need(hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==PLAN_BLOB,"embedded plan hash mismatch")
    plan=json.loads(raw)
    need(plan["enabled"] is False and plan["status"]=="STAGED_NOT_EXECUTED","plan must remain inactive")
    config=CONF/"TEST000001.json"
    if config.exists() or config.is_symlink():
        s=config.lstat()
        need(stat.S_ISREG(s.st_mode) and s.st_uid==0 and not s.st_mode&0o022,
             "unsafe existing activation")
        need(json.loads(config.read_text()).get("enabled") is False,"worker already active; stop for review")
    # First revalidate all source bytes and package revisions before host mutations.
    source=exact_source_path(pathlib.Path(plan["source_root"]))
    tc=exact_source_path(pathlib.Path(plan["toolchain_root"]))
    pkgroot=exact_source_path(pathlib.Path(plan["packages_root"]))
    inventory=plan["source_inventory_sha256"]
    need(set(p.name for p in source.iterdir())==set(inventory),"staged source inventory changed")
    source_data={}
    for n,h in inventory.items():
        need(pathlib.PurePath(n).name==n,"bad filename")
        f=source/n
        need(f.is_file() and not f.is_symlink(),"unsafe source member")
        data=f.read_bytes()
        need(hashlib.sha256(data).hexdigest()==h,"source hash mismatch: "+n)
        source_data[n]=data
    need(hashfile(tc/"bin/lean")==plan["lean_executable_sha256"],"Lean binary hash mismatch")
    revisions={}
    libs={}
    for pkg in plan["packages"]:
        name=pkg["name"]
        need(re.fullmatch(r"[A-Za-z0-9_]+",name),"bad package name")
        need(read_git_as_runner(pkgroot/name)==pkg["revision"],"dependency revision mismatch: "+name)
        revisions[name]=pkg["revision"]
        if pkg["minimum_olean_count"]:
            lib=exact_source_path(pathlib.Path(pkg["build_path"]))
            need(lib==pkgroot/name/".lake/build/lib/lean","dependency root mismatch")
            need(sum(1 for _ in lib.rglob("*.olean"))>=pkg["minimum_olean_count"],"missing dependency objects")
            libs[name]=lib
    bwrap=pathlib.Path("/usr/bin/bwrap")
    if not bwrap.is_file():
        need(a.install_bwrap,"bwrap absent; run again with --install-bwrap after reviewing OS")
        osrelease=pathlib.Path("/etc/os-release").read_text()
        need(re.search(r'^ID="?((?:debian)|(?:ubuntu))"?$',osrelease,re.MULTILINE),
             "automatic package install supported only on Debian/Ubuntu")
        run(["apt-get","update"],timeout=600)
        run(["apt-get","install","-y","--no-install-recommends","bubblewrap"],timeout=600)
    need(bwrap.is_file() and bwrap.stat().st_uid==0 and not bwrap.stat().st_mode&0o022,
         "trusted distribution bubblewrap unavailable")
    user=account()
    for d in (PROFILE.parent,PROFILE,PROFILE/"source",PROFILE/"deps",CONF,
              OUT.parent,LIBEXEC.parent,LIBEXEC):
        root_dir(d)
    if not OUT.exists():
        OUT.mkdir(mode=0o700)
        os.chown(OUT,user.pw_uid,user.pw_gid)
    s=OUT.lstat()
    need(stat.S_ISDIR(s.st_mode) and s.st_uid==user.pw_uid and s.st_gid==user.pw_gid
         and stat.S_IMODE(s.st_mode)==0o700,"unsafe worker output root")
    # Six small root-owned source files, no copy of the compiled cache.
    for n,data in source_data.items():
        root_file(PROFILE/"source"/n,data,0o444)
    need(set(p.name for p in (PROFILE/"source").iterdir())==set(inventory),"snapshot inventory mismatch")
    ensure_ro_bind(tc,PROFILE/"toolchain")
    for name,lib in libs.items():
        ensure_ro_bind(lib,PROFILE/"deps"/name)
    root_file(CONF/"TEST000001-plan.json",raw)
    root_file(CONF/"TEST000001-cache.json",obj_bytes({
        "schema":"netcup-worker-cache-attestation-v1",
        "plan_git_blob":PLAN_BLOB,"source_inventory_digest":plan["source_inventory_digest"],
        "package_revisions":revisions,"dependency_content_full_audit":False}))
    root_file(config,obj_bytes({
        "schema":"netcup-cached-work-activation-v1","enabled":False,
        "worker_account":ACCOUNT,"worker_uid":user.pw_uid,"plan_git_blob":PLAN_BLOB,
        "source_inventory_digest":plan["source_inventory_digest"],
        "adopted_provider_commit":None,"downstream_provider_commit":None,
        "provider_sync_reviewed":False,"isolation_reviewed":False,"work_request_authorized":False}))
    executable=LIBEXEC/"cached-test000001-worker.py"
    root_file(executable,WORKER_BYTES.encode("utf-8"),0o755)
    # This invokes only the synthetic smoke branch, as the dedicated account.
    # The installed activation is disabled, including for accidental normal runs.
    probe=run(["runuser","-u",ACCOUNT,"--","/usr/bin/env","-i","PATH=/usr/bin:/bin",
       "HOME=/nonexistent","/usr/bin/python3","-I",str(executable),"--smoke-only"],
       capture_output=True,text=True,timeout=180)
    receipt=json.loads(probe.stdout)
    need(receipt["status"]=="NETCUP_DEDICATED_WORKER_SMOKE_PASS" and
         receipt["worker_uid"]==user.pw_uid and receipt["lean_execution"]=="NONE",
         "synthetic smoke receipt mismatch")
    print(json.dumps(receipt,sort_keys=True,indent=2))
    if a.install_relay:
        need(pwd.getpwnam("ghrunner").pw_uid==1001,"runner UID mismatch")
        root_dir(pathlib.Path("/etc/systemd/system"))
        root_file(LIBEXEC/"test000001-relay.py",RELAY_BROKER.encode("utf-8"),0o755)
        client_path=LIBEXEC/"test000001-relay-client.py"
        root_file(client_path,RELAY_CLIENT.encode("utf-8"),0o755)
        root_file(pathlib.Path("/etc/systemd/system/netcup-test000001-relay.service"),RELAY_SERVICE.encode("utf-8"))
        root_file(pathlib.Path("/etc/systemd/system/netcup-test000001-relay.socket"),RELAY_SOCKET.encode("utf-8"))
        run(["systemctl","daemon-reload"])
        run(["systemctl","enable","--now","netcup-test000001-relay.socket"])
        for op in ("health","smoke"):
            response=run(["runuser","-u","ghrunner","--","/usr/bin/env","-i","PATH=/usr/bin:/bin",
                "HOME=/nonexistent","/usr/bin/python3","-I",str(client_path),op],
                capture_output=True,text=True,timeout=240)
            value=json.loads(response.stdout)
            if op=="health":
                need(value.get("status")=="OK" and value.get("activation_enabled") is False,
                     "relay not inactive and healthy")
            else:
                need(value.get("status")=="NETCUP_DEDICATED_WORKER_SMOKE_PASS" and
                     value.get("lean_execution")=="NONE","service smoke failed")
            print(json.dumps(value,sort_keys=True))
        print("NETCUP_FIXED_RELAY_PROVISIONED_INACTIVE")
    print("NETCUP_WORKER_PROVISIONED_INACTIVE")
    print("LEAN_EXECUTION=NONE")
    print("MOUNTS_ARE_SESSION_PERSISTENT_ONLY; RERUN BOOTSTRAP AFTER REBOOT")

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,RuntimeError,subprocess.SubprocessError,KeyError) as e:
        print("NETCUP_ADMIN_BOOTSTRAP_BLOCKED:",type(e).__name__,str(e),file=sys.stderr)
        print("Activation remains disabled. Review any completed provisioning before retry.",file=sys.stderr)
        sys.exit(1)

#!/usr/bin/env python3
"""Independent Netcup host service manager. Cron only; never submits work."""
import fcntl, hashlib, json, os, pathlib, socket, stat, subprocess, time
HOST="v2202607376101477840"
UID=1001
LANE=pathlib.Path("/home/ghrunner/netcup-spines/cached-mode/TEST000001-authorized-v1")
WORKER=LANE/"rootless-cached-work-authorized-v1.py"
WORKER_BLOB="466a481f1dd07785bdaf7fef422c077f5750fe7a"
AUTH_BLOB="46cdfc89aaed9f0546be262e2ec0fb21992e3345"
PLAN_BLOB="7e5fc928fee50d2079a7eefa7b3065f8c1f5377e"
PROVIDER="907982e75e97f285a5461cba0ed2511122698be6"
SYNC="9157e5ed0146b2fde57c61c5d6c4813791cef047"
ENV={"PATH":"/usr/bin:/bin","HOME":"/home/ghrunner","LC_ALL":"C"}

def need(ok,reason):
    if not ok: raise RuntimeError(reason)
def chain():
    p=os.getppid()
    result=[]
    for _ in range(24):
        if p<=0: break
        d=pathlib.Path("/proc")/str(p)
        try:
            comm=(d/"comm").read_text().strip()
            line=(d/"stat").read_text()
            parent=int(line[line.rfind(")")+2:].split()[1])
        except (OSError,ValueError,IndexError): break
        result.append({"pid":p,"comm":comm})
        if p==1: break
        p=parent
    return result
def blob(p):
    s=p.lstat()
    need(stat.S_ISREG(s.st_mode) and s.st_uid==UID and not s.st_mode&0o222 and s.st_size<=2*1024*1024,
         "fixed release file invalid")
    x=p.read_bytes()
    return hashlib.sha1(b"blob "+str(len(x)).encode()+b"\0"+x).hexdigest()
def health():
    sock=LANE/"relay.sock"
    if not sock.exists(): return None
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
        s.settimeout(3)
        try:
            s.connect(str(sock))
            s.sendall(b'{"operation":"health"}\n')
            with s.makefile("rb") as f: raw=f.readline(1048577)
        except ConnectionRefusedError: return None
    need(len(raw)<=1048576 and raw.endswith(b"\n"),"bad health frame")
    h=json.loads(raw)
    need(h.get("status")=="OK" and h.get("service")=="NETCUP_ROOTLESS_CACHED_WORK_AUTHORIZED_V1"
         and h.get("worker_git_blob")==WORKER_BLOB and h.get("provider_commit")==PROVIDER
         and h.get("downstream_sync_commit")==SYNC and h.get("compiler_enabled") is True
         and any(x.get("comm","").lower() in ("cron","crond") for x in h.get("host_manager_ancestry") or []),
         "unexpected service identity")
    return h
def main():
    need(socket.gethostname()==HOST and os.getuid()==UID,"wrong host/account")
    need(not os.getenv("GITHUB_ACTIONS") and not os.getenv("RUNNER_TRACKING_ID"),"not an Actions launcher")
    ancestry=chain()
    need(any(x["comm"].lower() in ("cron","crond") for x in ancestry),"cron ancestry required")
    st=LANE.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_uid==UID and not st.st_mode&0o077,"unsafe lane")
    need(blob(WORKER)==WORKER_BLOB and blob(LANE/"authorization.json")==AUTH_BLOB and blob(LANE/"plan.json")==PLAN_BLOB,"release bytes mismatch")
    a=json.loads((LANE/"authorization.json").read_text())
    need(a["explicit_compile_authorized"] is True and a["provider_commit"]==PROVIDER and a["downstream_sync_commit"]==SYNC and a["worker_git_blob"]==WORKER_BLOB,"authorization mismatch")
    fd=os.open(LANE/"manager.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try: fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError: return
    try: h=health()
    except TimeoutError: return
    if h is not None: return
    with (LANE/"service.log").open("ab") as f:
        proc=subprocess.Popen(["/usr/bin/python3","-I",str(WORKER),"serve"],env=ENV,
              stdin=subprocess.DEVNULL,stdout=f,stderr=f,close_fds=True,start_new_session=True)
    for _ in range(90):
        if proc.poll() is not None: raise RuntimeError("worker exited during startup")
        try: h=health()
        except (ConnectionRefusedError,TimeoutError): h=None
        if h is not None: break
        time.sleep(0.5)
    need(h is not None and h.get("pid")==proc.pid,"host-managed startup not established")
    record={"schema":"netcup-host-manager-launch-v1","host":HOST,"manager_pid":os.getpid(),
            "service_pid":proc.pid,"manager_ancestry":ancestry,"health":h,
            "worker_git_blob":WORKER_BLOB,"authorization_git_blob":AUTH_BLOB,"provider_commit":PROVIDER,
            "downstream_sync_commit":SYNC,"request_submitted":False,"lean_execution":"NONE",
            "started_unix":int(time.time()),"github_job_launcher":False}
    tmp=LANE/("launch-receipt-"+str(os.getpid())+".tmp")
    with tmp.open("x") as f:
        json.dump(record,f,sort_keys=True,indent=2); f.write("\n"); f.flush(); os.fsync(f.fileno())
    os.replace(tmp,LANE/"launch-receipt.json")
    print(json.dumps(record,sort_keys=True),flush=True)
if __name__=="__main__": main()

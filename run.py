"""Single operator, loopback only."""
import argparse, json, os, secrets, threading, time
import httpx, uvicorn

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["kind","replay"])
    args = parser.parse_args()
    os.environ.update(MODE=args.mode,AGENT_TOKEN=secrets.token_urlsafe(32))
    import agent
    server = uvicorn.Server(uvicorn.Config(agent.app, host="127.0.0.1",port=0,log_level="error"))
    thread = threading.Thread(target=server.run,daemon=True)
    thread.start()
    while not server.started:
        if not thread.is_alive():
            raise SystemExit("Cannot start API")
        time.sleep(.1)
    with httpx.Client(base_url=f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}",trust_env=False,timeout=360,
                      headers={"Authorization":"Bearer "+agent.token}) as c:
        def post(path,**params):
            return c.post(path,params=params).raise_for_status().json()
        print("Monitoring",args.mode,"• Ctrl+C stops the agent",flush=True)
        try:
            while True:
                r = post("/investigate")
                if "id" in r:
                    print(json.dumps(r,indent=2))
                    path = "/incidents/"+r["id"]
                    if r["status"] == "pending":
                        print("memory restores 512Mi on 1.0.9. rollback restores 1.0.8 and 512Mi.")
                        choice = input(f"Type {args.mode}-memory, {args.mode}-rollback or {args.mode}-reject. Enter leaves pending. ").strip()
                        if choice in [args.mode+"-"+a for a in r["actions"]+["reject"]]:
                            r = post(path+"/decision",action=choice.split("-")[1],confirm=choice)
                            print(r["status"],r.get("verification",""))
                    grade = input("Was the diagnosis correct? [y/n/Enter to skip] ")
                    if grade in ("y","n"):
                        post(path+"/review",correct=grade=="y")
                    print("Report:",agent.reports/(r["id"]+".json"))
                    print(c.get("/metrics").json())
                    break
                time.sleep(5)
        finally:
            server.should_exit=True
            thread.join(3)

if __name__ == "__main__":
    main()

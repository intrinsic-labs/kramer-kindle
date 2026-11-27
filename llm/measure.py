"""Times llama-server on the Kindle: load, reading a prompt, writing, and writing again from the cache.
Run inside the Alpine image: python3 measure.py abcfr (letters pick the runs below)."""
import json, subprocess, sys, time, urllib.request

BIN, PORT = "/mnt/us/klinux/bin/llama-server", 8399
PROMPT = ("The lighthouse keeper had not spoken to anyone in eleven years, and when the boat finally came "
          "he stood at the top of the stairs with the lamp behind him, watching it turn in the grey water. "
          "It was not the supply boat. It was smaller, and the man at the oars")

def mem():
    out = {}
    for line in open("/proc/meminfo"):
        k, _, v = line.partition(":")
        if v.split(): out[k] = int(v.split()[0]) // 1024
    return "free %d cached %d swapfree %d" % (out["MemFree"], out["Cached"], out["SwapFree"])

def post(body):
    r = urllib.request.Request("http://127.0.0.1:%d/completion" % PORT, data=json.dumps(body).encode(),
                               headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=900))

def run(name, model, flags, n=10):
    print("== %s  %s  [%s]" % (name, " ".join(flags), mem()), flush=True)
    t0 = time.time()
    p = subprocess.Popen([BIN, "-m", model, "--host", "127.0.0.1", "--port", str(PORT), "-c", "768", "-t", "1", "-np", "1",
                          "--no-webui", "-cram", "0"] + flags, stdout=open("/tmp/m-server.log", "w"), stderr=subprocess.STDOUT)
    try:
        while True:
            if p.poll() is not None:
                print("   server died: " + open("/tmp/m-server.log").read()[-300:].replace("\n", " | ")); return
            try:
                if urllib.request.urlopen("http://127.0.0.1:%d/health" % PORT, timeout=3).status == 200: break
            except Exception:
                pass
            if time.time() - t0 > 240: print("   never ready"); return
            time.sleep(1)
        print("   load %.0f s  [%s]" % (time.time() - t0, mem()), flush=True)
        for label, prompt in (("first", PROMPT), ("again", PROMPT), ("longer", PROMPT + " wore a coat")):
            t = time.time()
            d = post({"prompt": prompt, "n_predict": n, "cache_prompt": True, "temperature": 0.9, "seed": 7})
            g = d.get("timings", {})
            print("   %-6s %.0f s: read %d tok @ %.0f ms, wrote %d tok @ %.0f ms  %r" % (
                label, time.time() - t, g.get("prompt_n", 0), g.get("prompt_per_token_ms", 0),
                g.get("predicted_n", 0), g.get("predicted_per_token_ms", 0), d.get("content", "")[:60]), flush=True)
        rss = [l for l in open("/proc/%d/status" % p.pid) if l.startswith(("VmRSS", "VmSwap"))]
        print("   " + " ".join(" ".join(l.split()) for l in rss), flush=True)
    finally:
        p.terminate()
        try: p.wait(10)
        except Exception: p.kill()
        time.sleep(2)

M = "/mnt/us/klinux/models/"
RUNS = {"a": ("smollm2 mmap", M + "smollm2-135m-q4_k_m.gguf", []),
        "b": ("smollm2 no-mmap", M + "smollm2-135m-q4_k_m.gguf", ["-lm", "none"]),
        "c": ("smollm2 mlock", M + "smollm2-135m-q4_k_m.gguf", ["-lm", "mlock"]),
        "f": ("falcon no-mmap", M + "falcon-h1-tiny-90m-base-q4_k_m.gguf", ["-lm", "none"]),
        "g": ("falcon mmap", M + "falcon-h1-tiny-90m-base-q4_k_m.gguf", []),
        "r": ("rwkv no-mmap", M + "rwkv7-g1d-0.1b-q4_k_m.gguf", ["-lm", "none"]),
        "s": ("rwkv mmap", M + "rwkv7-g1d-0.1b-q4_k_m.gguf", [])}
for key in sys.argv[1]:
    run(*RUNS[key])
print("finished", flush=True)

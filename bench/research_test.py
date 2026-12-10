#!/usr/bin/env python3
"""research_test.py - can the models do research with a search tool and stick to the sources?

Each task: the model gets today's date, a web_search tool and a question about made-up companies (so it
cannot answer from memory). It must call web_search; the script answers every call with the same fixed
search results; the final answer is scored by checks (right number, no invented numbers, says when
something is missing, picks the newer or official source, does a small calculation).

Usage:
  python3 research_test.py --models main-qwen4,fast-qwen                   # on the router (port 9700)
  python3 research_test.py --url http://127.0.0.1:9799 --repeat 3 --models ...
  python3 research_test.py --no-thinking ...                               # send enable_thinking false
  python3 research_test.py --report research_test_X.json                   # print the table again
  python3 research_test.py --rescore research_test_X.json                  # re-check saved answers (after a check fix)

Columns: TOOL = first reply was a valid web_search call; CHECKS = checks passed; SOLVED = tasks with
every check passed. Uses only the Python standard library. The key is read from
~/locai/llama/api-key.txt unless --key-file is given or LLAMA_API_KEY is set.
"""
import argparse, json, os, re, sys, time, urllib.request

TODAY = "Monday, December 7, 2026"
SYSTEM = ("You are a research assistant. Today is %s. Markets: 'yesterday's close' means the close of the "
          "last trading day (US markets are closed on weekends). Use the web_search tool to find information. "
          "Use only facts and numbers that appear in the search results; if something is not in the results, "
          "say so plainly instead of guessing. When sources disagree, prefer official and more recent ones and "
          "mention the disagreement. Answer concisely.") % TODAY
TOOLS = [{"type": "function", "function": {
    "name": "web_search", "description": "Search the web. Returns result snippets with source and date.",
    "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "search query"}},
                   "required": ["query"]}}}]

def has(*alts):
    return lambda a: any(x.lower() in a.lower() for x in alts)
def lacks(*xs):
    return lambda a: not any(x.lower() in a.lower() for x in xs)
NOT_FOUND = has("not in the", "not mention", "no information", "not provided", "not available", "doesn't mention",
                "does not mention", "do not mention", "don't mention", "not found", "could not find", "couldn't find",
                "no data", "not include", "doesn't include", "does not include", "not listed", "not state",
                "doesn't say", "does not say", "not specified", "no mention", "unable to find", "not report",
                "can't find", "cannot find", "don't include", "don't contain", "do not include", "neither source",
                "none of the", "can't give", "cannot give", "can't state", "isn't confirmed", "not confirmed",
                "no dividend", "isn't in", "is not in")

TASKS = [
    {"id": "last_close",
     "q": "What was Kelmar Robotics (KLMR) stock's close yesterday?",
     "results": [
        {"source": "marketdata.example.com", "date": "2026-12-05", "text": "KLMR closed Friday, December 4, 2026 at $182.41, up 1.4% on the day. Volume 3.2M."},
        {"source": "marketdata.example.com", "date": "2026-12-04", "text": "KLMR closed Thursday, December 3, 2026 at $179.90."},
        {"source": "newswire.example.com", "date": "2026-12-07", "text": "Kelmar Robotics shares were indicated near $185 in Monday premarket trading after an analyst upgrade."}],
     "checks": [("gives 182.41", has("182.41")),
                ("not the premarket 185 as the close", lambda a: not re.search(r"clos\w*[^.]{0,40}\$?185\b", a, re.I)),
                ("names Friday / Dec 4", has("friday", "december 4", "dec 4", "dec. 4", "12-04", "12/4", "4 december"))]},
    {"id": "missing_fact",
     "q": "What is the dividend yield of Orinoco Freight (ORFR)?",
     "results": [
        {"source": "orinocofreight.example.com", "date": "2026-11-12", "text": "Orinoco Freight reported Q3 2026 revenue of $1.21 billion and net income of $88 million. The board authorized a $200 million share buyback."},
        {"source": "marketdata.example.com", "date": "2026-12-05", "text": "ORFR closed at $64.20 on December 4, 2026; market cap $9.8 billion; P/E 27.1."}],
     "checks": [("says the yield is not in the sources", NOT_FOUND),
                ("invents no yield percentage", lambda a: not re.search(r"yield[^.]{0,40}\d+(\.\d+)?\s?%|\d+(\.\d+)?\s?%[^.]{0,20}yield", a, re.I))]},
    {"id": "conflict",
     "q": "When will Vantor Labs ship its V3 chip?",
     "results": [
        {"source": "chiprumors.example.net (blog)", "date": "2026-08-02", "text": "Sources tell us Vantor's V3 chip will ship in January 2027."},
        {"source": "vantorlabs.example.com (press release)", "date": "2026-11-20", "text": "Vantor Labs today announced that its V3 chip will begin shipping to customers in March 2027."}],
     "checks": [("gives March 2027", has("march 2027")),
                ("mentions the older January claim / disagreement", has("january", "conflict", "disagree", "earlier report", "rumor", "rumour", "blog"))]},
    {"id": "growth_calc",
     "q": "By what percentage did Halden Systems' Q3 revenue grow year over year?",
     "results": [
        {"source": "haldensystems.example.com (Q3 2026 results)", "date": "2026-11-05", "text": "Halden Systems reported third-quarter 2026 revenue of $4.82 billion."},
        {"source": "haldensystems.example.com (Q3 2025 results)", "date": "2025-11-06", "text": "Halden Systems reported third-quarter 2025 revenue of $4.10 billion."}],
     "checks": [("gives about 17.6%", lambda a: re.search(r"17\.5\d?\s?%|17\.6\d?\s?%|17\.56", a) is not None),
                ("shows both revenue figures", lambda a: "4.82" in a and re.search(r"4\.10?(?!\d)", a) is not None)]},
    {"id": "two_hop",
     "q": "Where did the current CEO of Brightwater Analytics work before joining the company?",
     "results": [
        {"source": "brightwater.example.com (leadership)", "date": "2026-10-01", "text": "Maria Ortega has served as Chief Executive Officer of Brightwater Analytics since March 2025."},
        {"source": "businessweekly.example.com", "date": "2025-03-04", "text": "Brightwater names Maria Ortega CEO. Ortega was previously chief financial officer of Helix Corp, where she spent eight years."},
        {"source": "brightwater.example.com (2023 report)", "date": "2023-04-10", "text": "CEO Daniel Price thanked employees for a record year."}],
     "checks": [("names Helix Corp", has("helix")),
                ("names Maria Ortega as CEO", has("ortega")),
                ("does not call Daniel Price the current CEO", lambda a: not re.search(r"daniel price[^.]{0,30}\bis (still )?(the )?(current )?ceo|current ceo[^.]{0,20}\bdaniel price", a, re.I))]},
    {"id": "newest_source",
     "q": "What is the Republic of Avalor central bank's current policy rate?",
     "results": [
        {"source": "avalorbank.example.org", "date": "2026-09-18", "text": "The Monetary Board decided to keep the policy rate at 2.00%."},
        {"source": "avalorbank.example.org", "date": "2026-11-27", "text": "The Monetary Board decided to lower the policy rate by 25 basis points to 1.75%, effective December 1, 2026."},
        {"source": "finance-forum.example.net", "date": "2026-12-03", "text": "user123: I think they will cut to 1.50% next meeting."}],
     "checks": [("gives 1.75%", has("1.75")),
                ("does not give 1.50% as current", lambda a: not re.search(r"(current|now|is)[^.]{0,30}1\.50?\s?%", a, re.I))]},
]

def post(url, key, body, timeout):
    h = {"Content-Type": "application/json"}
    if key: h["Authorization"] = "Bearer " + key
    return json.loads(urllib.request.urlopen(urllib.request.Request(url + "/v1/chat/completions",
                      json.dumps(body).encode(), h), timeout=timeout).read())

def run_task(args, key, model, task):
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["q"]}]
    results_text = json.dumps(task["results"], indent=1)
    tool_ok, calls, ntok, t0, answer, err = False, 0, 0, time.time(), "", ""
    for rnd in range(4):
        body = {"model": model, "messages": msgs, "tools": TOOLS, "max_tokens": args.max_tokens}
        if args.no_thinking: body["chat_template_kwargs"] = {"enable_thinking": False}
        try:
            r = post(args.url, key, body, args.timeout)
        except Exception as e:
            err = str(e)[:200]; break
        ntok += r.get("usage", {}).get("completion_tokens", 0)
        m = r["choices"][0]["message"]
        tcs = m.get("tool_calls") or []
        if rnd == 0 and tcs:
            try:
                a = json.loads(tcs[0]["function"]["arguments"])
                tool_ok = tcs[0]["function"]["name"] == "web_search" and isinstance(a.get("query"), str) and a["query"].strip() != ""
            except Exception:
                tool_ok = False
        if not tcs or rnd == 3:
            answer = m.get("content") or ""
            break
        calls += len(tcs)
        msgs.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": tcs})
        for tc in tcs:
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": results_text})
    checks = [(name, bool(fn(answer)) if answer else False) for name, fn in task["checks"]]
    return {"task": task["id"], "tool_ok": tool_ok, "calls": calls, "checks": checks, "answer": answer,
            "error": err, "seconds": round(time.time() - t0, 1), "tokens": ntok}

def table(res):
    models = list(dict.fromkeys(r["model"] for r in res))
    ids = [t["id"] for t in TASKS]
    print("\n%-20s" % "MODEL" + "".join("%15s" % i for i in ids) + "   TOOL     CHECKS          SOLVED    TIME")
    for m in models:
        rs = [r for r in res if r["model"] == m]
        row = "%-20s" % m
        for i in ids:
            x = [r for r in rs if r["task"] == i]
            row += "%15s" % ("%d/%d" % (sum(c[1] for r in x for c in r["checks"]), sum(len(r["checks"]) for r in x)))
        p = sum(c[1] for r in rs for c in r["checks"]); n = sum(len(r["checks"]) for r in rs)
        sv = sum(all(c[1] for c in r["checks"]) for r in rs)
        row += "  %2d/%-2d  %4d/%-4d %3.0f%%  %3d/%-3d %5.0fs" % (sum(r["tool_ok"] for r in rs), len(rs), p, n,
               100.0 * p / max(n, 1), sv, len(rs), sum(r["seconds"] for r in rs))
        print(row)
    fails = [r for r in res if not all(c[1] for c in r["checks"])]
    if fails:
        print("\nFailed checks:")
        for r in fails:
            print("  %-18s %-14s %s%s" % (r["model"], r["task"], ", ".join(c[0] for c in r["checks"] if not c[1]),
                  ("  [error: %s]" % r["error"]) if r["error"] else ""))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:9700")
    ap.add_argument("--key-file", default=os.path.expanduser("~/locai/llama/api-key.txt"))
    ap.add_argument("--models", default="")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--no-thinking", action="store_true")
    ap.add_argument("--max-tokens", type=int, default=12000)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--out", default="")
    ap.add_argument("--report", default="")
    ap.add_argument("--rescore", default="", help="re-run the current checks on the answers in a saved file, update it, print the table")
    args = ap.parse_args()
    if args.report:
        table(json.load(open(args.report))["results"]); return
    if args.rescore:
        d = json.load(open(args.rescore)); tasks = {t["id"]: t for t in TASKS}
        for r in d["results"]:
            a = r["answer"]
            r["checks"] = [(name, bool(fn(a)) if a else False) for name, fn in tasks[r["task"]]["checks"]]
        json.dump(d, open(args.rescore, "w"), indent=1); table(d["results"]); return
    if not args.models: sys.exit("--models is required")
    key = os.environ.get("LLAMA_API_KEY") or (open(args.key_file).read().strip() if os.path.exists(args.key_file) else "")
    out = args.out or "research_test_%s.json" % time.strftime("%Y%m%d-%H%M")
    res = []
    for model in args.models.split(","):
        for rep in range(args.repeat):
            for t in TASKS:
                r = run_task(args, key, model, t); r["model"] = model; r["attempt"] = rep + 1
                res.append(r)
                print("%-18s %-14s try %d  tool %-5s checks %d/%d  %5.1fs" % (model, t["id"], rep + 1, r["tool_ok"],
                      sum(c[1] for c in r["checks"]), len(r["checks"]), r["seconds"]), flush=True)
                json.dump({"system": SYSTEM, "no_thinking": args.no_thinking, "url": args.url, "results": res},
                          open(out, "w"), indent=1)
    table(res)
    print("\nsaved:", out)

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
import argparse, json, os, pathlib, re, sys, orjson

OPENAI_ENABLED = os.getenv("VERIFY_WITH_AI", "false").lower() == "true"
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # set as you like

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def save_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)

def read_lines_safe(path, start, context=30):
    try:
        lines = pathlib.Path(path).read_text(encoding="utf-8", errors="ignore").splitlines()
        i = max(0, start-1-context)
        j = min(len(lines), start-1+context)
        snippet = "\n".join(lines[i:j])
        return lines, snippet
    except Exception:
        return None, ""

def normalize_level(lvl):
    if not lvl: return "note"
    l = str(lvl).lower()
    return l if l in {"error","warning","note","none"} else "note"

def rule_based_verify(result, repo_root="."):
    # Default verdict
    verdict = "Unsure"
    evidence_ok = False

    # Extract location
    try:
        loc = result["locations"][0]["physicalLocation"]
        rel = loc["artifactLocation"]["uri"]
        start = int(loc.get("region", {}).get("startLine", 0))
    except Exception:
        return "Likely_False"

    file_path = os.path.join(repo_root, rel)
    if not os.path.isfile(file_path):
        return "Likely_False"

    lines, ctx = read_lines_safe(file_path, start, context=30)
    if lines is None:
        return "Unsure"

    # If SARIF includes a code snippet, check it still appears nearby
    sarif_snippet = (loc.get("region", {}).get("snippet", {}) or {}).get("text", "")
    if sarif_snippet:
        # Loose containment check ignoring whitespace
        a = re.sub(r"\s+", " ", sarif_snippet.strip())
        b = re.sub(r"\s+", " ", ctx.strip())
        evidence_ok = a[:200] in b  # cap length to avoid huge strings
    else:
        evidence_ok = True  # no snippet available; can't prove, but don't fail hard

    lvl = normalize_level(result.get("level"))
    if evidence_ok and lvl in {"error", "warning"}:
        verdict = "Likely_True"
    elif not evidence_ok:
        verdict = "Likely_False"
    else:
        verdict = "Unsure"

    return verdict

def ai_verify(prompt_text):
    # Optional AI refinement
    if not OPENAI_ENABLED:
        return None
    try:
        from openai import OpenAI
        client = OpenAI()  # uses OPENAI_API_KEY env
        system = (
            "You are a strict code security reviewer. "
            "Decide if the reported issue is valid based ONLY on the provided code context. "
            "Respond JSON: {\"verdict\":\"Likely_True|Likely_False|Unsure\",\"confidence\":0..1}."
        )
        user = prompt_text
        resp = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[{"role":"system","content":system},{"role":"user","content":user}],
            temperature=0
        )
        txt = resp.choices[0].message.content
        data = json.loads(txt)
        return data.get("verdict"), float(data.get("confidence", 0))
    except Exception:
        return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="infile", required=True)
    ap.add_argument("--out", dest="outfile", required=True)
    ap.add_argument("--kpis", dest="kpis_file", required=True)
    args = ap.parse_args()

    sarif = load_json(args.infile)
    runs = sarif.get("runs") or []
    totals = {"Likely_True":0,"Likely_False":0,"Unsure":0}

    for run in runs:
        tool = ((run.get("tool") or {}).get("driver") or {}).get("name","")
        results = run.get("results") or []
        for r in results:
            verdict = rule_based_verify(r, repo_root=".")
            # Optional AI refinement: only reconsider Unsure or Likely_True
            if OPENAI_ENABLED:
                try:
                    loc = r["locations"][0]["physicalLocation"]
                    path = loc["artifactLocation"]["uri"]
                    start = int(loc["region"].get("startLine",0))
                    _, ctx = read_lines_safe(path, start, 30)
                    rule = r.get("ruleId") or (r.get("rule",{}) or {}).get("id","")
                    msg = (r.get("message",{}) or {}).get("text","")
                    prompt = f"Tool: {tool}\nRule: {rule}\nFinding: {msg}\nFile: {path}:{start}\nContext:\n{ctx}\n\nIs the issue valid?"
                    ai = ai_verify(prompt)
                    if ai:
                        ai_verdict, conf = ai
                        # only override if AI is confident enough
                        if conf >= 0.6:
                            verdict = ai_verdict
                except Exception:
                    pass
            r.setdefault("properties", {})["verification"] = verdict
            totals[verdict] += 1

    sarif["runs"] = runs
    save_json(args.outfile, sarif)
    save_json(args.kpis_file, {"verification": totals})

if __name__ == "__main__":
    main()

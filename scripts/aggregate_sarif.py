#!/usr/bin/env python3
import argparse, json, hashlib, orjson, sys, pathlib

CWE_MAP = {}
OWASP_MAP = {}

def load_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:
        return {}

def save_json(path, obj):
    pathlib.Path(path).write_text(json.dumps(obj, indent=2), encoding="utf-8")

def fingerprint(result):
    rule = (result.get("ruleId") or "") + "|" + (result.get("rule", {}).get("id") or "")
    loc = ""
    try:
        r = result["locations"][0]["physicalLocation"]
        path = r["artifactLocation"]["uri"]
        start = r["region"].get("startLine", 0)
        snippet = (r["region"].get("snippet", {}) or {}).get("text", "")
        snip_norm = " ".join(s.rstrip() for s in snippet.split())[:200]
        loc = f"{path}|{start}|{snip_norm}"
    except Exception:
        pass
    h = hashlib.sha1(f"{rule}|{loc}".encode("utf-8")).hexdigest()
    return h

def enrich(result):
    # CWE/OWASP enrichment from rule properties if present
    props = (result.get("properties") or {}) | (result.get("rule", {}).get("properties") or {})
    cwes = props.get("tags") or props.get("cwe") or []
    if isinstance(cwes, str): cwes = [cwes]
    cwe_names = [CWE_MAP.get(cwe.replace("CWE-", "").strip(), cwe) for cwe in cwes if "CWE" in cwe]
    owasp = [t for t in (props.get("tags") or []) if str(t).upper().startswith("OWASP")]
    owasp_names = [OWASP_MAP.get(t, t) for t in owasp]
    result.setdefault("properties", {})["cwe_names"] = cwe_names
    result["properties"]["owasp_names"] = owasp_names
    # naive verify: severity and has file:line
    sev = (result.get("level") or "").lower()
    likely_true = sev in {"error","warning"} and "locations" in result
    result["properties"]["verification"] = "Likely_True" if likely_true else "Unsure"
    return result

def summarize(sarif):
    runs = sarif.get("runs") or []
    counts = {"error":0,"warning":0,"note":0,"others":0}
    for run in runs:
        for r in run.get("results") or []:
            lvl = (r.get("level") or "others").lower()
            counts[lvl] = counts.get(lvl, 0) + 1
    kpis = {
        "new_high": counts["error"],
        "new_medium": counts["warning"],
        "new_low": counts.get("note",0),
        "total": sum(counts.values())
    }
    return kpis

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="indir", required=True, help="Input directory containing SARIF files")
    ap.add_argument("--out", dest="outfile", required=True, help="Output merged SARIF file")
    ap.add_argument("--summary", dest="summary", required=True, help="Output summary JSON file")
    args = ap.parse_args()

    global CWE_MAP, OWASP_MAP
    CWE_MAP = load_json("config/cwe_map_min.json")
    OWASP_MAP = load_json("config/owasp_top10_2021.json")

    # Merge multiple SARIF files from directory
    merged_sarif = {"version":"2.1.0","runs":[]}
    sarif_dir = pathlib.Path(args.indir)
    
    if sarif_dir.exists():
        for sarif_file in sarif_dir.glob("*.sarif"):
            try:
                sarif_data = load_json(sarif_file)
                if sarif_data and "runs" in sarif_data:
                    merged_sarif["runs"].extend(sarif_data["runs"])
                    print(f"Merged: {sarif_file.name}")
            except Exception as e:
                print(f"Warning: Failed to load {sarif_file}: {e}")
    
    # If no SARIF files found, create empty structure
    if not merged_sarif["runs"]:
        merged_sarif["runs"] = [{"results":[]}]
    
    sarif = merged_sarif
    new_runs = []
    for run in sarif.get("runs") or []:
        dedup = {}
        results = []
        for r in (run.get("results") or []):
            fp = fingerprint(r)
            if fp in dedup:
                continue
            results.append(enrich(r))
            dedup[fp] = True
        run["results"] = results
        new_runs.append(run)
    sarif["runs"] = new_runs

    save_json(args.outfile, sarif)
    kpis = summarize(sarif)
    save_json(args.summary, {"kpis": kpis, "artifacts": {
        "sarif": args.outfile
    }})

if __name__ == "__main__":
    main()

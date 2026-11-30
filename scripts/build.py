#!/usr/bin/env python3
"""Refresh the live parts of github.com/yooeonwoo.

Only public sources are read:
  * GPU MODE leaderboard API      (ranks, scores, submission ids)
  * GitHub REST + GraphQL         (PR counts, watched PRs, repo counts)
  * Palomar registry API          (registered Lean 4 results, all-time rank)
  * ORCID public API (+ Zenodo)   (software DOIs)

If a source is unreachable the last good values in data/state.json are kept,
so a flaky API never blanks the profile. Standard library only, so it runs on
a bare GitHub Actions runner:  GITHUB_TOKEN=... python3 scripts/build.py
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import json
import os
import re
import sys
import time
import traceback
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(ROOT, "data", "state.json")

USER = "yooeonwoo"
AUTHOR_KEY = ("e", "yoo")            # Palomar author key for "Eonwoo Yoo"
GPUMODE_HANDLE = "wjdrka"
ORCID = "0009-0007-9145-8904"
FC = "google-deepmind/formal-conjectures"
OMA = "lefttosolve2/open-math-agents"
KST = dt.timezone(dt.timedelta(hours=9))

BOARDS = [
    {"id": 541, "gpu": "H100", "name": "prefixsum_v2", "desc": "inclusive prefix sum · fp32"},
    {"id": 539, "gpu": "H100", "name": "histogram_v2", "desc": "256-bin byte histogram"},
    {"id": 538, "gpu": "B200", "name": "grayscale_v2", "desc": "RGB → grayscale · fp32"},
]
WATCHED_PRS = [
    ("vllm-project/vllm", 70509),
    ("huggingface/transformers", 51411),
    ("BerriAI/litellm", 54965),
    ("leanprover-community/mathlib4", 46707),
]

TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
UA = "yooeonwoo-profile-refresh/1.0 (+https://github.com/yooeonwoo/yooeonwoo)"
PALOMAR_API = "https://data.palomar-registry.org/api/v1/results"
PALOMAR_WEB = "https://palomar-registry.org/entry?id={id}&version={v}"

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,'Apple SD Gothic Neo','Malgun Gothic',sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"


# --------------------------------------------------------------------------- http
def http_json(url, headers=None, body=None, timeout=45, tries=3):
    h = {"User-Agent": UA, "Accept": "application/json"}
    h.update(headers or {})
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 404, 409, 410, 422):
                raise
        except Exception as e:  # network hiccup, timeout, bad JSON
            last = e
        time.sleep(2 + 3 * attempt)
    raise last


def gh(path, params=None):
    url = "https://api.github.com" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if TOKEN:
        h["Authorization"] = "Bearer " + TOKEN
    return http_json(url, headers=h)


def gql(query, variables):
    if not TOKEN:
        raise RuntimeError("GraphQL needs GITHUB_TOKEN")
    d = http_json("https://api.github.com/graphql",
                  headers={"Authorization": "Bearer " + TOKEN},
                  body={"query": query, "variables": variables})
    if d.get("errors"):
        raise RuntimeError(d["errors"])
    return d["data"]


def search_count(q):
    n = gh("/search/issues", {"q": q, "per_page": 1})["total_count"]
    time.sleep(2.2)  # stay far below the 30 req/min search limit
    return n


# ------------------------------------------------------------------------ sources
def fetch_gpumode():
    boards = []
    for b in BOARDS:
        d = http_json(f"https://www.gpumode.com/api/leaderboard/{b['id']}")["data"]
        rows = (d.get("rankings") or {}).get(b["gpu"]) or []
        rows = sorted(rows, key=lambda r: (r.get("rank") or 10**9, r.get("score") or 1e9))
        mine = next((r for r in rows if r.get("user_name") == GPUMODE_HANDLE), None)
        if mine is None:
            raise RuntimeError(f"{GPUMODE_HANDLE} not on board {b['id']}")
        i = rows.index(mine)
        below = rows[i + 1] if i + 1 < len(rows) else None
        above = rows[i - 1] if i > 0 else None
        boards.append({
            "id": b["id"],
            "name": d.get("name") or b["name"],
            "gpu": b["gpu"],
            "desc": b["desc"],
            "rank": int(mine.get("rank") or i + 1),
            "field": len(rows),
            "score_us": float(mine["score"]) * 1e6,
            "submission_id": mine.get("submission_id"),
            "lead_us": (float(below["score"]) - float(mine["score"])) * 1e6 if below else None,
            "gap_us": (float(mine["score"]) - float(above["score"])) * 1e6 if above else None,
            "url": f"https://www.gpumode.com/leaderboard/{b['id']}",
        })
    return {"boards": boards}


def fetch_github(prev):
    out = {}
    queries = {
        "fc_merged": f"repo:{FC} author:{USER} is:pr is:merged",
        "fc_open": f"repo:{FC} author:{USER} is:pr is:open",
        "oma_merged": f"repo:{OMA} author:{USER} is:pr is:merged",
        "oma_open": f"repo:{OMA} author:{USER} is:pr is:open",
        "ext_merged": f"author:{USER} is:pr is:merged -user:{USER}",
        "ext_open": f"author:{USER} is:pr is:open -user:{USER}",
    }
    for key, q in queries.items():
        out[key] = search_count(q)

    items = gh("/search/issues", {"q": queries["fc_merged"], "per_page": 100})["items"]
    merged = []
    for it in items:
        pr = it.get("pull_request") or {}
        merged.append({"number": it["number"], "title": it["title"], "url": it["html_url"],
                       "merged_at": pr.get("merged_at") or it.get("closed_at")})
    out["fc_merged_list"] = sorted(merged, key=lambda x: (x["merged_at"] or "", x["number"]))

    # which Palomar entry does each merged PR link? (read once from the PR diff, then cached)
    links = dict((prev or {}).get("fc_links") or {})
    for it in out["fc_merged_list"]:
        key = str(it["number"])
        if key in links:
            continue
        try:
            patch = " ".join(f.get("patch") or "" for f in gh(f"/repos/{FC}/pulls/{it['number']}/files"))
            ids = sorted(set(re.findall(r"PALOMAR-\d{4}-\d{2}-\d{2}-\d{6}", patch)))
            links[key] = ids
        except Exception:
            pass
    out["fc_links"] = links

    watched = []
    for repo, num in WATCHED_PRS:
        p = gh(f"/repos/{repo}/pulls/{num}")
        r = gh(f"/repos/{repo}")
        watched.append({"repo": repo, "number": num, "title": p["title"], "url": p["html_url"],
                        "state": "merged" if p.get("merged") else p["state"],
                        "stars": r["stargazers_count"]})
    out["watched_prs"] = watched
    out["stars"] = {FC: gh(f"/repos/{FC}")["stargazers_count"],
                    OMA: gh(f"/repos/{OMA}")["stargazers_count"]}

    repos, cursor = [], None
    q = """query($login:String!,$after:String){user(login:$login){
      repositories(first:100,after:$after,privacy:PUBLIC,ownerAffiliations:OWNER){
        pageInfo{hasNextPage endCursor}
        nodes{name isFork stargazerCount primaryLanguage{name}}}}}"""
    while True:
        rs = gql(q, {"login": USER, "after": cursor})["user"]["repositories"]
        repos += rs["nodes"]
        if not rs["pageInfo"]["hasNextPage"]:
            break
        cursor = rs["pageInfo"]["endCursor"]
    out["public_repos"] = len(repos)
    out["own_repos"] = sum(not r["isFork"] for r in repos)
    out["lean_repos"] = sum((not r["isFork"]) and (r["primaryLanguage"] or {}).get("name") == "Lean"
                            for r in repos)
    cal = gql("""query($login:String!){user(login:$login){contributionsCollection{
                 contributionCalendar{totalContributions}}}}""", {"login": USER})
    out["contributions_year"] = cal["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]
    return out


def person_key(name):
    """Merge spelling variants of one author ("Ruy J. G. B. de Queiroz" == "Ruy José ... de Queiroz")."""
    name = re.sub(r"\(.*?\)", "", name or "")
    name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    toks = re.findall(r"[a-z]+", name)
    return (toks[0][0], toks[-1]) if toks else None


def palomar_crawl(q):
    for _ in range(4):
        try:
            out, cursor = [], None
            while True:
                params = {"q": q}
                if cursor:
                    params["cursor"] = cursor
                d = http_json(PALOMAR_API + "?" + urllib.parse.urlencode(params))
                out += d.get("entries") or []
                cursor = d.get("next")
                if not cursor or not d.get("entries"):
                    return out, d.get("totals") or {}
                time.sleep(0.2)
        except urllib.error.HTTPError as e:
            if e.code != 409:  # 409 = registry changed mid-crawl -> restart
                raise
            time.sleep(4)
    raise RuntimeError("Palomar kept changing during the crawl")


def is_mine(e):
    repo = ((e.get("source") or {}).get("repository") or "").lower()
    return repo.startswith(USER + "/") or any(person_key(a.get("name")) == AUTHOR_KEY
                                              for a in e.get("authors") or [])


def fetch_palomar(prev, now):
    entries, totals = palomar_crawl(USER)
    mine = {}
    for e in entries:
        if is_mine(e):
            mine[e["id"]] = {
                "id": e["id"], "version": e.get("version") or 1, "title": e.get("title") or e["id"],
                "repo": (e.get("source") or {}).get("repository"),
                "published_at": e.get("published_at"),
                "trust": (e.get("trust") or {}).get("level"),
            }
    out = {"count": len(mine), "entries": sorted(mine.values(), key=lambda x: x["id"]),
           "registry_total": totals.get("results")}

    last = (prev or {}).get("rank_at")
    stale = True
    if last:
        try:
            stale = (now - dt.datetime.fromisoformat(last)).total_seconds() > 20 * 3600
        except ValueError:
            stale = True
    if stale or os.environ.get("FULL_PALOMAR"):
        everything, totals = palomar_crawl("")
        everything = {e["id"]: e for e in everything}
        people = collections.defaultdict(set)
        for e in everything.values():
            for a in e.get("authors") or []:
                k = person_key(a.get("name"))
                if k:
                    people[k].add(e["id"])
        my = len(people.get(AUTHOR_KEY, ()))
        out["rank"] = 1 + sum(1 for k, ids in people.items() if k != AUTHOR_KEY and len(ids) > my)
        out["rank_total"] = len(everything)
        out["rank_at"] = now.isoformat()
        try:
            recent = http_json("https://data.palomar-registry.org/recent.json")["entries"]
            out["recent_n"] = len(recent)
            out["recent_mine"] = sum(1 for e in recent if is_mine(e))
        except Exception:
            pass
    else:
        for k in ("rank", "rank_total", "rank_at", "recent_n", "recent_mine"):
            if k in prev:
                out[k] = prev[k]
    return out


def fetch_orcid(prev):
    d = http_json(f"https://pub.orcid.org/v3.0/{ORCID}/works")
    cache = dict((prev or {}).get("doi_links") or {})
    works = []
    for g in d.get("group") or []:
        s = (g.get("work-summary") or [{}])[0]
        title = (((s.get("title") or {}).get("title")) or {}).get("value")
        dois = [x["external-id-value"].lower() for x in ((s.get("external-ids") or {}).get("external-id") or [])
                if x.get("external-id-type") == "doi"]
        if not dois:
            continue
        works.append({"title": title, "dois": dois})
        for doi in dois:
            if doi in cache or "zenodo." not in doi:
                continue
            try:  # which Palomar entry / repo does this DOI describe?
                rec = http_json("https://zenodo.org/api/records/" + doi.split("zenodo.")[-1])
                if (rec.get("doi") or "").lower() != doi:
                    cache[doi] = {"doi": doi, "concept": True}  # concept DOI -> resolves to latest version
                    continue
                link = {"doi": doi}
                for rel in (rec.get("metadata") or {}).get("related_identifiers") or []:
                    ident = rel.get("identifier") or ""
                    m = re.search(r"id=(PALOMAR-\d{4}-\d{2}-\d{2}-\d{6})", ident)
                    if m:
                        link["palomar"] = m.group(1)
                    m = re.search(r"github\.com/([^/]+/[^/#?]+)", ident)
                    if m:
                        link["repo"] = m.group(1)
                cache[doi] = link
                time.sleep(0.3)
            except Exception:
                pass
    return {"dois": len(works), "works": works, "doi_links": cache}


# ------------------------------------------------------------------------ helpers
def esc(s):
    return html.escape(str(s), quote=True)


def kfmt(n):
    if n is None:
        return "?"
    if n >= 100_000:
        return f"{n / 1000:.0f}k"
    if n >= 1000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return str(n)


def ordinal_medal(rank):
    return {1: "🥇", 2: "🥈", 3: "🥉"}.get(rank, "🏅")


def shield(label, message, color, logo=None, style="for-the-badge", label_color="0b1020"):
    enc = lambda s: urllib.parse.quote(s.replace("-", "--").replace("_", "__"), safe="")
    url = f"https://img.shields.io/badge/{enc(label)}-{enc(message)}-{color}?style={style}&labelColor={label_color}"
    if logo:
        url += f"&logo={logo}&logoColor=white"
    return url


METAL = {  # light, mid, dark, text-light
    1: ("#fff6cf", "#fbbf24", "#b45309", "#fde68a"),
    2: ("#ffffff", "#cbd5e1", "#64748b", "#e2e8f0"),
    3: ("#ffe4cc", "#fb923c", "#9a3412", "#fdba74"),
    0: ("#e0f2fe", "#38bdf8", "#0369a1", "#7dd3fc"),
}


def metal(rank):
    return METAL.get(rank, METAL[0])


def metal_defs(key, rank):
    lt, md, dk, tx = metal(rank)
    return f"""
    <radialGradient id="medal{key}" cx="35%" cy="30%" r="75%">
      <stop offset="0" stop-color="{lt}"/><stop offset=".55" stop-color="{md}"/><stop offset="1" stop-color="{dk}"/>
    </radialGradient>
    <linearGradient id="txt{key}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{lt}"/><stop offset=".6" stop-color="{tx}"/><stop offset="1" stop-color="{md}"/>
    </linearGradient>
    <linearGradient id="edge{key}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{md}" stop-opacity=".95"/><stop offset=".5" stop-color="{md}" stop-opacity=".15"/>
      <stop offset="1" stop-color="{md}" stop-opacity=".6"/>
    </linearGradient>
    <linearGradient id="block{key}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{md}" stop-opacity=".30"/><stop offset=".35" stop-color="#121a33"/>
      <stop offset="1" stop-color="#0a0f20"/>
    </linearGradient>
    <linearGradient id="glow{key}" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="{md}" stop-opacity=".22"/><stop offset="1" stop-color="{md}" stop-opacity="0"/>
    </linearGradient>"""


def background(w, h, rx=22):
    return f"""
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#060a17"/><stop offset=".55" stop-color="#0c1230"/><stop offset="1" stop-color="#170d2b"/>
    </linearGradient>
    <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M28 0H0V28" fill="none" stroke="#ffffff" stroke-opacity=".045"/>
    </pattern>
    <radialGradient id="glowA" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#2dd4bf" stop-opacity=".22"/><stop offset="1" stop-color="#2dd4bf" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="glowB" cx="50%" cy="50%" r="50%">
      <stop offset="0" stop-color="#a855f7" stop-opacity=".22"/><stop offset="1" stop-color="#a855f7" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="frame"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
  </defs>
  <g clip-path="url(#frame)">
    <rect width="{w}" height="{h}" fill="url(#bg)"/>
    <rect width="{w}" height="{h}" fill="url(#grid)"/>
    <circle cx="{w * 0.12:.0f}" cy="{h * 0.1:.0f}" r="{h * 0.9:.0f}" fill="url(#glowA)"/>
    <circle cx="{w * 0.9:.0f}" cy="{h * 0.95:.0f}" r="{h * 0.95:.0f}" fill="url(#glowB)"/>
  </g>
  <rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="none" stroke="#ffffff" stroke-opacity=".09"/>"""


BASE_CSS = f"""
    .sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}
    @media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}"""


# ------------------------------------------------------------------------- hero
def svg_hero(st):
    W, H = 1200, 400
    boards = st["gpumode"]["boards"]
    best = min(boards, key=lambda b: (b["rank"], b["score_us"]))
    ghs, pal, orc = st["github"], st["palomar"], st["orcid"]
    pal_rank = f" · #{pal['rank']} all-time" if pal.get("rank") else ""
    # (results, rank and DOI counts are typed out in the terminal line below)
    lines = [
        (f"gpumode rank {best['name']} --gpu {best['gpu']}",
         f"#{best['rank']}/{best['field']} · {best['score_us']:.3f} µs"),
        (f"gh pr list {FC} --merged", f"{ghs['fc_merged']} merged"),
        (f"palomar search {USER}", f"{pal['count']} results{pal_rank}"),
        (f"orcid works {ORCID}", f"{orc['dois']} DOIs"),
    ]
    fs, cw = 15, 9.0           # font size and forced monospace advance
    x0, ty = 112, 331          # text origin inside the terminal pill
    slot, typing, T = 4.5, 1.5, 4.5 * len(lines)
    typed, cursor_pts = [], [(0.0, x0)]
    for i, (cmd, res) in enumerate(lines):
        text_len = (len(cmd) + 4 + len(res)) * cw
        s = i * slot
        pts = [(s, 0), (s + typing, text_len), (s + slot - 0.35, text_len), (s + slot - 0.3, 0), (T, 0)]
        if s == 0:
            pts = pts[1:]
            pts.insert(0, (0, 0))
        else:
            pts.insert(0, (0, 0))
        kt = ";".join(f"{t / T:.4f}" for t, _ in pts)
        vals = ";".join(f"{v:.1f}" for _, v in pts)
        typed.append(f"""
    <clipPath id="type{i}"><rect x="{x0 - 2}" y="{ty - 20}" height="28" width="0">
      <animate attributeName="width" dur="{T}s" repeatCount="indefinite" keyTimes="{kt}" values="{vals}"/></rect></clipPath>
    <text class="mono" x="{x0}" y="{ty}" font-size="{fs}" textLength="{text_len:.1f}" lengthAdjust="spacingAndGlyphs"
          clip-path="url(#type{i})" fill="#e2e8f0">{esc(cmd)}<tspan fill="#64748b">  → </tspan><tspan fill="#5eead4" font-weight="700">{esc(res)}</tspan></text>""")
        if s > 0:
            cursor_pts.append((s, x0))
        cursor_pts += [(s + typing, x0 + text_len + 3), (s + slot - 0.35, x0 + text_len + 3)]
        cursor_pts.append((s + slot - 0.3, x0))
    cursor_pts.append((T, x0))
    ckt = ";".join(f"{t / T:.4f}" for t, _ in cursor_pts)
    cvals = ";".join(f"{v:.1f}" for _, v in cursor_pts)

    # prefix-scan visual: cumulative bars rising like a scan front
    seq = [0.62, 0.35, 0.8, 0.5, 0.95, 0.4, 0.7, 0.55, 0.9, 0.3, 0.75, 0.6,
           0.85, 0.45, 0.65, 0.5, 0.92, 0.38, 0.7, 0.58, 0.82, 0.48]
    acc, cum = 0.0, []
    for v in seq:
        acc += v
        cum.append(acc)
    px, py, pw, ph = 780, 58, 364, 292
    base, maxh = py + ph - 34, 176
    bw, gap = 11, 4.5
    bars = []
    for i, c in enumerate(cum):
        h = c / cum[-1] * maxh
        x = px + 22 + i * (bw + gap)
        bars.append(f'<rect class="bar" x="{x:.1f}" y="{base - h:.1f}" width="{bw}" height="{h:.1f}" rx="2.5" '
                    f'fill="url(#barG)" style="animation-delay:{i * 0.075:.3f}s"/>')
    name_w = 470

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"
     aria-label="Eonwoo Yoo — fast kernels, verified proofs">
  <title>Eonwoo Yoo — fast kernels, verified proofs</title>
  <style>{BASE_CSS}
    .bar{{transform-box:fill-box;transform-origin:50% 100%;animation:rise 5.4s cubic-bezier(.2,.75,.2,1) infinite}}
    @keyframes rise{{0%{{transform:scaleY(.02);opacity:.25}}20%{{transform:scaleY(1);opacity:1}}
      76%{{transform:scaleY(1);opacity:1}}100%{{transform:scaleY(.02);opacity:.25}}}}
    .lane{{animation:flow linear infinite}} @keyframes flow{{to{{stroke-dashoffset:-264}}}}
    .fade{{animation:fade 1.1s ease-out both}} @keyframes fade{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
    .blink{{animation:blink 1s steps(1) infinite}} @keyframes blink{{50%{{opacity:0}}}}
  </style>{background(W, H, 24)}
  <defs>
    <linearGradient id="nameG" x1="0" y1="0" x2="1" y2="0" spreadMethod="reflect">
      <stop offset="0" stop-color="#5eead4"/><stop offset=".5" stop-color="#818cf8"/><stop offset="1" stop-color="#f472b6"/>
      <animateTransform attributeName="gradientTransform" type="translate" values="0 0;2 0" dur="9s" repeatCount="indefinite"/>
    </linearGradient>
    <linearGradient id="barG" x1="0" y1="1" x2="0" y2="0">
      <stop offset="0" stop-color="#2dd4bf" stop-opacity=".55"/><stop offset="1" stop-color="#a78bfa"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#frame)">
    <line class="lane" x1="0" y1="372" x2="{W}" y2="372" stroke="#5eead4" stroke-opacity=".22" stroke-width="2" stroke-dasharray="6 16" style="animation-duration:7s"/>
    <line class="lane" x1="0" y1="382" x2="{W}" y2="382" stroke="#a78bfa" stroke-opacity=".18" stroke-width="2" stroke-dasharray="3 19" style="animation-duration:4.5s"/>
    <line class="lane" x1="0" y1="392" x2="{W}" y2="392" stroke="#f472b6" stroke-opacity=".14" stroke-width="2" stroke-dasharray="10 12" style="animation-duration:10s"/>
  </g>

  <g class="fade">
    <text class="mono" x="64" y="82" font-size="13" letter-spacing="3.2" fill="#7dd3fc">GPU KERNELS  ×  FORMAL MATH  ×  AI ENGINEERING</text>
    <text class="sans" x="62" y="160" font-size="74" font-weight="800" letter-spacing="-1.5" fill="url(#nameG)" textLength="{name_w}" lengthAdjust="spacingAndGlyphs">Eonwoo Yoo</text>
    <text class="sans" x="{62 + name_w + 22}" y="158" font-size="30" font-weight="600" fill="#94a3b8">유언우</text>
    <text class="sans" x="64" y="210" font-size="30" font-weight="700" fill="#f8fafc">Fast kernels.<tspan fill="#c4b5fd"> Verified proofs.</tspan></text>
    <text class="sans" x="64" y="248" font-size="18" fill="#94a3b8">CUDA/PTX for NVIDIA H100 &amp; B200  ·  Lean 4 + Mathlib  ·  AI systems that ship</text>
  </g>

  <rect x="64" y="302" width="684" height="46" rx="12" fill="#070c1a" fill-opacity=".85" stroke="#334155" stroke-opacity=".7"/>
  <circle cx="86" cy="325" r="4" fill="#f87171"/><text class="mono" x="98" y="331" font-size="15" fill="#5eead4" font-weight="700">$</text>{''.join(typed)}
  <rect x="{x0}" y="{ty - 15}" width="9" height="19" rx="1.5" fill="#5eead4" class="blink">
    <animate attributeName="x" dur="{T}s" repeatCount="indefinite" keyTimes="{ckt}" values="{cvals}"/></rect>

  <g>
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="16" fill="#070c1a" fill-opacity=".72" stroke="#334155" stroke-opacity=".7"/>
    <circle cx="{px + 20}" cy="{py + 20}" r="4.5" fill="#f87171"/><circle cx="{px + 36}" cy="{py + 20}" r="4.5" fill="#fbbf24"/>
    <circle cx="{px + 52}" cy="{py + 20}" r="4.5" fill="#34d399"/>
    <text class="mono" x="{px + pw - 18}" y="{py + 25}" font-size="12" fill="#64748b" text-anchor="end">inclusive_scan&lt;f32&gt; · {esc(best['gpu'])}</text>
    <line x1="{px + 18}" y1="{base + 0.5}" x2="{px + pw - 18}" y2="{base + 0.5}" stroke="#334155"/>
    {''.join(bars)}
    <text class="mono" x="{px + 20}" y="{base + 22}" font-size="12" fill="#64748b">x₀ … xₙ</text>
    <text class="mono" x="{px + pw - 18}" y="{base + 22}" font-size="12" fill="#5eead4" text-anchor="end">{best['score_us']:.3f} µs · #{best['rank']}/{best['field']}</text>
  </g>
</svg>
"""


# ----------------------------------------------------------------------- podium
def svg_podium(st, updated):
    W, H = 1200, 612
    boards = sorted(st["gpumode"]["boards"], key=lambda b: (b["rank"], b["score_us"]))
    slots = [(430, 150), (60, 112), (800, 84)]  # center gets the best result
    ranks = [b["rank"] for b in boards]
    if sorted(ranks) == [1, 2, 3]:
        title = "Podium on all three live leaderboards"
    elif max(ranks) <= 3:
        title = "Podium finishes on every board"
    else:
        title = "Live leaderboard standings"
    defs, body = [], []
    bottom, cw, ch = 556, 340, 244
    for idx, (b, (x, bh)) in enumerate(zip(boards, slots)):
        k = f"p{idx}"
        r = b["rank"]
        defs.append(metal_defs(k, r))
        top = bottom - bh
        cy = top - 16 - ch
        delay_b, delay_c = 0.15 + idx * 0.18, 0.55 + idx * 0.18
        below = f"lead over #{r + 1} · {b['lead_us']:.3f} µs" if b.get("lead_us") is not None else "last place on the board"
        sparkle = ""
        if r == 1:
            defs.append(f'<clipPath id="cardclip{k}"><rect x="{x}" y="{cy}" width="{cw}" height="{ch}" rx="18"/></clipPath>'
                        f'<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                        f'<stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')
            sparkle = f"""
      <g clip-path="url(#cardclip{k})"><rect y="{cy}" width="150" height="{ch}" fill="url(#sheen)" transform="skewX(-18)">
        <animate attributeName="x" values="{x - 260};{x + cw + 140};{x + cw + 140}" keyTimes="0;.4;1" dur="5.5s" repeatCount="indefinite"/></rect></g>"""
            for j, (sx, sy, sc, bg) in enumerate([(x + 112, cy + 26, 1.0, 0), (x + 22, cy + 112, .7, .8), (x + 108, cy + 104, .55, 1.6)]):
                sparkle += f"""
      <path d="M{sx} {sy - 9 * sc}L{sx + 2.2 * sc} {sy - 2.2 * sc}L{sx + 9 * sc} {sy}L{sx + 2.2 * sc} {sy + 2.2 * sc}L{sx} {sy + 9 * sc}L{sx - 2.2 * sc} {sy + 2.2 * sc}L{sx - 9 * sc} {sy}L{sx - 2.2 * sc} {sy - 2.2 * sc}Z" fill="#fff7d6" opacity="0">
        <animate attributeName="opacity" values="0;1;0" dur="2.4s" begin="{bg}s" repeatCount="indefinite"/></path>"""
        num_fs = {0: 72, 1: 60, 2: 52}[idx]
        body.append(f"""
    <g class="rise" style="animation-delay:{delay_b:.2f}s">
      <rect x="{x}" y="{top}" width="{cw}" height="{bh}" rx="12" fill="url(#block{k})" stroke="url(#edge{k})" stroke-width="1.4"/>
      <text class="sans" x="{x + cw / 2}" y="{top + bh / 2 + num_fs * 0.36:.1f}" font-size="{num_fs}" font-weight="900" text-anchor="middle" fill="url(#txt{k})" fill-opacity=".92">{r}</text>
    </g>
    <g class="pop" style="animation-delay:{delay_c:.2f}s">
      <rect x="{x}" y="{cy}" width="{cw}" height="{ch}" rx="18" fill="#0a1022" stroke="url(#edge{k})" stroke-width="1.6"/>
      <rect x="{x + 1}" y="{cy + 1}" width="{cw - 2}" height="96" rx="17" fill="url(#glow{k})"/>
      <circle cx="{x + 64}" cy="{cy + 68}" r="38" fill="url(#medal{k})"/>
      <circle cx="{x + 64}" cy="{cy + 68}" r="30" fill="none" stroke="#ffffff" stroke-opacity=".5" stroke-width="1.5"/>
      <text class="sans" x="{x + 64}" y="{cy + 79}" font-size="{30 if r < 10 else 22}" font-weight="900" text-anchor="middle" fill="#1f2937">{r}</text>
      <text class="mono" x="{x + 120}" y="{cy + 64}" font-size="21" font-weight="700" fill="#f8fafc">{esc(b['name'])}</text>
      <text class="sans" x="{x + 120}" y="{cy + 88}" font-size="13.5" fill="#94a3b8">{esc(b['desc'])}</text>
      <rect x="{x + 24}" y="{cy + 122}" width="128" height="28" rx="14" fill="#76b900" fill-opacity=".12" stroke="#76b900" stroke-opacity=".75"/>
      <text class="mono" x="{x + 88}" y="{cy + 141}" font-size="12.5" font-weight="700" text-anchor="middle" fill="#a3e635">NVIDIA {esc(b['gpu'])}</text>
      <text class="mono" x="{x + 166}" y="{cy + 141}" font-size="14" fill="#cbd5e1">rank <tspan font-weight="700" fill="#f8fafc">{r}</tspan> of {b['field']}</text>
      <text class="sans" x="{x + 24}" y="{cy + 204}" font-size="52" font-weight="800" letter-spacing="-1" fill="url(#txt{k})">{b['score_us']:.3f}<tspan font-size="22" font-weight="600" fill="#94a3b8" letter-spacing="0"> µs</tspan></text>
      <text class="mono" x="{x + 24}" y="{cy + 230}" font-size="12" fill="#64748b">{esc(below)}  ·  #{b['submission_id']}</text>{sparkle}
    </g>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"
     aria-label="GPU MODE leaderboard standings for {GPUMODE_HANDLE}">
  <title>GPU MODE leaderboard standings ({GPUMODE_HANDLE})</title>
  <style>{BASE_CSS}
    .rise{{transform-box:fill-box;transform-origin:50% 100%;animation:rise .9s cubic-bezier(.2,.8,.2,1) both}}
    @keyframes rise{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
    .pop{{animation:pop .8s cubic-bezier(.2,.8,.2,1) both}}
    @keyframes pop{{from{{opacity:0;transform:translateY(18px)}}to{{opacity:1;transform:none}}}}
  </style>{background(W, H, 24)}
  <defs>{''.join(defs)}</defs>
  <text class="mono" x="48" y="58" font-size="13" letter-spacing="3" fill="#7dd3fc">GPU MODE · KERNELBOT · PMPP_V2</text>
  <text class="sans" x="48" y="98" font-size="31" font-weight="800" fill="#f8fafc">{esc(title)}</text>
  <g>
    <rect x="{W - 134}" y="38" width="86" height="28" rx="14" fill="#22c55e" fill-opacity=".12" stroke="#22c55e" stroke-opacity=".6"/>
    <circle cx="{W - 115}" cy="52" r="4.5" fill="#22c55e"/>
    <circle cx="{W - 115}" cy="52" r="4.5" fill="none" stroke="#22c55e" stroke-width="2">
      <animate attributeName="r" values="4.5;11" dur="1.8s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values=".9;0" dur="1.8s" repeatCount="indefinite"/></circle>
    <text class="mono" x="{W - 101}" y="57" font-size="13" font-weight="700" fill="#86efac">LIVE</text>
    <text class="mono" x="{W - 48}" y="90" font-size="12.5" fill="#94a3b8" text-anchor="end">{esc(updated)}</text>
    <text class="mono" x="{W - 48}" y="112" font-size="12.5" fill="#64748b" text-anchor="end">handle on the board: {GPUMODE_HANDLE}</text>
  </g>{''.join(body)}
  <text class="mono" x="48" y="590" font-size="12.5" fill="#64748b">hand-written CUDA/PTX · timed by GPU MODE's eval harness with cold L2 · source: gpumode.com public API</text>
</svg>
"""


# ---------------------------------------------------------------------- numbers
def svg_numbers(st, updated):
    W, H = 1200, 404
    g, p, o = st["github"], st["palomar"], st["orcid"]
    rank_txt = f"#{p['rank']} all-time ({p['rank_total']:,} results)" if p.get("rank") else "Lean 4 · machine-checked"
    if p.get("recent_mine") is not None and p.get("recent_n"):
        rank_txt += f" · {p['recent_mine']} of last {p['recent_n']}"
    tiles = [
        (g["fc_merged"], "PRs merged into DeepMind's repo", f"formal-conjectures · +{g['fc_open']} more in review"),
        (p["count"], "results on the Palomar registry", rank_txt),
        (g["oma_merged"], "PRs merged · open-math-agents", f"{OMA} · ★{kfmt(g['stars'].get(OMA))}"),
        (g["lean_repos"], "Lean 4 formalization repos", "Lean 4 + Mathlib · public on GitHub"),
        (o["dois"], "software DOIs (Zenodo)", f"ORCID {ORCID}"),
        (g["contributions_year"], "contributions in the last year", f"public + private work · {g['public_repos']} public repos"),
    ]
    tw, th, gx, gy, x0, y0 = 360, 118, 24, 22, 36, 122
    cells = []
    for i, (num, label, sub) in enumerate(tiles):
        cx = x0 + (i % 3) * (tw + gx)
        cy = y0 + (i // 3) * (th + gy)
        cells.append(f"""
    <g class="pop" style="animation-delay:{0.1 + i * 0.12:.2f}s">
      <rect x="{cx}" y="{cy}" width="{tw}" height="{th}" rx="16" fill="#0a1022" stroke="#334155" stroke-opacity=".75"/>
      <rect x="{cx}" y="{cy + 18}" width="4" height="{th - 36}" rx="2" fill="url(#acc)"/>
      <text class="sans" x="{cx + 26}" y="{cy + 56}" font-size="46" font-weight="800" letter-spacing="-1" fill="url(#numG)">{esc(f"{num:,}" if isinstance(num, int) else num)}</text>
      <text class="sans" x="{cx + 26}" y="{cy + 84}" font-size="16" font-weight="600" fill="#e2e8f0">{esc(label)}</text>
      <text class="mono" x="{cx + 26}" y="{cy + 104}" font-size="11.5" fill="#64748b">{esc(sub)}</text>
    </g>""")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img"
     aria-label="Open source and formal math by the numbers">
  <title>Open source × formal math, by the numbers</title>
  <style>{BASE_CSS}
    .pop{{animation:pop .8s cubic-bezier(.2,.8,.2,1) both}}
    @keyframes pop{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
  </style>{background(W, H, 24)}
  <defs>
    <linearGradient id="numG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#a78bfa"/></linearGradient>
    <linearGradient id="acc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5eead4"/><stop offset="1" stop-color="#f472b6"/></linearGradient>
  </defs>
  <text class="mono" x="40" y="58" font-size="13" letter-spacing="3" fill="#7dd3fc">OPEN SOURCE  ×  FORMAL MATH</text>
  <text class="sans" x="40" y="98" font-size="31" font-weight="800" fill="#f8fafc">By the numbers</text>
  <text class="mono" x="{W - 40}" y="58" font-size="12.5" fill="#94a3b8" text-anchor="end">{esc(updated)}</text>
  <text class="mono" x="{W - 40}" y="84" font-size="12.5" fill="#64748b" text-anchor="end">pulled from public APIs, not typed by hand</text>{''.join(cells)}
</svg>
"""


# ----------------------------------------------------------------------- README
def md_escape(s):
    return str(s).replace("|", "\\|")


def block_badges(st):
    b = sorted(st["gpumode"]["boards"], key=lambda x: (x["rank"], x["score_us"]))
    gpm = " · ".join(f"#{x['rank']} {x['name'].replace('_v2', '')}" for x in b)
    best = b[0]
    p, g = st["palomar"], st["github"]
    pal_msg = f"{p['count']} results" + (f" · #{p['rank']} all-time" if p.get("rank") else "")
    items = [
        (best["url"], "GPU MODE leaderboards", shield("GPU MODE", gpm, "f59e0b", logo="nvidia")),
        (f"https://github.com/{FC}/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged", "formal-conjectures merged PRs",
         shield("DeepMind formal-conjectures", f"{g['fc_merged']} PRs merged", "4f7cff")),
        (f"https://palomar-registry.org/?q={USER}", "Palomar registry", shield("Palomar registry", pal_msg, "8b5cf6")),
        (f"https://orcid.org/{ORCID}", "ORCID", shield("ORCID", ORCID, "a6ce39", logo="orcid")),
    ]
    return "\n".join(f'<a href="{u}"><img alt="{esc(a)}" src="{s}"></a>' for u, a, s in items)


def block_gpumode(st):
    rows = ["| Leaderboard | GPU | Rank | Time | Margin | Submission |", "|---|---|---|---|---|---|"]
    for b in st["gpumode"]["boards"]:
        margin = f"+{b['lead_us']:.3f} µs over #{b['rank'] + 1}" if b.get("lead_us") is not None else "—"
        rows.append(f"| [`{b['name']}`]({b['url']}) | NVIDIA {b['gpu']} | {ordinal_medal(b['rank'])} **#{b['rank']}** of {b['field']} "
                    f"| **{b['score_us']:.3f} µs** | {margin} | `#{b['submission_id']}` |")
    return "\n".join(rows)


def block_oss(st):
    g = st["github"]
    fcq = f"https://github.com/{FC}/pulls?q=is%3Apr+author%3A{USER}"
    omq = f"https://github.com/{OMA}/pulls?q=is%3Apr+author%3A{USER}"
    rows = ["| Repository | Contribution | Status |", "|---|---|---|",
            f"| [**{FC}**](https://github.com/{FC}) ★{kfmt(g['stars'].get(FC))} | Attach machine-checked Lean 4 proofs (via Palomar) to formalized conjecture statements "
            f"| ✅ [**{g['fc_merged']} merged**]({fcq}+is%3Amerged) · 🟡 [{g['fc_open']} in review]({fcq}+is%3Aopen) |",
            f"| [**{OMA}**](https://github.com/{OMA}) ★{kfmt(g['stars'].get(OMA))} | Proofs and shorter proofs for the open-problem registry "
            f"| ✅ [**{g['oma_merged']} merged**]({omq}+is%3Amerged) · 🟡 [{g['oma_open']} in review]({omq}+is%3Aopen) |"]
    for pr in g["watched_prs"]:
        if pr["state"] == "closed":
            continue  # closed without merge: not shown
        status = "✅ **merged**" if pr["state"] == "merged" else "🟡 in review"
        rows.append(f"| [**{pr['repo']}**](https://github.com/{pr['repo']}) ★{kfmt(pr['stars'])} | [#{pr['number']}]({pr['url']}) {md_escape(pr['title'])} | {status} |")
    return "\n".join(rows)


def block_deepmind(st):
    items = st["github"]["fc_merged_list"]
    out = [f"<details>\n<summary><b>All {len(items)} merged <code>{FC}</code> PRs</b></summary>\n",
           "| PR | Merged (UTC) | Change |", "|---|---|---|"]
    for it in items:
        out.append(f"| [#{it['number']}]({it['url']}) | {(it['merged_at'] or '')[:16].replace('T', ' ')} | {md_escape(it['title'])} |")
    out.append("\n</details>")
    return "\n".join(out)


def build_catalog(st, updated):
    p, o, g = st["palomar"], st["orcid"], st["github"]
    by_palomar = {v["palomar"]: v["doi"] for v in o["doi_links"].values() if v.get("palomar")}
    by_repo = {v["repo"].lower(): v["doi"] for v in o["doi_links"].values() if v.get("repo")}
    fc_by_palomar = {}
    for it in g["fc_merged_list"]:
        for pid in (g.get("fc_links") or {}).get(str(it["number"])) or []:
            fc_by_palomar[pid] = it
    rank = f" · **#{p['rank']} all-time** on Palomar by number of results (of {p['rank_total']:,})" if p.get("rank") else ""
    lines = [
        "# Lean 4 formalization catalog",
        "",
        "Every row is a Lean 4 + Mathlib formalization of a **published** theorem (or counterexample), machine-checked at a "
        "pinned commit and registered on the [Palomar registry](https://palomar-registry.org/). These are formalizations of "
        "results proved by the cited authors, not new mathematics.",
        "",
        f"**{p['count']} registered results**{rank} · **{o['dois']} software DOIs** on "
        f"[ORCID {ORCID}](https://orcid.org/{ORCID}) · generated from the Palomar, ORCID and Zenodo APIs · {updated}",
        "",
        "| # | Result | Lean 4 repo | Registry | Registered | DOI | DeepMind |",
        "|---:|---|---|---|---|---|---|",
    ]
    for i, e in enumerate(p["entries"], 1):
        repo = e.get("repo") or ""
        doi = by_palomar.get(e["id"]) or by_repo.get(repo.lower())
        doi_md = f"[{doi.split('/')[-1]}](https://doi.org/{doi})" if doi else ""
        repo_md = f"[{repo.split('/')[-1]}](https://github.com/{repo})" if repo else ""
        reg = f"[{e['id'].replace('PALOMAR-', '')}]({PALOMAR_WEB.format(id=e['id'], v=e['version'])})"
        fc = fc_by_palomar.get(e["id"])
        fc_md = f"✅ [#{fc['number']}]({fc['url']})" if fc else ""
        lines.append(f"| {i} | {md_escape(e['title'])} | {repo_md} | {reg} | {(e.get('published_at') or '')[:10]} | {doi_md} | {fc_md} |")
    lines += ["", f"## Linked from `{FC}`", "",
              "Merged PRs that attach one of the proofs above to the matching statement in Google DeepMind's formal-conjectures:", ""]
    for it in g["fc_merged_list"]:
        lines.append(f"- [#{it['number']}]({it['url']}) {it['title']}")
    lines += ["", f"<sub>Regenerated by [`scripts/build.py`](scripts/build.py). Back to [profile](README.md).</sub>", ""]
    return "\n".join(lines)


def replace_block(text, name, content):
    pat = re.compile(rf"(<!-- live:{name} -->)(.*?)(<!-- /live:{name} -->)", re.S)
    if not pat.search(text):
        print(f"warn: marker live:{name} missing", file=sys.stderr)
        return text
    inline = "\n" not in content and len(content) < 40
    sep = "" if inline else "\n"
    return pat.sub(lambda m: m.group(1) + sep + content + sep + m.group(3), text)


# ------------------------------------------------------------------------- main
def main():
    now = dt.datetime.now(KST).replace(microsecond=0)
    updated = now.strftime("updated %Y-%m-%d %H:%M KST")
    prev = {}
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH, encoding="utf-8") as f:
            prev = json.load(f)
    st = dict(prev)
    st.setdefault("sources", {})
    jobs = [
        ("gpumode", lambda: fetch_gpumode()),
        ("github", lambda: fetch_github(prev.get("github") or {})),
        ("palomar", lambda: fetch_palomar(prev.get("palomar") or {}, now)),
        ("orcid", lambda: fetch_orcid(prev.get("orcid") or {})),
    ]
    for name, fn in jobs:
        try:
            st[name] = fn()
            st["sources"][name] = {"ok": True, "at": now.isoformat()}
            print(f"ok   {name}")
        except Exception as e:
            st["sources"][name] = {"ok": False, "at": now.isoformat(), "error": repr(e)[:300],
                                   "last_ok": (prev.get("sources", {}).get(name) or {}).get("at")}
            print(f"FAIL {name}: {e!r}", file=sys.stderr)
            traceback.print_exc()
            if name not in prev:
                print(f"no previous {name} data to fall back to", file=sys.stderr)
                sys.exit(1)
    st["updated"] = now.isoformat()

    os.makedirs(os.path.join(ROOT, "assets"), exist_ok=True)
    os.makedirs(os.path.dirname(STATE_PATH), exist_ok=True)
    files = {
        "assets/hero.svg": svg_hero(st),
        "assets/podium.svg": svg_podium(st, updated),
        "assets/numbers.svg": svg_numbers(st, updated),
        "CATALOG.md": build_catalog(st, updated),
    }
    for rel, content in files.items():
        with open(os.path.join(ROOT, rel), "w", encoding="utf-8") as f:
            f.write(content)

    readme_path = os.path.join(ROOT, "README.md")
    with open(readme_path, encoding="utf-8") as f:
        readme = f.read()
    p = st["palomar"]
    readme = replace_block(readme, "badges", block_badges(st))
    readme = replace_block(readme, "gpumode", block_gpumode(st))
    readme = replace_block(readme, "oss", block_oss(st))
    readme = replace_block(readme, "deepmind", block_deepmind(st))
    readme = replace_block(readme, "palomar-count", str(p["count"]))
    readme = replace_block(readme, "updated", f"<sub>Live numbers {updated.replace('updated ', '')} · refreshed every 6 h by "
                                              f"<a href=\".github/workflows/refresh.yml\">a GitHub Action</a> from the GPU MODE, GitHub, "
                                              f"Palomar and ORCID public APIs.</sub>")
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(readme)
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()

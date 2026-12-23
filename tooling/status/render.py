import hashlib
import html
import json
from datetime import datetime, timezone

PUBLISHED_FIELDS = [
    "priority",
    "issue",
    "issue_state",
    "fork_pr_state",
    "upstream_issues",
    "upstream_pr",
    "upstream_pr_state",
    "fork_blocked_by",
    "upstream_blocked_by",
]

HEADERS = [
    "Priority",
    "Fork issue",
    "Fork issue status",
    "Fork PR status",
    "Upstream issue",
    "Upstream PR",
    "Upstream PR status",
    "Fork dependencies",
    "Upstream dependencies",
]


def readme_listed(row):
    return row["issue_state"] == "open" or row["upstream_pr_state"] in ("open", "draft", "approved", "changes requested")


def published(row):
    return {key: row[key] for key in PUBLISHED_FIELDS} | {"fork_pr": row["fork_pr"]}


def link(repo, number):
    if repo is None:
        return f"#{number}"
    return f"[#{number}](https://github.com/{repo}/issues/{number})"


def refs(numbers, repo=None):
    return ", ".join(link(repo, n) for n in numbers) if numbers else "none"


def cells(row, repos=None, readme=False):
    fork_status = row["fork_pr_state"] if readme else row["fork_pr_status"]
    upstream_status = row["upstream_pr_state"] if readme else row["upstream_pr_status"]
    fork = repos["fork"] if repos else None
    upstream = repos["upstream"] if repos else None
    return [
        "" if row["priority"] is None else str(row["priority"]),
        link(fork, row["issue"]) if row["issue"] else "none",
        row["issue_state"],
        (f"{link(fork, row['fork_pr'])} " if row["fork_pr"] else "") + fork_status,
        refs(row["upstream_issues"], upstream),
        link(upstream, row["upstream_pr"]) if row["upstream_pr"] else "none",
        upstream_status,
        refs(row["fork_blocked_by"], fork),
        refs(row["upstream_blocked_by"], upstream),
    ]


def markdown(rows, repos=None, readme=False):
    rows = [row for row in rows if readme_listed(row)] if readme else rows
    lines = ["| " + " | ".join(HEADERS) + " |", "|" + "---|" * len(HEADERS)]
    lines += ["| " + " | ".join(cells(row, repos, readme)) + " |" for row in rows]
    return "\n".join(lines) + "\n"


def document(rows):
    return json.dumps([published(row) for row in rows if readme_listed(row)], indent=2, sort_keys=True) + "\n"


def readme_status(row, committed):
    if not readme_listed(row):
        return "not listed"
    if committed is None:
        return "not generated"
    match = [entry for entry in committed if (entry["issue"], entry["fork_pr"], entry["upstream_pr"]) == (row["issue"], row["fork_pr"], row["upstream_pr"])]
    if not match:
        return "missing"
    return "current" if match[0] == published(row) else "stale"


STYLE = """
:root{--bg:#040912;--panel:#050b16;--panel2:#08111f;--line:rgba(64,160,255,.2);--text:#dbe7f7;--muted:#8ea3bf;--cyan:#45d8ff;--amber:#ffb020;--red:#ff3b5c;--green:#2cf5a0;--blue:#1e9bff}
*{box-sizing:border-box}
body{margin:0;padding:20px 24px;background:var(--bg);color:var(--text);font:13px/1.45 "Roboto Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
h1{margin:0 0 4px;font-size:18px;letter-spacing:.14em;text-transform:uppercase;color:#e8f1ff}
h1 span{color:var(--cyan)}
.meta{color:var(--muted);margin:0 0 14px}
.meta b{color:var(--amber)}
.bad{color:var(--red);font-weight:600}
.wrap{overflow:auto;border:1px solid var(--line);border-radius:10px;background:var(--panel);max-height:calc(100vh - 110px)}
table{border-collapse:collapse;width:100%}
th{position:sticky;top:0;background:var(--panel2);color:var(--cyan);font-weight:600;text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap;font-size:11px;letter-spacing:.06em;text-transform:uppercase}
td{padding:6px 10px;border-bottom:1px solid rgba(64,160,255,.08);white-space:nowrap}
tr:hover td{background:rgba(30,155,255,.08)}
a{color:var(--cyan);text-decoration:none}
a:hover{text-decoration:underline}
tr.owner td{background:rgba(255,176,32,.1)}
tr.owner td:first-child{box-shadow:inset 3px 0 var(--amber)}
tr.problem td:first-child{box-shadow:inset 3px 0 var(--red)}
tr.blocked td{color:var(--muted)}
.next-owner{color:var(--amber);font-weight:700}
.next-agent{color:var(--blue)}
.next-problem{color:var(--red);font-weight:700}
.next-blocked,.next-none{color:var(--muted)}
.next-cluster,.next-opener,.next-maintainer{color:var(--green)}
.ok{color:var(--green)}
.warn{color:var(--amber)}
.dim{color:var(--muted)}
.title{white-space:normal;min-width:260px;max-width:420px}
.sources{color:var(--muted);margin:0 0 10px}
.sources span{margin-right:14px;white-space:nowrap}
"""

SCRIPT = """
document.querySelectorAll('time[datetime]').forEach(function(t){
  var d=new Date(t.getAttribute('datetime'));
  if(isNaN(d))return;
  t.textContent=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Amsterdam',day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',timeZoneName:'short'}).format(d);
});
"""


POLL = """
(function(){
  var every=60000,timer=null,note=document.getElementById('refresh');
  var fmt=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Amsterdam',hour:'2-digit',minute:'2-digit',second:'2-digit',timeZoneName:'short'});
  function stamp(text){note.textContent=text;}
  function version(d){var m=d.querySelector('meta[name=page-version]');return m?m.getAttribute('content'):null;}
  function report(event,detail){
    var body=JSON.stringify(Object.assign({event:event,page_version:version(document),visible:!document.hidden,url:location.pathname},detail));
    try{
      if(navigator.sendBeacon){navigator.sendBeacon('/api/client-log',new Blob([body],{type:'application/json'}));}
      else{fetch('/api/client-log',{method:'POST',headers:{'Content-Type':'application/json'},body:body,keepalive:true});}
    }catch(e){}
  }
  function swap(doc){
    var parts=[['top','#top'],['banner','#banner'],['sources','#sources'],['wrap','.wrap']].map(function(p){
      return [document.querySelector(p[1]),doc.querySelector(p[1])];
    });
    var names=['top','banner','sources','wrap'];
    var missing=names.filter(function(n,i){return !parts[i][0]||!parts[i][1];});
    if(missing.length){
      var last=Number(sessionStorage.getItem('reloaded')||0);
      var reload=Date.now()-last>600000;
      report('refresh_page_mismatch',{missing:missing,in_tab:parts.map(function(p){return !!p[0];}),in_response:parts.map(function(p){return !!p[1];}),server_page_version:version(doc),reloading:reload});
      if(reload){sessionStorage.setItem('reloaded',String(Date.now()));location.reload();return false;}
      throw new Error('the server runs a different page version');
    }
    parts.forEach(function(p){p[0].innerHTML=p[1].innerHTML;});
    document.querySelectorAll('time[datetime]').forEach(format);
    return true;
  }
  function format(t){
    var d=new Date(t.getAttribute('datetime'));
    if(!isNaN(d))t.textContent=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Amsterdam',day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',timeZoneName:'short'}).format(d);
  }
  function refresh(){
    fetch('/',{cache:'no-store'}).then(function(r){
      if(!r.ok){report('refresh_http_error',{status:r.status});throw new Error(r.status);}
      return r.text();
    }).then(function(text){
      if(!swap(new DOMParser().parseFromString(text,'text/html')))return;
      stamp('Page checked '+fmt.format(new Date())+', refreshes every 60 s while this tab is visible.');
    }).catch(function(e){
      report('refresh_failed',{message:String(e&&e.message||e)});
      stamp('Refresh failed at '+fmt.format(new Date())+' ('+e.message+'). Showing the last good data.');
    });
  }
  function start(){if(!timer)timer=setInterval(refresh,every);}
  function stop(){clearInterval(timer);timer=null;}
  document.addEventListener('visibilitychange',function(){
    if(document.hidden){stop();}else{refresh();start();}
  });
  stamp('Refreshes every 60 s while this tab is visible.');
  if(!document.hidden)start();
})();
"""


def page_version():
    return hashlib.sha256((STYLE + SCRIPT + POLL).encode()).hexdigest()[:12]


def humanize(stamp):
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return stamp
    return moment.astimezone(timezone.utc).strftime("%-d %b %Y, %H:%M:%S UTC")


def html_link(repo, number):
    return f"<a href='https://github.com/{repo}/issues/{number}'>#{number}</a>"


def commits(row, upstream):
    review, head = row.get("upstream_review_commit"), row.get("upstream_head")
    if not review or not row["upstream_pr"]:
        return ""
    base = f"https://github.com/{upstream}/pull/{row['upstream_pr']}/commits"
    return f" <span class='dim'>(review on <a href='{base}/{review}'>{review[:7]}</a>, PR head <a href='{base}/{head}'>{head[:7]}</a>)</span>"


def html_refs(numbers, repo):
    return ", ".join(html_link(repo, n) for n in numbers) if numbers else "<span class='dim'>none</span>"


def tone(text):
    if text.startswith(("merged", "current")) or "verified" in text or text.endswith("approved"):
        return "ok"
    if "not passing" in text or "changes requested" in text or text in ("stale", "missing", "closed"):
        return "warn"
    if text in ("none", "not opened", "not generated", "not listed"):
        return "dim"
    return ""


def span(text):
    css = tone(text)
    return f"<span class='{css}'>{html.escape(text)}</span>" if css else html.escape(text)


def row_class(row):
    if row["next_owner"] == "Owner":
        return "owner"
    if row["problem"]:
        return "problem"
    if row["next_owner"] == "Blocked":
        return "blocked"
    return ""


def source_line(meta):
    parts = []
    for name, info in sorted(meta.get("sources", {}).items()):
        if info["ok"] is True:
            parts.append(f"<span class='ok'>{html.escape(name)} read <time datetime='{html.escape(info['read_at'])}'>{html.escape(humanize(info['read_at']))}</time></span>")
        elif info["ok"] is False:
            parts.append(f"<span class='bad'>{html.escape(name)} FAILED, rows may be stale: {html.escape(info['error'])}</span>")
        else:
            parts.append(f"<span class='warn'>{html.escape(name)} not read: {html.escape(info['error'])}</span>")
    return "".join(parts)


def coverage_line(meta):
    parts = []
    for name, info in meta.get("coverage", {}).items():
        css = "ok" if info["ok"] else "bad"
        parts.append(f"<span class='{css}'>{html.escape(name)}: GitHub {info['github']}, rows {info['rows']}</span>")
    return "".join(parts)


def coverage_warnings(meta):
    return [f"Missing from the table: {name}, GitHub reports {info['github']}, rows cover {info['rows']}." for name, info in meta.get("coverage", {}).items() if not info["ok"]]


def budget(meta):
    parts = [f"{name} {v['remaining']}/{v['limit']}" for name, v in sorted(meta.get("limits", {}).items())]
    return " &middot; GitHub budget left: " + ", ".join(parts) if parts else ""


def page(rows, committed, meta):
    fork, upstream = meta["fork"], meta["upstream"]
    waiting = [r for r in rows if r["next_owner"] == "Owner"]
    head = "".join(f"<th>{html.escape(h)}</th>" for h in ["Title", "Project"] + HEADERS + ["README", "Next"])
    body = []
    for row in rows:
        others = [n for n in row["fork_prs"] if n != row["fork_pr"]]
        fork_pr = (html_link(fork, row["fork_pr"]) + " " if row["fork_pr"] else "") + span(row["fork_pr_status"])
        if others:
            fork_pr += " <span class='dim'>(also " + ", ".join(f"<a href='https://github.com/{fork}/pull/{n}'>#{n}</a>" for n in others) + ")</span>"
        values = [
            f"<span class='title'>{html.escape(row['title'] or '')}</span>",
            span("yes") if row["in_project"] else "<span class='warn'>no</span>",
            "" if row["priority"] is None else str(row["priority"]),
            html_link(fork, row["issue"]) if row["issue"] else "<span class='dim'>none</span>",
            span(row["issue_state"]),
            fork_pr,
            html_refs(row["upstream_issues"], upstream),
            html_link(upstream, row["upstream_pr"]) if row["upstream_pr"] else "<span class='dim'>none</span>",
            span(row["upstream_pr_status"]) + commits(row, upstream),
            html_refs(row["fork_blocked_by"], fork),
            html_refs(row["upstream_blocked_by"], upstream),
            span(readme_status(row, committed)),
            f"<span class='next-{'problem' if row['problem'] else row['next_owner'].lower()}'>{html.escape(row['next_owner'])}</span>: {html.escape(row['next'])}",
        ]
        body.append(f"<tr class='{row_class(row)}'>" + "".join(f"<td>{v}</td>" for v in values) + "</tr>")
    banner = "".join(f"<p class='bad'>{html.escape(w)}</p>" for w in meta.get("warnings", []) + coverage_warnings(meta))
    stamp = meta["generated_at"]
    return (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Fork status</title>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<meta name='color-scheme' content='dark'><link rel='icon' href='/favicon.ico'>"
        f"<meta name='page-version' content='{page_version()}'>"
        f"<style>{STYLE}</style></head><body><div id='top'><h1>Shadow<span>Broker</span> C2 fork status</h1>"
        f"<p class='meta'>Live as of <time datetime='{html.escape(stamp)}'>{html.escape(humanize(stamp))}</time>. "
        f"Waiting on you: <b>{len(waiting)}</b>. {len(rows)} rows.{budget(meta)}</p></div>"
        f"<div id='banner'>{banner}</div><div class='sources' id='sources'>{source_line(meta)}<br>{coverage_line(meta)}</div><div class='wrap'><table><tr>{head}</tr>{''.join(body)}</table></div>"
        "<p class='meta' id='refresh'></p>"
        f"<script>{SCRIPT}{POLL}</script></body></html>"
    )

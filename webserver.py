"""webserver.py - read-only browser view of the archive (Phase 5).

Anyone on the office network can search the archive and open documents that are NOT marked
confidential. Nothing can be changed from the browser: every request except GET/HEAD is refused,
the database connection is read-only, and every page goes through the Archive.public_* methods,
which never return confidential or deleted documents. Never expose this to the internet.

Use:  webserver.autostart(data_dir, archive)      (called by app.py)
      webserver.manager.start(data_dir, port)     (called by the Browser view dialog)
"""
import base64
import logging
import math
import mimetypes
import socket
import threading
from urllib.parse import urlencode

from flask import Flask, Response, abort, render_template_string, request, send_file, url_for
from markupsafe import Markup

import services
from ui import theme

log = logging.getLogger("archive")

PAGE_SIZE = 50
SORTS = {"added_desc": "Newest added", "added_asc": "Oldest added", "name": "Name", "date_desc": "Document date"}
# Shown inside the browser; everything else is offered as a download so a stored .html/.svg file can never run.
INLINE_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp"}
# 1x1 transparent PNG: sent for every document that has no thumbnail (and for hidden ones, so nothing is revealed)
PLACEHOLDER_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
CSP = ("default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; "
       "base-uri 'none'; frame-ancestors 'none'")

THUMB_LARGE = 480      # px; the document page preview. Only this size and the default are ever made.

# Colours come from ui/theme.py so the browser view and the desktop app always match.
STYLE = f"""
 :root{{--accent:{theme.ACCENT};--accent-hover:{theme.ACCENT_HOVER};--soft:{theme.ACCENT_SOFT};--soft2:{theme.ACCENT_SOFT_2};
  --bg:{theme.BG};--surface:{theme.SURFACE};--side:{theme.SIDEBAR};--border:{theme.BORDER};--border2:{theme.BORDER_STRONG};
  --text:{theme.TEXT};--muted:{theme.MUTED};--stripe:{theme.STRIPE}}}
 *{{box-sizing:border-box}}
 body{{font-family:"Segoe UI",system-ui,-apple-system,Arial,sans-serif;font-size:15px;margin:0;background:var(--bg);color:var(--text);line-height:1.45}}
 a{{color:var(--accent)}} a:hover{{color:var(--accent-hover)}}
 :focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
 .top{{background:var(--surface);border-bottom:1px solid var(--border)}}
 .wrap{{max-width:1280px;margin:0 auto;padding:0 18px}}
 .top .wrap{{display:flex;align-items:center;gap:12px;min-height:56px}}
 .brand{{display:flex;align-items:center;gap:10px;font-weight:600;font-size:17px;color:var(--text);text-decoration:none}}
 .logo{{width:26px;height:26px;border-radius:6px;background:var(--accent);display:inline-block;position:relative}}
 .logo::after{{content:"";position:absolute;left:7px;right:7px;top:8px;height:10px;border:2px solid #fff;border-top-width:4px;border-radius:1px}}
 .pill{{margin-left:auto;font-size:13px;color:var(--muted);border:1px solid var(--border);border-radius:999px;padding:3px 10px;background:var(--side)}}
 .layout{{display:flex;flex-wrap:wrap;gap:22px;padding:20px 0 40px;align-items:flex-start}}
 .side{{flex:0 1 240px;min-width:200px;background:var(--side);border:1px solid var(--border);border-radius:10px;padding:10px}}
 .content{{flex:999 1 560px;min-width:0;display:flex;flex-direction:column;gap:14px}}
 .side h3{{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);margin:16px 10px 6px}}
 .nav,.tag{{display:flex;align-items:center;gap:9px;padding:7px 10px;border-radius:6px;color:var(--text);text-decoration:none;min-height:36px}}
 .nav:hover,.tag:hover{{background:#e9eef5;color:var(--text)}}
 .nav.on{{background:var(--soft2);color:var(--accent-hover);font-weight:600}}
 .nav span,.tag span{{margin-left:auto;font-size:13px;color:var(--muted);font-weight:400}}
 .dot{{width:9px;height:9px;border-radius:2px;flex:none;display:inline-block}}
 .box{{width:15px;height:15px;border:1.5px solid var(--border2);border-radius:3px;flex:none;background:var(--surface);position:relative}}
 .tag.on .box{{background:var(--accent);border-color:var(--accent)}}
 .tag.on .box::after{{content:"";position:absolute;left:4px;top:1px;width:4px;height:8px;border:solid #fff;border-width:0 2px 2px 0;transform:rotate(45deg)}}
 .card{{background:var(--surface);border:1px solid var(--border);border-radius:10px}}
 form.search{{display:flex;flex-wrap:wrap;gap:10px;padding:12px}}
 form.search input[type=search]{{flex:1 1 260px;min-height:42px;padding:0 12px;font:inherit;border:1px solid var(--border2);border-radius:8px}}
 form.search select{{min-height:42px;padding:0 10px;font:inherit;border:1px solid var(--border2);border-radius:8px;background:var(--surface);color:inherit}}
 .btn{{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:42px;padding:0 18px;border-radius:8px;
   border:1px solid var(--border2);background:var(--surface);color:var(--text);font:inherit;font-weight:600;text-decoration:none;cursor:pointer}}
 .btn:hover{{background:#f1f4f8;color:var(--text)}}
 .btn.primary{{background:var(--accent);border-color:var(--accent);color:#fff}} .btn.primary:hover{{background:var(--accent-hover)}}
 .head{{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}}
 h1{{font-size:22px;margin:0;font-weight:600}}
 .muted{{color:var(--muted);font-size:14px}}
 .chips{{display:flex;flex-wrap:wrap;gap:6px;align-items:center}}
 .chip{{display:inline-flex;align-items:center;gap:6px;min-height:30px;padding:0 12px;border:1px solid #b9cbe0;border-radius:999px;
   background:#e8f0f9;color:var(--accent-hover);text-decoration:none;font-size:14px}}
 .chip:hover{{background:#d7e5f4}}
 .clear{{font-size:14px;padding:4px 6px}}
 .tagchip{{display:inline-block;background:#eef1f5;border-radius:999px;padding:1px 9px;font-size:13px;color:#36414f;margin:1px 3px 1px 0;text-decoration:none}}
 .tablebox{{overflow-x:auto}}
 table.list{{width:100%;border-collapse:separate;border-spacing:0}}
 table.list th{{text-align:left;font-size:13px;font-weight:600;color:#4a5563;background:#f6f8fa;padding:10px 12px;border-bottom:1px solid var(--border)}}
 table.list th:first-child{{border-top-left-radius:10px}} table.list th:last-child{{border-top-right-radius:10px}}
 table.list td{{padding:10px 12px;border-bottom:1px solid #edf0f3;vertical-align:middle}}
 table.list tr:last-child td{{border-bottom:0}}
 table.list tr:hover td{{background:#f4f7fb}}
 .name{{font-weight:600;text-decoration:none;color:var(--text)}} .name:hover{{color:var(--accent);text-decoration:underline}}
 .sub{{font-size:13px;color:var(--muted)}}
 .thumb{{width:44px;height:56px;object-fit:contain;background:var(--stripe);border:1px solid var(--border);border-radius:3px;display:block}}
 .pager{{display:flex;gap:12px;align-items:center;justify-content:center}}
 .empty{{padding:48px 20px;text-align:center}}
 .doc{{display:flex;flex-wrap:wrap;gap:22px;padding:20px 0 40px;align-items:flex-start}}
 .doc .preview{{flex:1 1 320px;max-width:460px;padding:16px;background:var(--surface);border:1px solid var(--border);border-radius:10px;text-align:center}}
 .doc .preview img{{max-width:100%;height:auto;background:var(--bg);border-radius:4px}}
 .doc .info{{flex:999 1 420px;min-width:0;display:flex;flex-direction:column;gap:16px}}
 .badge{{display:inline-flex;align-items:center;gap:7px;background:var(--surface);border:1px solid var(--border);border-radius:6px;padding:3px 10px;font-size:13px;font-weight:600}}
 .actions{{display:flex;gap:10px;flex-wrap:wrap}}
 dl.facts{{display:grid;grid-template-columns:max-content 1fr;gap:8px 22px;padding:16px 18px;margin:0}}
 dl.facts dt{{color:var(--muted)}} dl.facts dd{{margin:0;font-weight:500;min-width:0;overflow-wrap:anywhere}}
 .section{{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted);font-weight:700;margin:0 0 6px}}
 .notes{{white-space:pre-wrap;padding:14px 18px;margin:0}}
 ul.files{{list-style:none;margin:0;padding:0}}
 ul.files li{{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;padding:12px 18px;border-bottom:1px solid #edf0f3}}
 ul.files li:last-child{{border-bottom:0}}
 ul.files .fname{{font-weight:600;overflow-wrap:anywhere}}
 ul.files .links{{margin-left:auto;display:flex;gap:12px}}
 .sr{{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}}
 @media (max-width:700px){{.hide-small{{display:none}} .side{{flex-basis:100%;order:2}} .content{{order:1}} .pill{{display:none}}}}
"""

LAYOUT = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }}</title>
<style>{{ style }}</style></head><body>
<header class="top"><div class="wrap">
 <a class="brand" href="/"><span class="logo" aria-hidden="true"></span>{{ site_name }}</a>
 <span class="pill">Read-only view</span>
</div></header>
<div class="wrap">{{ body }}</div></body></html>"""

INDEX = """
<div class="layout">
<nav class="side" aria-label="Filters">
 <a class="nav{% if not (q or type_id or tags) %} on{% endif %}" href="{{ url_for('index') }}">All documents <span>{{ all_total }}</span></a>
 {% if types %}<h3>Document types</h3>
 {% for t in types %}<a class="nav{% if t.on %} on{% endif %}" href="{{ t.href }}"{% if t.on %} aria-current="true"{% endif %}><i class="dot" style="background:{{ t.colour }}"></i>{{ t.name }} <span>{{ t.doc_count }}</span></a>{% endfor %}{% endif %}
 {% if tag_links %}<h3>Tags</h3>
 {% for t in tag_links %}<a class="tag{% if t.on %} on{% endif %}" href="{{ t.href }}"><i class="box"></i>{{ t.name }}{% if t.on %}<em class="sr"> (selected)</em>{% endif %} <span>{{ t.count }}</span></a>{% endfor %}{% endif %}
</nav>
<main class="content">
 <form class="search card" method="get" action="/" role="search">
  <input type="search" name="q" value="{{ q }}" placeholder="Search names, references, tags and text inside scans" aria-label="Search" autofocus>
  {% if type_id %}<input type="hidden" name="type" value="{{ type_id }}">{% endif %}
  {% for tg in tags %}<input type="hidden" name="tag" value="{{ tg }}">{% endfor %}
  <select name="sort" aria-label="Sort">{% for k, label in sorts %}<option value="{{ k }}"{% if k == sort %} selected{% endif %}>{{ label }}</option>{% endfor %}</select>
  <button class="btn primary" type="submit">Search</button>
 </form>
 <div class="head"><h1>{{ heading }}</h1><span class="muted">Showing {{ first }}-{{ last }} of {{ total }}</span></div>
 {% if chips %}<div class="chips">{% for c in chips %}<a class="chip" href="{{ c.href }}">{{ c.label }} <span aria-hidden="true">&#x2715;</span><span class="sr"> (remove)</span></a>{% endfor %}
  <a class="clear" href="{{ url_for('index') }}">Clear all</a></div>{% endif %}
 {% if results %}
 <div class="card tablebox"><table class="list">
  <thead><tr><th style="width:64px"><span class="sr">Preview</span></th><th>Name</th><th class="hide-small">Type</th>
   <th class="hide-small">Doc date</th><th class="hide-small">Tags</th></tr></thead>
  <tbody>{% for r in results %}<tr>
   <td><a href="{{ url_for('document', doc_id=r.id) }}" tabindex="-1" aria-hidden="true"><img class="thumb" alt="" loading="lazy" src="{{ url_for('thumb', doc_id=r.id) }}"></a></td>
   <td><a class="name" href="{{ url_for('document', doc_id=r.id) }}">{{ r.name }}</a>
    <div class="sub">{% if r.ref %}Ref {{ r.ref }}{% endif %}{% if r.ref and r.file_count > 1 %} &middot; {% endif %}{% if r.file_count > 1 %}{{ r.file_count }} files{% endif %}</div></td>
   <td class="hide-small">{% if r.type_name %}<i class="dot" style="background:{{ r.colour }}"></i> {{ r.type_name }}{% endif %}</td>
   <td class="hide-small">{{ r.doc_date or '' }}</td>
   <td class="hide-small">{% for t in r.tags %}<span class="tagchip">{{ t }}</span>{% endfor %}</td></tr>{% endfor %}</tbody>
 </table></div>
 {% if pages > 1 %}<div class="pager">
  {% if prev_href %}<a class="btn" href="{{ prev_href }}">&larr; Previous</a>{% endif %}
  <span class="muted">Page {{ page }} of {{ pages }}</span>
  {% if next_href %}<a class="btn" href="{{ next_href }}">Next &rarr;</a>{% endif %}
 </div>{% endif %}
 {% else %}<div class="card empty"><h2 style="margin:0 0 6px;font-size:18px">No documents found</h2>
  <p class="muted" style="margin:0">Try fewer words or filters{% if q or type_id or tags %}, or <a href="{{ url_for('index') }}">clear all filters</a>{% endif %}.</p></div>{% endif %}
</main>
</div>
"""

DOCUMENT = """
<p style="margin:18px 0 0"><a href="{{ url_for('index') }}">&larr; Back to search</a></p>
<div class="doc">
 <div class="preview">
  {% if main %}<a href="{{ url_for('document_file', doc_id=d.id, file_id=main.id) }}">{% endif %}
  <img alt="First page of {{ d.name }}" src="{{ url_for('thumb', doc_id=d.id, size='l') }}" width="420">
  {% if main %}</a>{% endif %}
 </div>
 <div class="info">
  <div><h1>{{ d.name }}</h1>
   <div style="margin-top:8px"><span class="badge">{% if d.type_name %}<i class="dot" style="background:{{ colour }}"></i>{{ d.type_name }}{% else %}No type{% endif %}</span></div></div>
  {% if main %}<div class="actions">
   <a class="btn primary" href="{{ url_for('document_file', doc_id=d.id, file_id=main.id) }}">View</a>
   <a class="btn" href="{{ url_for('document_file', doc_id=d.id, file_id=main.id, download=1) }}">Download</a>
  </div>{% endif %}
  <dl class="facts card">
   {% if d.doc_date %}<dt>Document date</dt><dd>{{ d.doc_date }}</dd>{% endif %}
   {% for f in d.fields %}<dt>{{ f.label }}</dt><dd>{{ f.value }}</dd>{% endfor %}
   <dt>Added</dt><dd>{{ d.date_added[:16]|replace('T', ' ') }}</dd>
  </dl>
  {% if d.tags %}<div><p class="section">Tags</p>
   {% for t in d.tags %}<a class="chip" href="{{ url_for('index', tag=t) }}">{{ t }}</a> {% endfor %}</div>{% endif %}
  {% if d.notes %}<div><p class="section">Notes</p><p class="notes card">{{ d.notes }}</p></div>{% endif %}
  <div><p class="section">Files</p>
  <ul class="files card">
  {% for f in d.files %}<li><span class="fname">{{ f.name }}</span> <span class="muted">{{ f.size_bytes|filesize }}</span>
   <span class="links">{% if f.exists %}
    {% if f.can_view %}<a href="{{ url_for('document_file', doc_id=d.id, file_id=f.id) }}">View</a>{% endif %}
    <a href="{{ url_for('document_file', doc_id=d.id, file_id=f.id, download=1) }}">Download</a>
   {% else %}<span class="muted">File not found on the archive PC</span>{% endif %}</span></li>
  {% endfor %}
  </ul></div>
 </div>
</div>
"""


def _filesize(n):
    n = float(n or 0)
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{int(n)} bytes" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024


def create_app(data_dir):
    app = Flask(__name__)
    app.jinja_env.filters["filesize"] = _filesize
    local = threading.local()

    def archive():
        """One read-only Archive (own database connection) per server thread."""
        arc = getattr(local, "arc", None)
        if arc is None:
            arc = local.arc = services.Archive(data_dir, read_only=True)
        return arc

    def page(title, template, **ctx):
        body = Markup(render_template_string(template, **ctx))
        office = (archive().get_setting("office_name", "") or "").strip()
        site = f"{office} \u00b7 Document Archive" if office else "Office Document Archive"
        return render_template_string(LAYOUT, title=title, body=body, style=Markup(STYLE), site_name=site)

    @app.before_request
    def read_only_guard():
        if request.method not in ("GET", "HEAD"):
            abort(405)

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        if resp.mimetype == "text/html":
            resp.headers["Content-Security-Policy"] = CSP
        return resp

    @app.get("/")
    def index():
        arc = archive()
        q = request.args.get("q", "").strip()[:200]
        tags = [t.strip() for t in request.args.getlist("tag") if t.strip()][:10]
        sort = request.args.get("sort")
        sort = sort if sort in SORTS else "added_desc"
        type_id = request.args.get("type", type=int)
        pg = max(request.args.get("page", 1, type=int), 1)
        res = arc.public_search(query=q, type_id=type_id, tags=tags, sort=sort,
                                limit=PAGE_SIZE, offset=(pg - 1) * PAGE_SIZE)
        total = res["total"]
        pages = max(math.ceil(total / PAGE_SIZE), 1)

        def link(**over):
            params = {"q": q, "type": type_id, "sort": sort, "tag": tags, "page": None}
            params.update(over)
            return url_for("index", **{k: v for k, v in params.items() if v not in (None, "", [])})

        chosen = {t.casefold() for t in tags}
        tag_links = []
        for t in arc.public_tags():
            on = t["name"].casefold() in chosen
            new = [x for x in tags if x.casefold() != t["name"].casefold()] if on else tags + [t["name"]]
            tag_links.append({"name": t["name"], "count": t["count"], "on": on, "href": link(tag=new)})
        types = []
        for t in arc.public_types():
            on = t["id"] == type_id
            types.append(dict(t, on=on, colour=theme.type_colour(t["id"]), href=link(type=None if on else t["id"])))
        type_name = next((t["name"] for t in types if t["on"]), None)
        for r in res["results"]:
            r["colour"] = theme.type_colour(r.get("type_id"))
        chips = []
        if q:
            chips.append({"label": f"Search: \u201c{q}\u201d", "href": link(q=None)})
        if type_name:
            chips.append({"label": f"Type: {type_name}", "href": link(type=None)})
        for tg in tags:
            chips.append({"label": f"Tag: {tg}", "href": link(tag=[x for x in tags if x != tg])})
        heading = type_name or ("Search results" if (q or tags) else "All documents")
        all_total = total if not (q or type_id or tags) else arc.public_search(limit=1)["total"]
        first = (pg - 1) * PAGE_SIZE + 1 if res["results"] else 0
        return page("Office Document Archive", INDEX, q=q, tags=tags, sort=sort, sorts=list(SORTS.items()),
                    type_id=type_id, types=types, tag_links=tag_links, results=res["results"],
                    chips=chips, heading=heading, all_total=all_total,
                    total=total, first=first, last=first + len(res["results"]) - 1 if first else 0,
                    page=pg, pages=pages,
                    prev_href=link(page=pg - 1) if pg > 1 else None,
                    next_href=link(page=pg + 1) if pg < pages else None)

    @app.get("/doc/<int:doc_id>")
    def document(doc_id):
        d = archive().public_document(doc_id)
        if d is None:
            abort(404)
        for f in d["files"]:
            f["can_view"] = _ext(f["name"]) in INLINE_TYPES
        main = next((f for f in d["files"] if f["exists"] and f["can_view"]), None)
        type_id = next((t["id"] for t in archive().public_types() if t["name"] == d["type_name"]), None)
        return page(d["name"], DOCUMENT, d=d, main=main, colour=theme.type_colour(type_id))

    @app.get("/doc/<int:doc_id>/file/<int:file_id>")
    def document_file(doc_id, file_id):
        info = archive().public_file(doc_id, file_id)
        if info is None:
            abort(404)
        path = info["path"]
        ext = path.suffix.lower()
        inline = ext in INLINE_TYPES and not request.args.get("download")
        mime = INLINE_TYPES.get(ext) or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        return send_file(str(path), mimetype=mime, as_attachment=not inline,
                         download_name=info["name"] or path.name, conditional=True)

    @app.get("/thumb/<int:doc_id>")
    def thumb(doc_id):
        size = THUMB_LARGE if request.args.get("size") == "l" else services.Archive.THUMB_SIZE
        path = archive().public_thumbnail(doc_id, size)
        if path is None:
            return Response(PLACEHOLDER_PNG, mimetype="image/png", headers={"Cache-Control": "no-cache"})
        return send_file(str(path), mimetype="image/png", max_age=3600)

    return app


def _ext(name):
    name = str(name or "")
    return name[name.rfind("."):].lower() if "." in name else ""


# ---------------------------------------------------------------- running the server
def _check_port_free(host, port):
    """Plain bind test. (waitress sets SO_REUSEADDR, which on Windows would let a second server
    share a port that is already in use, so a busy port must be caught here.)"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((host, port))


def lan_addresses():
    """This PC's IPv4 addresses on the office network (for 'open this address on another PC')."""
    found = []
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not ip.startswith(("127.", "169.254.")) and ip not in found:
                found.append(ip)
    except OSError:
        pass
    return found


class WebServer:
    def __init__(self):
        self.server = None
        self.thread = None
        self.port = None

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self, data_dir, port, host="0.0.0.0"):
        """Start serving in a background thread. Raises OSError if the port is already in use."""
        if self.running:
            return
        from waitress import create_server
        port = int(port)
        _check_port_free(host, port)
        server = create_server(create_app(data_dir), host=host, port=port, threads=4, ident="archive")
        thread = threading.Thread(target=server.run, name="archive-web", daemon=True)
        thread.start()
        self.server, self.thread, self.port = server, thread, port
        log.info("Browser view started on %s:%s", host, port)

    def stop(self):
        if self.server is not None:
            try:
                self.server.close()
            except Exception:
                log.exception("closing the browser view failed")
        if self.thread is not None:
            self.thread.join(timeout=3)
        if not self.running:
            self.server = self.thread = self.port = None

    def urls(self):
        if not self.running:
            return []
        return [f"http://{ip}:{self.port}/" for ip in lan_addresses()] or [f"http://localhost:{self.port}/"]


manager = WebServer()


def autostart(data_dir, archive, host="0.0.0.0"):
    """Start the browser view at app start-up when it is switched on. Never raises.
    Returns (running, message)."""
    cfg = archive.web_settings()
    if not cfg["enabled"]:
        return False, "Browser view is off."
    try:
        manager.start(data_dir, cfg["port"], host=host)
    except OSError as e:
        log.warning("Browser view could not start: %s", e)
        return False, f"Browser view could not start: port {cfg['port']} may already be in use. ({e})"
    except Exception as e:
        log.exception("Browser view could not start")
        return False, f"Browser view could not start: {e}"
    return True, "Browser view running at " + " or ".join(manager.urls())

"""Fetch verified arXiv metadata and emit BibTeX entries (no citations from memory).
Usage: python scripts/arxiv_bib.py key=arxivid [key=arxivid ...] > out.bib"""
import sys
import time
import urllib.request
try:
    import defusedxml.ElementTree as ET
except ImportError:  # trusted endpoint (export.arxiv.org); stdlib parser as fallback
    import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom", "ax": "http://arxiv.org/schemas/atom"}


def fetch(ids):
    url = "https://export.arxiv.org/api/query?id_list=" + ",".join(ids) + "&max_results=" + str(len(ids))
    req = urllib.request.Request(url, headers={"User-Agent": "n2s-bib/0.1 (research citation check)"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return ET.fromstring(r.read())
        except Exception as e:  # noqa: BLE001
            print(f"% retry {attempt}: {e}", file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("arXiv API unavailable")


def main():
    pairs = [a.split("=", 1) for a in sys.argv[1:]]
    root = fetch([p[1] for p in pairs])
    entries = root.findall("a:entry", NS)
    byid = {}
    for e in entries:
        aid = e.find("a:id", NS).text.rsplit("/", 1)[-1]
        byid[aid.split("v")[0]] = e
    for key, aid in pairs:
        e = byid.get(aid)
        if e is None:
            print(f"% NOT FOUND: {key}={aid}")
            continue
        title = " ".join(e.find("a:title", NS).text.split())
        authors = [a.find("a:name", NS).text for a in e.findall("a:author", NS)]
        year = e.find("a:published", NS).text[:4]
        jref = e.find("ax:journal_ref", NS)
        comment = e.find("ax:comment", NS)
        auth = " and ".join(authors[:6]) + (" and others" if len(authors) > 6 else "")
        note = f"arXiv:{aid}"
        print(f"@misc{{{key},\n  title  = {{{{{title}}}}},\n  author = {{{auth}}},\n  year   = {{{year}}},\n  note   = {{{note}}}"
              + (f",\n  journalref = {{{' '.join(jref.text.split())}}}" if jref is not None else "")
              + (f",\n  comment = {{{' '.join(comment.text.split())[:120]}}}" if comment is not None else "")
              + "\n}\n")
        time.sleep(0.2)


if __name__ == "__main__":
    main()

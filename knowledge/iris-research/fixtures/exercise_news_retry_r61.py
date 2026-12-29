"""Local existing Python worker execution with synthetic claim rows and transport.
The real append-only file ledger is used in place of remote owner; no DB/network.
"""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import types
from unittest.mock import patch
from xml.sax.saxutils import escape

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
os.environ.clear()
os.environ["IRIS_STORAGE_BACKEND"] = "postgres"
# The candidate worker's import requires psycopg, unavailable here; this stub
# is never asked to connect. File ledger is deliberate local substitute.
fake = types.ModuleType("psycopg")
fake.connect = lambda *args, **kw: (_ for _ in ()).throw(AssertionError("DB must not be contacted"))
rows = types.ModuleType("psycopg.rows")
rows.dict_row = object()
sys.modules["psycopg"] = fake
sys.modules["psycopg.rows"] = rows
from iris_core_runtime import autonomous, news
from iris_core_runtime.evidence import EvidenceLedger

sources = list(news.NEWS_FEEDS)
urls_to_names = {v:k for k,v in news.NEWS_FEEDS.items()}
job = {"id": 1, "job_key": "sample-cycle", "job_type": "news_collect", "scope_id": "lab",
       "payload": {"max_items_per_feed": 10}, "attempts": 1, "status": "running", "result": {}}
calls = []
failed = set()
class FeedResponse:
    status = 200
    def __init__(self, name): self.name = name
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self, limit):
        uri = "https://synthetic.invalid/item/" + str(sources.index(self.name))
        return f"<rss><channel><item><title>{escape(self.name)}</title><link>{uri}</link></item></channel></rss>".encode()
def open_feed(request, timeout):
    name = urls_to_names[request.full_url]
    calls.append(name)
    if name in failed: raise TimeoutError("synthetic feed unavailable")
    return FeedResponse(name)

def run(worker, attempt_job, fail_names):
    calls.clear(); failed.clear(); failed.update(fail_names)
    returned = worker.execute(attempt_job)
    return returned, list(calls)

with tempfile.TemporaryDirectory(prefix="iris-news-r61-") as td:
    ledger = EvidenceLedger(Path(td))
    worker = autonomous.AutonomousWorker("synthetic-private-owner", "lab")
    with patch.object(autonomous, "PostgresEvidenceLedger", lambda *_: ledger), patch.object(news.urllib.request, "urlopen", open_feed):
        first, requests1 = run(worker, job, sources[1:3])
        assert requests1 == sources
        assert first["status"] == "recovery_pending" and first["new_items"] == 3
        assert first["recovery"]["failed_sources"] == sources[1:3]
        second_job = {**job, "status":"recovering", "attempts":2, "result":copy.deepcopy(first)}
        second, requests2 = run(worker, second_job, [sources[2]])
        assert requests2 == sources[1:3]
        assert second["status"] == "recovery_pending" and second["new_items"] == 4
        assert second["attempt_new_items"] == 1 and second["reused_prior_attempt"] == 1
        assert second["recovery"]["failed_sources"] == [sources[2]]
        third_job = {**job, "status":"recovering", "attempts":3, "result":copy.deepcopy(second)}
        third, requests3 = run(worker, third_job, [])
        assert requests3 == [sources[2]]
        assert third["status"] == "collected" and third["new_items"] == 5
        assert third["attempt_new_items"] == 1 and third["reused_prior_attempt"] == 2
        assert ledger.verify()["valid"] and ledger.verify()["entries"] == 5
        assert first["new_items"] == 3 and second["new_items"] == 4
        assert set(third["feeds"]) == set(sources) and all(v == 1 for v in third["feeds"].values())
        # Previous attempt is valid only for the same job, attempt, catalog and
        # coherent failure list. A stale lease result is not a fresh completion.
        mismarked = copy.deepcopy(first); mismarked["news_attempt"]["catalog"][sources[0]] = "https://synthetic.invalid/different"
        wrong_failed = copy.deepcopy(first); wrong_failed["recovery"]["failed_sources"] = ["outside-allowlist"]
        assert news._prior_news_result({**second_job,"job_key":"other"},10) is None
        assert news._prior_news_result({**second_job,"attempts":3},10) is None
        assert news._prior_news_result({**second_job,"result":mismarked},10) is None
        assert news._prior_news_result({**second_job,"result":wrong_failed},10) is None
        assert news._prior_news_result(second_job,11) is None
        # The next regular cycle remains full coverage, independent of prior recovery.
        fresh, requests4 = run(worker,{**job,"id":2,"job_key":"new-cycle"},[])
        assert requests4 == sources and fresh["reused_prior_attempt"] is None
        assert fresh["new_items"] == 0 and ledger.verify()["entries"] == 5
        # Unassociated previous marker falls back to original complete feed work,
        # not a fabricated completed result or a new operation.
        fallback, requests5 = run(worker,{**second_job,"result":mismarked},[])
        assert requests5 == sources and fallback["reused_prior_attempt"] is None
    print(json.dumps({"classification":"ACTUAL_PYTHON_WORKER_LOCAL_LEDGER_SYNTHETIC_TRANSPORT_AND_CLAIMS",
        "request_counts":[len(requests1),len(requests2),len(requests3)],
        "cumulative_items":[first["new_items"],second["new_items"],third["new_items"]],
        "new_items_by_attempt":[first["attempt_new_items"],second["attempt_new_items"],third["attempt_new_items"]],
        "job_statuses":[first["status"],second["status"],third["status"]],
        "ledger_events":ledger.verify()["entries"],"independent_next_cycle_requests":len(requests4),
        "unassociated_fallback_requests":len(requests5),"bad_associations_rejected":5,
        "remote_db":False,"external_feed_requests":False,"production":False},indent=2))

"""Job search and applications (iris/jobs.py). Fake feed, temporary folders, no network."""
from datetime import date, datetime, timedelta, timezone
import io
import json
from pathlib import Path
import pickle
import tempfile
import unittest
import urllib.error
from unittest.mock import patch

from iris.brain.engine import IRISBrain
from iris.brain.llm import LLMRegistry, ModelTarget
from iris.brain.model_policy import CouncilPlan, CouncilSeat, ModelPolicy
from iris.identity import load_identity
from iris.jobs import (JOB_PERMISSIONS, MAX_FETCHES_PER_DAY, ApplicationStore, feed, is_job_request,
                       register_jobs, search)
from iris.security import guard
from iris.tools import ToolExecutor, ToolRegistry
from tests.test_agent_loop import ScriptedProvider, answer

NOW = datetime(2026, 12, 21, 15, 0, tzinfo=timezone.utc)


def remotive(*jobs):
    return json.dumps({"job-count": len(jobs), "jobs": [
        {"id": index, "url": f"https://remotive.com/remote-jobs/x/{index}", "title": title, "company_name": company,
         "category": category, "job_type": kind, "publication_date": posted, "candidate_required_location": where,
         "salary": "", "tags": tags, "description": f"<p>{summary}</p><script>x</script>"}
        for index, (title, company, category, kind, posted, where, tags, summary) in enumerate(jobs)]}).encode()


FEED = remotive(
    ("Python Developer Intern", "Acme", "Software Development", "internship", "2026-12-20", "Canada", ["python"],
     "Build Python services."),
    ("Senior Backend Engineer", "Globex", "Software Development", "full_time", "2026-12-19", "Worldwide",
     ["python", "django"], "Python and Django at scale."),
    ("Data Analyst", "Initech", "Data", "contract", "2026-12-18", "USA Only", ["sql"], "SQL dashboards, some Python."),
    ("Python Data Intern", "Umbrella", "Data", "internship", "2026-12-17", "Europe", ["python"], "Pandas."),
)


class Opener:
    def __init__(self, body=FEED, error=None):
        self.body, self.error, self.requests = body, error, []

    def open(self, request, timeout):
        self.requests.append(request)
        if self.error:
            raise self.error
        return io.BytesIO(self.body)


class Isolated(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.cache = self.dir / "jobs_cache.json"
        patcher = patch.object(guard, "SECURITY_DIR", self.dir / "security")
        patcher.start()
        self.addCleanup(patcher.stop)


class FeedTests(Isolated):
    def test_refreshes_at_most_every_six_hours_and_four_times_a_day(self):
        opener = Opener()
        first = feed(cache_path=self.cache, now=NOW, opener=opener)
        self.assertTrue(first["refreshed"])
        self.assertEqual(len(first["jobs"]), 4)
        self.assertFalse(feed(cache_path=self.cache, now=NOW + timedelta(hours=5), opener=opener)["refreshed"])
        self.assertEqual(len(opener.requests), 1)
        self.assertEqual(opener.requests[0].full_url, "https://remotive.com/api/remote-jobs")
        # Force stale caches: even then no more than four fetches in any 24 hours.
        cache = json.loads(self.cache.read_text(encoding="utf-8"))
        cache["fetches"] = [(NOW - timedelta(hours=h)).isoformat() for h in (1, 2, 3, 4)][:MAX_FETCHES_PER_DAY]
        cache["fetched_at"] = (NOW - timedelta(hours=7)).isoformat()
        self.cache.write_text(json.dumps(cache), encoding="utf-8")
        self.assertFalse(feed(cache_path=self.cache, now=NOW, opener=opener)["refreshed"])
        self.assertEqual(len(opener.requests), 1)
        # Seven hours later those four are still inside 24 hours: still capped.
        self.assertFalse(feed(cache_path=self.cache, now=NOW + timedelta(hours=7), opener=opener)["refreshed"])
        # Once the oldest fall outside 24 hours, one more fetch is allowed.
        self.assertTrue(feed(cache_path=self.cache, now=NOW + timedelta(hours=21), opener=opener)["refreshed"])
        self.assertEqual(len(opener.requests), 2)

    def test_listing_text_is_plain_and_trimmed(self):
        job = feed(cache_path=self.cache, now=NOW, opener=Opener())["jobs"][0]
        self.assertEqual(job["summary"], "Build Python services. x")
        self.assertNotIn("<", job["summary"])

    def test_offline_uses_saved_listings_and_fails_clearly_without_them(self):
        with self.assertRaises(ValueError):
            feed(cache_path=self.cache, now=NOW, opener=Opener(error=urllib.error.URLError("down")))
        feed(cache_path=self.cache, now=NOW, opener=Opener())
        later = feed(cache_path=self.cache, now=NOW + timedelta(hours=7),
                     opener=Opener(error=urllib.error.URLError("down")))
        self.assertFalse(later["refreshed"])
        self.assertEqual(len(later["jobs"]), 4)
        self.assertIn("saved listings", later["note"])

    def test_lockdown_uses_saved_listings_without_connecting(self):
        feed(cache_path=self.cache, now=NOW, opener=Opener())
        (self.dir / "security").mkdir(exist_ok=True)
        (self.dir / "security" / "LOCKDOWN.json").write_text("{}", encoding="utf-8")
        opener = Opener()
        result = feed(cache_path=self.cache, now=NOW + timedelta(hours=7), opener=opener)
        self.assertEqual(opener.requests, [])
        self.assertIn("Lockdown", result["note"])


class SearchTests(Isolated):
    def find(self, query="", **arguments):
        return search(query, cache_path=self.cache, now=NOW, opener=Opener(), **arguments)

    def test_every_word_must_match_and_title_hits_rank_first(self):
        result = self.find("python intern")
        self.assertEqual([j["company"] for j in result["jobs"]], ["Acme", "Umbrella"])
        self.assertEqual(result["matched"], 2)
        result = self.find("python")
        self.assertEqual([j["company"] for j in result["jobs"]][:2], ["Acme", "Umbrella"])
        self.assertEqual(result["matched"], 4)

    def test_location_keeps_worldwide_and_job_type_filters(self):
        self.assertEqual({j["company"] for j in self.find("python", location="Canada")["jobs"]}, {"Acme", "Globex"})
        self.assertEqual([j["company"] for j in self.find("", job_type="contract")["jobs"]], ["Initech"])

    def test_results_credit_remotive_and_link_to_the_posting(self):
        result = self.find("python", limit=1)
        self.assertEqual(len(result["jobs"]), 1)
        self.assertEqual(result["jobs"][0]["source"], "Remotive")
        self.assertTrue(result["jobs"][0]["url"].startswith("https://remotive.com/"))
        self.assertIn("Remotive", result["credit"])

    def test_query_words_never_leave_the_laptop(self):
        opener = Opener()
        search("secret project python", cache_path=self.cache, now=NOW, opener=opener)
        self.assertNotIn("secret", opener.requests[0].full_url)
        self.assertIsNone(opener.requests[0].data)

    def test_bad_arguments(self):
        for arguments in ({"limit": 0}, {"limit": 26}, {"query": "x" * 201}):
            with self.assertRaises(ValueError):
                search(cache_path=self.cache, now=NOW, opener=Opener(), **arguments)


class TrackerTests(Isolated):
    def setUp(self):
        super().setUp()
        self.store = ApplicationStore(self.dir / "jobs.sqlite3")

    def test_add_then_update_by_company_and_role_or_id(self):
        added = self.store.track(company="Shopify", role="Backend Intern", status="applied",
                                 url="https://example.com/job", today=date(2026, 12, 21))
        self.assertEqual((added["change"], added["applied_on"]), ("added", "2026-12-21"))
        updated = self.store.track(company="shopify", role="backend intern", status="interview",
                                   next_step="Technical interview", next_date="2027-01-08", notes="Prepare graphs.")
        self.assertEqual((updated["change"], updated["id"], updated["status"]), ("updated", added["id"], "interview"))
        self.assertEqual(updated["applied_on"], "2026-12-21")
        final = self.store.track(id=added["id"], status="rejected")
        self.assertEqual((final["next_step"], final["next_date"]), ("", None))
        self.assertIn("Prepare graphs.", final["notes"])

    def test_validation(self):
        for arguments in ({"company": "A"}, {"company": "A", "role": "B", "status": "ghosted"},
                          {"company": "A", "role": "B", "next_date": "8 Jan"},
                          {"company": "A", "role": "B", "url": "javascript:alert(1)"}, {"id": "missing"}):
            with self.subTest(arguments=arguments), self.assertRaises(ValueError):
                self.store.track(**arguments)

    def test_list_counts_and_upcoming_with_overdue(self):
        self.store.track(company="A", role="Intern", status="interview", next_step="Call", next_date="2027-01-05")
        self.store.track(company="B", role="Dev", status="applied", next_step="Follow up", next_date="2026-12-15")
        self.store.track(company="C", role="QA", status="rejected")
        listed = self.store.list(today=date(2026, 12, 21))
        self.assertEqual(listed["counts"]["applied"], 1)
        self.assertEqual(listed["counts"]["rejected"], 1)
        self.assertEqual([u["company"] for u in listed["upcoming"]], ["B", "A"])
        self.assertTrue(listed["upcoming"][0]["overdue"])
        self.assertEqual(len(self.store.list(status="interview")["applications"]), 1)
        with self.assertRaises(ValueError):
            self.store.list(status="nope")


class EngineTests(Isolated):
    def brain(self):
        provider = ScriptedProvider([answer("Done.")])
        registry = LLMRegistry()
        registry.register(provider)
        target = ModelTarget("fake", "fake-model")
        policy = ModelPolicy(fast=target, deep=target, council=CouncilPlan(
            seats=(CouncilSeat("a", "One view.", target), CouncilSeat("b", "Another view.", target)), chairman=target))
        return IRISBrain(identity=load_identity(), model_policy=policy, llm_registry=registry,
                         tool_executor=ToolExecutor(register_jobs(ToolRegistry(), self.dir)),
                         tool_permissions=JOB_PERMISSIONS), provider

    def offered(self, text):
        brain, provider = self.brain()
        brain.respond(text)
        return {tool.name for tool in (provider.requests[0].tools or ())}

    def test_recording_an_application_offers_only_the_tracker_first(self):
        self.assertEqual(self.offered("I applied to Shopify for the backend intern role"), {"jobs_track"})

    def test_searching_offers_search_and_small_talk_offers_no_changes(self):
        self.assertIn("jobs_search", self.offered("Find me python internships"))
        self.assertFalse({"jobs_track", "jobs_search", "jobs_list"} & self.offered("Good morning, IRIS."))
        self.assertTrue(is_job_request("Any data analyst openings?"))
        self.assertFalse(is_job_request("What's the weather?"))

    def test_handlers_can_run_in_tool_processes(self):
        registry = register_jobs(ToolRegistry(), self.dir)
        for spec in registry.specifications():
            pickle.dumps(registry._resolve(spec.name)[1])


if __name__ == "__main__":
    unittest.main()

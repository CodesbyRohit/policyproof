import json
from pathlib import Path
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError
from policyproof import Handler, ThreadingHTTPServer, compare, resolve, regression

class ResolverTest(unittest.TestCase):
    def test_labels(self):
        r=regression()
        self.assertEqual(r["total"],25)
        self.assertEqual(len({x["id"] for x in r["cases"]}),25)
        self.assertTrue(all(c["pass"] for c in r["cases"]),r)

    def test_citation_spot_check(self):
        a=resolve("hackathon","team-limit","2027-03-01")
        self.assertEqual(a["citations"][0]["text"],"Teams may have at most five members.")
        self.assertEqual(a["citations"][0]["effective"],"2027-03-01")
        self.assertEqual(a["citations"][0]["version"],"2.0")
        self.assertEqual(a["citations"][0]["id"],"H-2.1")

    def test_changes(self):
        args=("2027-02-28","2027-03-01")
        self.assertEqual(compare("hackathon","team-limit",*args)["result"],"changed")
        self.assertEqual(compare("hackathon","deadline",*args)["result"],"unchanged")
        self.assertEqual(compare("hackathon","venue",*args)["result"],"abstention")
        self.assertEqual(compare("retailer","review-window","2027-03-31","2027-04-01")["after"]["answer"],"14 days")

    def test_no_claim_in_abstention(self):
        for key in ("venue","prizes"):
            self.assertNotIn("answer",resolve("hackathon",key,"2027-03-01"))

    def test_invalid_date(self):
        for value in ("2027-02-29","20270301","tomorrow"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                resolve("hackathon","team-limit",value)

class HTTPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url=f"http://127.0.0.1:{cls.server.server_port}"
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.server.server_close();cls.thread.join()

    def test_entry_point(self):
        with urlopen(self.url) as answer:
            self.assertIn(b"PolicyProof",answer.read())
            self.assertIn("text/html",answer.headers["Content-Type"])

    def test_compare_api(self):
        with urlopen(self.url+"/api/compare?policy=hackathon&key=team-limit&before=2027-02-28&after=2027-03-01") as response:
            d=json.load(response)
        self.assertEqual((d["before"]["answer"],d["after"]["answer"]),("4","5"))

    def test_bad_request(self):
        with self.assertRaises(HTTPError) as failure:
            urlopen(self.url+"/api/resolve?policy=hackathon&key=venue&as_of=nope")
        self.assertEqual(failure.exception.code,400)

if __name__=="__main__":
    unittest.main()

import unittest

from src.bi_analyzer import BIAnalysis
from src.external_research import build_external_queries


class ExternalResearchTests(unittest.TestCase):
    def test_build_external_queries_is_deterministic(self) -> None:
        bi = BIAnalysis()
        bi.agent_frameworks["LangGraph"] += 10
        bi.rag_stack["Milvus"] += 7
        bi.industries["企业服务/知识库"] += 5

        q1 = build_external_queries(bi)
        q2 = build_external_queries(bi)
        self.assertEqual(q1, q2)
        self.assertTrue(any("LangGraph" in q for q in q1))


if __name__ == "__main__":
    unittest.main()

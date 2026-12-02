import unittest

from agent.rag import _chunk


class TestChunk(unittest.TestCase):
    def test_prefers_delimiter_inside_window(self):
        text = "aaaa\n\nbbbb\n\ncccc"
        chunks = _chunk(text, chunk_size=11, delimiter="\n\n")
        self.assertEqual(chunks, ["aaaa", "bbbb", "cccc"])

    def test_hard_cut_when_no_delimiter(self):
        text = "abcdefghij"
        chunks = _chunk(text, chunk_size=4, delimiter="\n\n")
        self.assertEqual(chunks, ["abcd", "efgh", "ij"])

    def test_empty_text_gives_no_chunks(self):
        self.assertEqual(_chunk("", chunk_size=10), [])
        self.assertEqual(_chunk("   \n\n  ", chunk_size=10), [])

    def test_exact_multiple_of_chunk_size(self):
        text = "x" * 8
        chunks = _chunk(text, chunk_size=4, delimiter="\n\n")
        self.assertEqual(chunks, ["xxxx", "xxxx"])


if __name__ == "__main__":
    unittest.main()

import json
import os
import tempfile
import threading
import unittest

from loomlib import deepjson, store
from loomlib.tree import Node, Tree
from loomlib.web import state

DEEP = 2000      # a long story written a few words at a time: far past Python's own nesting limit


def chain(depth: int) -> Tree:
    tree = Tree()
    tree.root.text = "Once "
    node = tree.root
    for i in range(depth):
        node = node.add(Node("part %d " % i))
    tree.go(node)
    return tree


class DeepJsonTest(unittest.TestCase):
    def test_written_as_json_writes_it_and_read_back_the_same(self):
        value = {"a": [1, 2.5, None, True, {"b": 'é "x\n', "c": []}], "d": {}, "e": "z"}
        self.assertEqual("".join(deepjson.pieces(value)), json.dumps(value, ensure_ascii=False))
        self.assertEqual(deepjson.loads(json.dumps(value)), value)

    def test_text_that_is_not_json_is_refused(self):
        for bad in ("", "{", '{"a": 1', "[1]]", "{1: 2}", "[1] 2", '{"a": tru}'):
            with self.assertRaises(ValueError, msg=bad):
                deepjson.loads(bad)

    def test_nesting_has_no_limit(self):
        text = '{"c": [' * DEEP * 2 + "1" + "]}" * DEEP * 2
        value = deepjson.loads(text)
        self.assertEqual("".join(deepjson.pieces(value)), text)


class DeepTreeTest(unittest.TestCase):
    def test_a_tree_thousands_of_parts_deep_saves_loads_and_walks(self):
        tree = chain(DEEP)
        self.assertEqual(tree.current.depth, DEEP)
        self.assertEqual(tree.count(), DEEP + 1)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "deep.json")
            store.save(tree, path)
            got = []
            reader = threading.Thread(target=lambda: got.append(store.load(path)))   # the helper opens trees on a request's thread
            reader.start()
            reader.join()
            again = got[0]
        self.assertEqual(again.current.depth, DEEP)
        self.assertEqual(again.text_through(), tree.text_through())
        self.assertEqual([n.id for n in again.root.walk()], [n.id for n in tree.root.walk()])
        rows = state.tree_map(type("S", (), {"tree": again})())
        self.assertEqual((rows[-1]["depth"], rows[-1]["current"]), (DEEP, True))

    def test_the_file_is_the_shape_it_always_was(self):
        tree = Tree()
        tree.root.text = "Once "
        a = tree.add_child("upon ")
        tree.add_child("there ")
        tree.go(a)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.json")
            store.save(tree, path)
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        self.assertEqual(data["selected_node_id"], a.id)
        self.assertEqual([c["text"] for c in data["root"]["children"]], ["upon ", "there "])
        self.assertEqual(data["root"]["children"][0]["parent_id"], tree.root.id)
        self.assertEqual(set(data["root"]), {"id", "text", "parent_id", "bookmark", "meta", "children"})

    def test_walk_is_reading_order(self):
        tree = Tree()
        a, b = tree.add_child("a"), tree.add_child("b")
        a1 = tree.add_child("a1", parent=a)
        self.assertEqual(list(tree.root.walk()), [tree.root, a, a1, b])
        self.assertEqual([d for _, d in tree.root.outline()], [0, 1, 2, 1])


if __name__ == "__main__":
    unittest.main()

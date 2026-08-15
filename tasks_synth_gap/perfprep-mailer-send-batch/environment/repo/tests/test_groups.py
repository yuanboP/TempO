import unittest

from mailroom.groups import Group, Member


class GroupTest(unittest.TestCase):
    def test_add_appends_in_order(self):
        group = Group("ops")
        group.add(Member("Alice", "alice@example.com"))
        group.add(Member("Bo", "bo@example.com"))
        self.assertEqual([m.name for m in group.members], ["Alice", "Bo"])
        self.assertEqual(len(group), 2)

    def test_constructor_copies_member_list(self):
        members = [Member("Alice", "alice@example.com")]
        group = Group("ops", members)
        members.append(Member("Bo", "bo@example.com"))
        self.assertEqual(len(group), 1)


if __name__ == "__main__":
    unittest.main()

import unittest

from apiary.notices import notices_for_subscriber, yard_notices
from apiary.sample import build_sample_apiary


class NoticesTest(unittest.TestCase):
    def test_one_notice_per_subscription_in_order(self):
        apiary = build_sample_apiary()
        notices = yard_notices(apiary)
        self.assertEqual(len(notices), len(apiary.subscriptions))
        for notice, sub in zip(notices, apiary.subscriptions):
            self.assertEqual(notice.subscriber, sub.subscriber)
            self.assertEqual(notice.hive_id, sub.hive_id)

    def test_notice_carries_the_hive_details(self):
        apiary = build_sample_apiary()
        by_id = {hive.hive_id: hive for hive in apiary.hives}
        for notice in yard_notices(apiary):
            hive = by_id[notice.hive_id]
            self.assertEqual(notice.yard, hive.yard)
            self.assertEqual(notice.frames, hive.frames)

    def test_filtering_by_subscriber(self):
        apiary = build_sample_apiary()
        picked = notices_for_subscriber(apiary, "keeper-0")
        self.assertTrue(picked)
        for notice in picked:
            self.assertEqual(notice.subscriber, "keeper-0")


if __name__ == "__main__":
    unittest.main()

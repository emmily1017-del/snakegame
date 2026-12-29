import json
from unittest.mock import patch

from django.test import Client, TestCase


class ScoresEndpointTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    @patch("myapp.views.transaction.atomic")
    @patch("myapp.views.connection.cursor")
    def test_accepts_game_score_payload_without_csrf_cookie(
        self, mock_cursor, mock_atomic
    ):
        scores_data = {
            "player_name": "Player",
            "highest_score": 12,
            "lowest_score": 2,
        }
        cursor = mock_cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = None

        response = self.client.post(
            "/scores/",
            data=json.dumps(scores_data),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"], scores_data)
        insert_sql, insert_values = cursor.execute.call_args.args
        self.assertIn("INSERT INTO playerinfo", insert_sql)
        self.assertEqual(insert_values, ["Player", 12, 2])
        mock_atomic.assert_called_once_with()

    @patch("myapp.views.transaction.atomic")
    @patch("myapp.views.connection.cursor")
    def test_updates_existing_player_without_lowering_record(
        self, mock_cursor, mock_atomic
    ):
        cursor = mock_cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = (7, 15, 1)

        response = self.client.post(
            "/scores/",
            data=json.dumps(
                {
                    "player_name": "Player",
                    "highest_score": 12,
                    "lowest_score": 2,
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        update_sql, update_values = cursor.execute.call_args.args
        self.assertIn("UPDATE playerinfo", update_sql)
        self.assertEqual(update_values, [15, 1, 7])
        mock_atomic.assert_called_once_with()

    def test_rejects_invalid_json(self):
        response = self.client.post(
            "/scores/",
            data="{",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)

    def test_only_accepts_post_requests(self):
        response = self.client.get("/scores/")

        self.assertEqual(response.status_code, 405)

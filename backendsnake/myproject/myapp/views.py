import json
import math

from django.db import connection, transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST


def index(request):
    return JsonResponse({"message": "Hello, World!"})


def db_check(request):
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            if cursor.fetchone():
                return JsonResponse({"status": "Database is connected"})
            return JsonResponse({"status": "Database is not connected"})
    except Exception as e:
        return JsonResponse({"status": "Database is not connected", "error": str(e)})


@csrf_exempt
@require_POST
def scores(request):
    try:
        scores_data = json.loads(request.body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"status": "Invalid JSON data"}, status=400)

    records = scores_data if isinstance(scores_data, list) else [scores_data]
    if not records:
        return JsonResponse({"status": "No score records provided"}, status=400)

    rows = []
    for entry in records:
        if not isinstance(entry, dict):
            return JsonResponse({"status": "Each entry must be an object"}, status=400)

        player_name = entry.get("player_name")
        highest_score = entry.get("highest_score")
        lowest_score = entry.get("lowest_score")

        if (
            not isinstance(player_name, str)
            or not player_name.strip()
            or not isinstance(highest_score, (int, float))
            or isinstance(highest_score, bool)
            or (
                isinstance(highest_score, float)
                and not math.isfinite(highest_score)
            )
            or (
                lowest_score is not None
                and (
                    not isinstance(lowest_score, (int, float))
                    or isinstance(lowest_score, bool)
                    or (
                        isinstance(lowest_score, float)
                        and not math.isfinite(lowest_score)
                    )
                )
            )
        ):
            return JsonResponse(
                {
                    "status": (
                        "Invalid fields: expected a non-empty player_name "
                        "and numeric highest_score/lowest_score"
                    )
                },
                status=400,
            )

        rows.append(
            (
                player_name.strip(),
                int(highest_score),
                int(lowest_score) if lowest_score is not None else None,
            )
        )

    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                for player_name, highest_score, lowest_score in rows:
                    cursor.execute(
                        """
                        SELECT player_ID, highest_score, lowest_score
                        FROM playerinfo
                        WHERE player_name = %s
                        ORDER BY player_ID
                        LIMIT 1
                        FOR UPDATE
                        """,
                        [player_name],
                    )
                    existing = cursor.fetchone()

                    if existing:
                        player_id, stored_highest, stored_lowest = existing
                        highest_score = max(
                            highest_score,
                            stored_highest if stored_highest is not None else highest_score,
                        )
                        if lowest_score is None:
                            lowest_score = stored_lowest
                        elif stored_lowest is not None:
                            lowest_score = min(lowest_score, stored_lowest)

                        cursor.execute(
                            """
                            UPDATE playerinfo
                            SET highest_score = %s, lowest_score = %s
                            WHERE player_ID = %s
                            """,
                            [highest_score, lowest_score, player_id],
                        )
                    else:
                        cursor.execute(
                            """
                            INSERT INTO playerinfo
                                (player_name, highest_score, lowest_score)
                            VALUES (%s, %s, %s)
                            """,
                            [player_name, highest_score, lowest_score],
                        )
    except Exception as e:
        return JsonResponse({"status": "Database error", "error": str(e)}, status=500)

    return JsonResponse(
        {"status": "Scores saved", "count": len(rows), "data": scores_data}
    )
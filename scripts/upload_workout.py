#!/usr/bin/env python3
"""
Upload a Garmin workout from JSON.
Usage: python upload_workout.py <workout_json_file_or_-> [token_dir]
  workout_json_file_or_-: path to workout JSON file, or "-" to read from stdin
  token_dir: optional path to Garmin token directory (default: ~/.garmin_tokens)

Env vars for first-time login (if no saved tokens):
  GARMIN_EMAIL     - Garmin Connect email
  GARMIN_PASSWORD  - Garmin Connect password

Outputs JSON to stdout: {"workoutId": ..., "status": "success"} or {"error": "..."}
"""

import json
import os
import sys
from pathlib import Path


def get_garmin_client(token_dir: Path):
    import garminconnect

    if token_dir.exists():
        try:
            client = garminconnect.Garmin()
            client.login(tokenstore=str(token_dir))
            return client
        except Exception as e:
            err_str = str(e).lower()
            if "unauthorized" in err_str or "expired" in err_str or "forbidden" in err_str:
                print(f"[warn] Token expired, removing {token_dir}", file=sys.stderr)
                import shutil
                shutil.rmtree(token_dir, ignore_errors=True)
            else:
                raise

    email = os.getenv("GARMIN_EMAIL", "").strip()
    password = os.getenv("GARMIN_PASSWORD", "").strip()

    if not email or not password:
        raise RuntimeError(
            "No saved Garmin tokens found. Set GARMIN_EMAIL and GARMIN_PASSWORD "
            "environment variables, or ensure ~/.garmin_tokens exists."
        )

    # Try garminconnect login first; fall back to garth directly on 401
    try:
        client = garminconnect.Garmin(email=email, password=password)
        client.login()
        token_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        client.garth.dump(str(token_dir))
        print(f"[info] Garmin tokens saved to {token_dir}", file=sys.stderr)
        return client
    except Exception as e:
        err_str = str(e).lower()
        if "401" not in err_str and "unauthorized" not in err_str:
            raise
        print(f"[warn] garminconnect login failed with 401, trying garth directly", file=sys.stderr)

    import garth
    garth_client = garth.Client()
    garth_client.login(email, password)
    token_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    garth_client.dump(str(token_dir))
    print(f"[info] Garmin tokens saved via garth to {token_dir}", file=sys.stderr)

    # Reload via tokenstore so garminconnect API works
    client = garminconnect.Garmin()
    client.login(tokenstore=str(token_dir))
    return client


def build_garmin_workout(workout: dict):
    from garminconnect.workout import (
        FitnessEquipmentWorkout, WorkoutSegment,
        create_warmup_step, create_cooldown_step,
        create_interval_step, create_recovery_step, create_repeat_group,
    )

    steps = []
    order = 1

    if workout.get("warmup_seconds", 0) > 0:
        steps.append(create_warmup_step(workout["warmup_seconds"], order))
        order += 1

    for round_data in workout["rounds"]:
        round_steps = []
        inner_order = 1

        for ex in round_data["exercises"]:
            ws = create_interval_step(ex["work_seconds"], inner_order)
            ws.description = ex.get("name", "")
            round_steps.append(ws)
            inner_order += 1
            if ex.get("rest_seconds", 0) > 0:
                rs = create_recovery_step(ex["rest_seconds"], inner_order)
                round_steps.append(rs)
                inner_order += 1

        repeat = round_data.get("repeat_count", 1)
        if repeat > 1:
            steps.append(create_repeat_group(repeat, round_steps, order))
            order += 1
        else:
            for s in round_steps:
                s.stepOrder = order
                steps.append(s)
                order += 1

        if round_data.get("rest_after_round_seconds", 0) > 0:
            rs = create_recovery_step(round_data["rest_after_round_seconds"], order)
            rs.description = "Rest between rounds"
            steps.append(rs)
            order += 1

    if workout.get("cooldown_seconds", 0) > 0:
        steps.append(create_cooldown_step(workout["cooldown_seconds"], order))

    total = sum(
        (ex["work_seconds"] + ex.get("rest_seconds", 0)) * r.get("repeat_count", 1)
        for r in workout["rounds"] for ex in r["exercises"]
    ) + sum(
        r.get("rest_after_round_seconds", 0) for r in workout["rounds"]
    ) + workout.get("warmup_seconds", 0) + workout.get("cooldown_seconds", 0)

    # Let FitnessEquipmentWorkout use its built-in sportType default (sportTypeId: 6)
    segment = WorkoutSegment(
        segmentOrder=1,
        sportType={
            "sportTypeId": 6,
            "sportTypeKey": "fitness_equipment",
            "displayOrder": 6,
        },
        workoutSteps=steps,
    )

    garmin_wo = FitnessEquipmentWorkout(
        workoutName=workout["workout_name"][:50],
        description="Created by YouTube to Garmin skill",
        estimatedDurationInSecs=int(total),
        workoutSegments=[segment],
    )

    return garmin_wo


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: upload_workout.py <workout_json_file_or_-> [token_dir]"}))
        sys.exit(1)

    # Read workout JSON
    source = sys.argv[1]
    if source == "-":
        workout = json.load(sys.stdin)
    else:
        with open(source) as f:
            workout = json.load(f)

    token_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / ".garmin_tokens"

    # Connect to Garmin
    try:
        garmin = get_garmin_client(token_dir)
    except Exception as e:
        print(f"[debug] {e}", file=sys.stderr)
        print(json.dumps({"error": "Garmin login failed. Check credentials and try again."}))
        sys.exit(1)

    # Build and upload
    try:
        garmin_wo = build_garmin_workout(workout)
        result = garmin.upload_workout(garmin_wo.to_dict())
        workout_id = result.get("workoutId", "unknown")
        print(json.dumps({
            "status": "success",
            "workoutId": workout_id,
            "workoutName": workout["workout_name"],
        }))
    except Exception as e:
        print(f"[debug] {e}", file=sys.stderr)
        print(json.dumps({"error": "Upload failed. Check Garmin Connect is accessible and account is valid."}))
        sys.exit(1)


if __name__ == "__main__":
    main()

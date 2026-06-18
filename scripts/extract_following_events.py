"""Extract car-following events from Waymo Open Motion Dataset scenarios.

The script focuses on two event types:
- Case A: surrounding vehicle following the Waymo SDC/ego vehicle.
- Case B: surrounding vehicle following another surrounding vehicle.

It is intentionally conservative and optimized for a first research pilot.
"""

from __future__ import annotations

import argparse
import glob
import math
import struct
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class LaneProjection:
    lane_id: int
    s: float
    lateral_distance: float
    lane_heading: float
    lane_type: int
    speed_limit_mph: float


@dataclass(frozen=True)
class LanePointIndex:
    tree: object
    lane_refs: np.ndarray
    point_refs: np.ndarray


def require_waymo_dependencies():
    try:
        generated_dir = Path(__file__).resolve().parents[1] / "generated"
        if str(generated_dir) not in sys.path:
            sys.path.insert(0, str(generated_dir))
        from waymo_open_dataset.protos import scenario_pb2
    except ImportError as exc:
        raise SystemExit(
            "Missing local Waymo proto parser. Generate it first with protoc, or use "
            "the generated/ folder included in this project."
        ) from exc
    return scenario_pb2


def angle_diff(a: float, b: float) -> float:
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


def speed_from_state(state) -> float:
    return math.hypot(float(state.velocity_x), float(state.velocity_y))


def add_motion_derivatives(df: pd.DataFrame, smoothing_window: int) -> pd.DataFrame:
    df = df.sort_values(["scenario_id", "track_id", "timestamp"]).copy()
    group_cols = ["scenario_id", "track_id"]
    dt = df.groupby(group_cols)["timestamp"].diff()
    df["acceleration"] = df.groupby(group_cols)["speed"].diff() / dt
    df["speed_smooth"] = df.groupby(group_cols)["speed"].transform(
        lambda s: s.rolling(window=smoothing_window, center=True, min_periods=1).mean()
    )
    df["acceleration_smooth"] = df.groupby(group_cols)["speed_smooth"].diff() / dt
    return df


def polyline_cumulative_s(points: np.ndarray) -> np.ndarray:
    if len(points) < 2:
        return np.zeros(len(points))
    seg = points[1:] - points[:-1]
    dist = np.linalg.norm(seg, axis=1)
    return np.concatenate([[0.0], np.cumsum(dist)])


def project_point_to_polyline(point: np.ndarray, polyline: np.ndarray, cumulative_s: np.ndarray):
    """Return s, distance, and tangent heading of the nearest polyline point."""
    if len(polyline) < 2:
        return None

    best = None
    for idx in range(len(polyline) - 1):
        a = polyline[idx]
        b = polyline[idx + 1]
        ab = b - a
        denom = float(np.dot(ab, ab))
        if denom <= 1e-9:
            continue
        t = float(np.clip(np.dot(point - a, ab) / denom, 0.0, 1.0))
        nearest = a + t * ab
        distance = float(np.linalg.norm(point - nearest))
        seg_len = float(np.linalg.norm(ab))
        s = float(cumulative_s[idx] + t * seg_len)
        heading = float(math.atan2(ab[1], ab[0]))
        if best is None or distance < best[1]:
            best = (s, distance, heading)
    return best


def extract_lanes(scenario) -> list[dict]:
    lanes = []
    for feature in scenario.map_features:
        if not feature.HasField("lane"):
            continue
        points = np.array(
            [[float(p.x), float(p.y)] for p in feature.lane.polyline],
            dtype=float,
        )
        if len(points) < 2:
            continue
        lanes.append(
            {
                "lane_id": int(feature.id),
                "points": points,
                "cumulative_s": polyline_cumulative_s(points),
                "bbox_min": points.min(axis=0),
                "bbox_max": points.max(axis=0),
                "lane_type": int(feature.lane.type),
                "speed_limit_mph": float(feature.lane.speed_limit_mph),
            }
        )
    return lanes


def build_lane_point_index(lanes: list[dict]) -> LanePointIndex | None:
    try:
        from scipy.spatial import cKDTree
    except ImportError:
        return None

    all_points = []
    lane_refs = []
    point_refs = []
    for lane_idx, lane in enumerate(lanes):
        for point_idx, point in enumerate(lane["points"]):
            all_points.append(point)
            lane_refs.append(lane_idx)
            point_refs.append(point_idx)
    if not all_points:
        return None
    return LanePointIndex(
        tree=cKDTree(np.asarray(all_points, dtype=float)),
        lane_refs=np.asarray(lane_refs, dtype=int),
        point_refs=np.asarray(point_refs, dtype=int),
    )


def point_to_bbox_distance(point: np.ndarray, bbox_min: np.ndarray, bbox_max: np.ndarray) -> float:
    below = np.maximum(bbox_min - point, 0.0)
    above = np.maximum(point - bbox_max, 0.0)
    delta = below + above
    return float(np.linalg.norm(delta))


def nearest_lane_projection(x: float, y: float, lanes: list[dict]) -> LaneProjection | None:
    point = np.array([x, y], dtype=float)
    best = None
    for lane in lanes:
        if best is not None:
            bbox_distance = point_to_bbox_distance(point, lane["bbox_min"], lane["bbox_max"])
            if bbox_distance > best.lateral_distance:
                continue
        projected = project_point_to_polyline(point, lane["points"], lane["cumulative_s"])
        if projected is None:
            continue
        s, distance, lane_heading = projected
        if best is None or distance < best.lateral_distance:
            best = LaneProjection(
                int(lane["lane_id"]),
                s,
                distance,
                lane_heading,
                int(lane["lane_type"]),
                float(lane["speed_limit_mph"]),
            )
    return best


def project_point_to_segment(
    point: np.ndarray,
    lane: dict,
    segment_idx: int,
) -> tuple[float, float, float] | None:
    points = lane["points"]
    if segment_idx < 0 or segment_idx >= len(points) - 1:
        return None
    a = points[segment_idx]
    b = points[segment_idx + 1]
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom <= 1e-9:
        return None
    t = float(np.clip(np.dot(point - a, ab) / denom, 0.0, 1.0))
    nearest = a + t * ab
    distance = float(np.linalg.norm(point - nearest))
    seg_len = float(np.linalg.norm(ab))
    s = float(lane["cumulative_s"][segment_idx] + t * seg_len)
    heading = float(math.atan2(ab[1], ab[0]))
    return s, distance, heading


def nearest_lane_projection_indexed(
    x: float,
    y: float,
    lanes: list[dict],
    lane_index: LanePointIndex | None,
    k: int = 8,
) -> LaneProjection | None:
    if lane_index is None:
        return nearest_lane_projection(x, y, lanes)

    point = np.array([x, y], dtype=float)
    n_points = len(lane_index.lane_refs)
    k = min(k, n_points)
    _, nearest_indices = lane_index.tree.query(point, k=k)
    nearest_indices = np.atleast_1d(nearest_indices)

    best = None
    checked_segments: set[tuple[int, int]] = set()
    for nearest_idx in nearest_indices:
        lane_idx = int(lane_index.lane_refs[int(nearest_idx)])
        point_idx = int(lane_index.point_refs[int(nearest_idx)])
        lane = lanes[lane_idx]
        for segment_idx in (point_idx - 1, point_idx):
            key = (lane_idx, segment_idx)
            if key in checked_segments:
                continue
            checked_segments.add(key)
            projected = project_point_to_segment(point, lane, segment_idx)
            if projected is None:
                continue
            s, distance, lane_heading = projected
            if best is None or distance < best.lateral_distance:
                best = LaneProjection(
                    int(lane["lane_id"]),
                    s,
                    distance,
                    lane_heading,
                    int(lane["lane_type"]),
                    float(lane["speed_limit_mph"]),
                )
    return best


def iter_tfrecord_records(path: str):
    with open(path, "rb") as f:
        while True:
            header = f.read(8)
            if not header:
                return
            if len(header) != 8:
                raise ValueError(f"Truncated TFRecord length header in {path}")
            (length,) = struct.unpack("<Q", header)
            f.read(4)  # masked CRC of length
            payload = f.read(length)
            if len(payload) != length:
                raise ValueError(f"Truncated TFRecord payload in {path}")
            f.read(4)  # masked CRC of payload
            yield payload


def iter_scenarios(paths: Iterable[str], max_scenarios: int | None, scenario_ids: set[str] | None = None):
    scenario_pb2 = require_waymo_dependencies()
    seen = 0
    for path in paths:
        for payload in iter_tfrecord_records(path):
            scenario = scenario_pb2.Scenario()
            scenario.ParseFromString(payload)
            if scenario_ids is not None and scenario.scenario_id not in scenario_ids:
                continue
            yield scenario
            seen += 1
            if max_scenarios is not None and seen >= max_scenarios:
                return


def scenario_to_timestep_rows(
    scenario,
    lateral_threshold_m: float,
    heading_threshold_deg: float,
    smoothing_window: int,
) -> pd.DataFrame:
    lanes = extract_lanes(scenario)
    if not lanes:
        return pd.DataFrame()
    lane_index = build_lane_point_index(lanes)

    sdc_track = scenario.tracks[scenario.sdc_track_index]
    sdc_id = int(sdc_track.id)
    heading_threshold = math.radians(heading_threshold_deg)
    rows = []

    for track in scenario.tracks:
        if int(track.object_type) != 1:  # TYPE_VEHICLE
            continue
        track_id = int(track.id)
        is_sdc = track_id == sdc_id
        for t_idx, state in enumerate(track.states):
            if not state.valid:
                continue
            projection = nearest_lane_projection_indexed(
                float(state.center_x),
                float(state.center_y),
                lanes,
                lane_index,
            )
            if projection is None:
                continue
            if projection.lateral_distance > lateral_threshold_m:
                continue
            if angle_diff(float(state.heading), projection.lane_heading) > heading_threshold:
                continue
            rows.append(
                {
                    "scenario_id": scenario.scenario_id,
                    "t_idx": t_idx,
                    "timestamp": float(scenario.timestamps_seconds[t_idx]),
                    "track_id": track_id,
                    "is_sdc": is_sdc,
                    "lane_id": projection.lane_id,
                    "lane_type": projection.lane_type,
                    "speed_limit_mph": projection.speed_limit_mph,
                    "lane_s": projection.s,
                    "lateral_distance": projection.lateral_distance,
                    "heading": float(state.heading),
                    "lane_heading": projection.lane_heading,
                    "speed": speed_from_state(state),
                    "length": float(state.length),
                    "width": float(state.width),
                    "x": float(state.center_x),
                    "y": float(state.center_y),
                }
            )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    return add_motion_derivatives(df, smoothing_window=smoothing_window)


def scenario_to_timestep_rows_kinematic(scenario, smoothing_window: int) -> pd.DataFrame:
    sdc_track = scenario.tracks[scenario.sdc_track_index]
    sdc_id = int(sdc_track.id)
    rows = []

    for track in scenario.tracks:
        if int(track.object_type) != 1:  # TYPE_VEHICLE
            continue
        track_id = int(track.id)
        is_sdc = track_id == sdc_id
        for t_idx, state in enumerate(track.states):
            if not state.valid:
                continue
            rows.append(
                {
                    "scenario_id": scenario.scenario_id,
                    "t_idx": t_idx,
                    "timestamp": float(scenario.timestamps_seconds[t_idx]),
                    "track_id": track_id,
                    "is_sdc": is_sdc,
                    "lane_id": -1,
                    "lane_type": np.nan,
                    "speed_limit_mph": np.nan,
                    "heading": float(state.heading),
                    "speed": speed_from_state(state),
                    "length": float(state.length),
                    "width": float(state.width),
                    "x": float(state.center_x),
                    "y": float(state.center_y),
                }
            )

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    return add_motion_derivatives(df, smoothing_window=smoothing_window)


def extract_following_observations(
    timestep_df: pd.DataFrame,
    min_speed_mps: float,
    min_spacing_m: float,
    max_spacing_m: float,
    min_headway_s: float,
    max_headway_s: float,
) -> pd.DataFrame:
    if timestep_df.empty:
        return pd.DataFrame()

    observations = []
    group_cols = ["scenario_id", "t_idx", "timestamp", "lane_id"]
    for (_, _, timestamp, _), frame in timestep_df.groupby(group_cols, sort=False):
        ordered = frame.sort_values("lane_s").reset_index(drop=True)
        if len(ordered) < 2:
            continue
        for pos in range(len(ordered) - 1):
            follower = ordered.iloc[pos]
            leader = ordered.iloc[pos + 1]
            if follower["speed"] < min_speed_mps:
                continue
            spacing = (
                leader["lane_s"]
                - follower["lane_s"]
                - 0.5 * leader["length"]
                - 0.5 * follower["length"]
            )
            if spacing < min_spacing_m or spacing > max_spacing_m:
                continue
            time_headway = spacing / follower["speed"]
            if time_headway < min_headway_s or time_headway > max_headway_s:
                continue

            if bool(leader["is_sdc"]) and not bool(follower["is_sdc"]):
                case_type = "HV-following-AV-proxy"
            elif not bool(leader["is_sdc"]) and not bool(follower["is_sdc"]):
                case_type = "HV-following-HV"
            else:
                continue

            relative_speed = follower["speed"] - leader["speed"]
            ttc = spacing / relative_speed if relative_speed > 0 else np.nan

            observations.append(
                {
                    "scenario_id": follower["scenario_id"],
                    "timestamp": float(timestamp),
                    "t_idx": int(follower["t_idx"]),
                    "lane_id": int(follower["lane_id"]),
                    "lane_type": int(follower["lane_type"])
                    if pd.notna(follower.get("lane_type", np.nan))
                    else np.nan,
                    "speed_limit_mph": float(follower["speed_limit_mph"])
                    if pd.notna(follower.get("speed_limit_mph", np.nan))
                    else np.nan,
                    "case_type": case_type,
                    "leader_id": int(leader["track_id"]),
                    "follower_id": int(follower["track_id"]),
                    "spacing": float(spacing),
                    "time_headway": float(time_headway),
                    "relative_speed": float(relative_speed),
                    "ttc": float(ttc) if np.isfinite(ttc) else np.nan,
                    "speed_f": float(follower["speed"]),
                    "speed_l": float(leader["speed"]),
                    "speed_f_smooth": float(follower["speed_smooth"])
                    if pd.notna(follower["speed_smooth"])
                    else np.nan,
                    "speed_l_smooth": float(leader["speed_smooth"])
                    if pd.notna(leader["speed_smooth"])
                    else np.nan,
                    "acceleration_f": float(follower["acceleration"])
                    if pd.notna(follower["acceleration"])
                    else np.nan,
                    "acceleration_f_smooth": float(follower["acceleration_smooth"])
                    if pd.notna(follower["acceleration_smooth"])
                    else np.nan,
                    "x_f": float(follower["x"]),
                    "y_f": float(follower["y"]),
                    "x_l": float(leader["x"]),
                    "y_l": float(leader["y"]),
                }
            )

    return pd.DataFrame(observations)


def extract_following_observations_kinematic(
    timestep_df: pd.DataFrame,
    min_speed_mps: float,
    min_spacing_m: float,
    max_spacing_m: float,
    min_headway_s: float,
    max_headway_s: float,
    lateral_threshold_m: float,
    heading_threshold_deg: float,
) -> pd.DataFrame:
    if timestep_df.empty:
        return pd.DataFrame()

    heading_threshold = math.radians(heading_threshold_deg)
    observations = []

    for (_, timestamp), frame in timestep_df.groupby(["scenario_id", "timestamp"], sort=False):
        frame = frame.reset_index(drop=True)
        n = len(frame)
        if n < 2:
            continue

        x = frame["x"].to_numpy(float)
        y = frame["y"].to_numpy(float)
        heading = frame["heading"].to_numpy(float)
        speed = frame["speed"].to_numpy(float)
        speed_smooth = frame["speed_smooth"].to_numpy(float)
        length = frame["length"].to_numpy(float)
        track_id = frame["track_id"].to_numpy(int)
        is_sdc = frame["is_sdc"].to_numpy(bool)
        acceleration = frame["acceleration"].to_numpy(float)
        acceleration_smooth = frame["acceleration_smooth"].to_numpy(float)

        for follower_idx in range(n):
            if speed[follower_idx] < min_speed_mps:
                continue

            cos_h = math.cos(float(heading[follower_idx]))
            sin_h = math.sin(float(heading[follower_idx]))
            dx = x - x[follower_idx]
            dy = y - y[follower_idx]
            longitudinal = dx * cos_h + dy * sin_h
            lateral = -dx * sin_h + dy * cos_h
            heading_delta = np.abs((heading - heading[follower_idx] + math.pi) % (2 * math.pi) - math.pi)
            spacing_all = longitudinal - 0.5 * length - 0.5 * length[follower_idx]

            valid = (
                (np.arange(n) != follower_idx)
                & (longitudinal > 0)
                & (np.abs(lateral) <= lateral_threshold_m)
                & (heading_delta <= heading_threshold)
                & (spacing_all >= min_spacing_m)
                & (spacing_all <= max_spacing_m)
            )
            if not np.any(valid):
                continue

            valid_indices = np.where(valid)[0]
            leader_idx = int(valid_indices[np.argmin(spacing_all[valid])])
            spacing = float(spacing_all[leader_idx])
            time_headway = spacing / speed[follower_idx]
            if time_headway < min_headway_s or time_headway > max_headway_s:
                continue

            if bool(is_sdc[leader_idx]) and not bool(is_sdc[follower_idx]):
                case_type = "HV-following-AV-proxy"
            elif not bool(is_sdc[leader_idx]) and not bool(is_sdc[follower_idx]):
                case_type = "HV-following-HV"
            else:
                continue

            relative_speed = speed[follower_idx] - speed[leader_idx]
            ttc = spacing / relative_speed if relative_speed > 0 else np.nan

            observations.append(
                {
                    "scenario_id": frame["scenario_id"].iloc[0],
                    "timestamp": float(timestamp),
                    "t_idx": int(frame["t_idx"].iloc[0]),
                    "lane_id": -1,
                    "lane_type": np.nan,
                    "speed_limit_mph": np.nan,
                    "case_type": case_type,
                    "leader_id": int(track_id[leader_idx]),
                    "follower_id": int(track_id[follower_idx]),
                    "spacing": float(spacing),
                    "time_headway": float(time_headway),
                    "relative_speed": float(relative_speed),
                    "ttc": float(ttc) if np.isfinite(ttc) else np.nan,
                    "speed_f": float(speed[follower_idx]),
                    "speed_l": float(speed[leader_idx]),
                    "speed_f_smooth": float(speed_smooth[follower_idx])
                    if np.isfinite(speed_smooth[follower_idx])
                    else np.nan,
                    "speed_l_smooth": float(speed_smooth[leader_idx])
                    if np.isfinite(speed_smooth[leader_idx])
                    else np.nan,
                    "acceleration_f": float(acceleration[follower_idx])
                    if np.isfinite(acceleration[follower_idx])
                    else np.nan,
                    "acceleration_f_smooth": float(acceleration_smooth[follower_idx])
                    if np.isfinite(acceleration_smooth[follower_idx])
                    else np.nan,
                    "x_f": float(x[follower_idx]),
                    "y_f": float(y[follower_idx]),
                    "x_l": float(x[leader_idx]),
                    "y_l": float(y[leader_idx]),
                }
            )

    return pd.DataFrame(observations)


def segment_events(
    observations: pd.DataFrame,
    min_duration_s: float,
    max_gap_s: float,
    accel_limit_mps2: float,
) -> pd.DataFrame:
    if observations.empty:
        return pd.DataFrame()

    events = []
    key_cols = ["scenario_id", "case_type", "leader_id", "follower_id", "lane_id"]
    event_counter = 0

    for key, frame in observations.groupby(key_cols, sort=False):
        frame = frame.sort_values("timestamp").copy()
        gaps = frame["timestamp"].diff().fillna(0.0)
        segment_id = (gaps > max_gap_s).cumsum()
        for _, segment in frame.groupby(segment_id):
            duration = float(segment["timestamp"].iloc[-1] - segment["timestamp"].iloc[0])
            if duration < min_duration_s:
                continue
            decel = -segment.loc[segment["acceleration_f"] < 0, "acceleration_f"]
            accel_smooth = segment["acceleration_f_smooth"].dropna()
            accel_smooth_physical = accel_smooth[accel_smooth.abs() <= accel_limit_mps2]
            accel_outlier_rate = (
                1.0 - len(accel_smooth_physical) / len(accel_smooth)
                if len(accel_smooth)
                else np.nan
            )
            pos_accel_smooth = accel_smooth_physical[accel_smooth_physical > 0]
            decel_smooth = -accel_smooth_physical[accel_smooth_physical < 0]
            events.append(
                {
                    "event_id": event_counter,
                    "scenario_id": key[0],
                    "case_type": key[1],
                    "leader_id": key[2],
                    "follower_id": key[3],
                    "lane_id": key[4],
                    "lane_type": segment["lane_type"].dropna().mode().iloc[0]
                    if "lane_type" in segment.columns and not segment["lane_type"].dropna().empty
                    else np.nan,
                    "speed_limit_mph": float(segment["speed_limit_mph"].dropna().median())
                    if "speed_limit_mph" in segment.columns and not segment["speed_limit_mph"].dropna().empty
                    else np.nan,
                    "start_time": float(segment["timestamp"].iloc[0]),
                    "end_time": float(segment["timestamp"].iloc[-1]),
                    "duration_s": duration,
                    "n_steps": int(len(segment)),
                    "mean_speed_f": float(segment["speed_f"].mean()),
                    "std_speed_f": float(segment["speed_f"].std(ddof=0)),
                    "mean_speed_f_smooth": float(segment["speed_f_smooth"].mean()),
                    "std_speed_f_smooth": float(segment["speed_f_smooth"].std(ddof=0)),
                    "mean_spacing": float(segment["spacing"].mean()),
                    "std_spacing": float(segment["spacing"].std(ddof=0)),
                    "mean_time_headway": float(segment["time_headway"].mean()),
                    "std_time_headway": float(segment["time_headway"].std(ddof=0)),
                    "max_acceleration": float(segment["acceleration_f"].max()),
                    "mean_deceleration": float(decel.mean()) if len(decel) else np.nan,
                    "max_acceleration_smooth": float(accel_smooth_physical.max())
                    if len(accel_smooth_physical)
                    else np.nan,
                    "p95_acceleration_smooth": float(pos_accel_smooth.quantile(0.95))
                    if len(pos_accel_smooth)
                    else np.nan,
                    "mean_deceleration_smooth": float(decel_smooth.mean())
                    if len(decel_smooth)
                    else np.nan,
                    "p95_deceleration_smooth": float(decel_smooth.quantile(0.95))
                    if len(decel_smooth)
                    else np.nan,
                    "accel_outlier_rate": float(accel_outlier_rate)
                    if np.isfinite(accel_outlier_rate)
                    else np.nan,
                    "min_ttc": float(segment["ttc"].min()) if segment["ttc"].notna().any() else np.nan,
                }
            )
            event_counter += 1

    return pd.DataFrame(events)


def summarize_idm_change(events: pd.DataFrame, metrics: dict[str, str] | None = None) -> pd.DataFrame:
    if events.empty or events["case_type"].nunique() < 2:
        return pd.DataFrame()

    if metrics is None:
        metrics = {
            "mean_time_headway": "T",
            "max_acceleration": "a",
            "mean_deceleration": "b",
        }
    rows = []
    for col, label in metrics.items():
        case_b = events.loc[events["case_type"] == "HV-following-HV", col].dropna()
        case_a = events.loc[events["case_type"] == "HV-following-AV-proxy", col].dropna()
        if case_a.empty or case_b.empty:
            continue
        base = float(case_b.mean())
        av = float(case_a.mean())
        rv = (av - base) / base * 100 if base != 0 else np.nan
        rows.append(
            {
                "idm_parameter": label,
                "metric": col,
                "case_b_hv_hv_mean": base,
                "case_a_hv_av_proxy_mean": av,
                "relative_change_percent": rv,
                "case_b_n": int(len(case_b)),
                "case_a_n": int(len(case_a)),
            }
        )
    return pd.DataFrame(rows)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Glob for Waymo Motion TFRecord files.")
    parser.add_argument("--output-dir", default="data/processed")
    parser.add_argument("--max-scenarios", type=int, default=20)
    parser.add_argument(
        "--scenario-ids-file",
        default=None,
        help="Optional text/CSV file containing scenario_id values to process.",
    )
    parser.add_argument("--min-duration-s", type=float, default=5.0)
    parser.add_argument("--max-gap-s", type=float, default=0.25)
    parser.add_argument("--min-speed-mps", type=float, default=2.0)
    parser.add_argument("--min-spacing-m", type=float, default=3.0)
    parser.add_argument("--max-spacing-m", type=float, default=80.0)
    parser.add_argument("--min-headway-s", type=float, default=0.3)
    parser.add_argument("--max-headway-s", type=float, default=6.0)
    parser.add_argument("--lateral-threshold-m", type=float, default=1.5)
    parser.add_argument("--heading-threshold-deg", type=float, default=15.0)
    parser.add_argument("--smoothing-window", type=int, default=7)
    parser.add_argument("--accel-limit-mps2", type=float, default=8.0)
    parser.add_argument(
        "--matching-method",
        choices=["kinematic", "lane"],
        default="kinematic",
        help="kinematic is fast and suitable for the first pilot; lane uses map projection.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    input_paths = sorted(glob.glob(args.input))
    if not input_paths:
        raise SystemExit(f"No input files matched: {args.input}")

    scenario_ids = None
    if args.scenario_ids_file:
        scenario_ids = set()
        with open(args.scenario_ids_file, "r", encoding="utf-8-sig") as f:
            for line in f:
                value = line.strip().split(",")[0]
                if value and value != "scenario_id":
                    scenario_ids.add(value)
        if not scenario_ids:
            raise SystemExit(f"No scenario ids found in {args.scenario_ids_file}")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    all_timesteps = []
    all_observations = []
    for idx, scenario in enumerate(iter_scenarios(input_paths, args.max_scenarios, scenario_ids), start=1):
        if args.matching_method == "lane":
            timestep_df = scenario_to_timestep_rows(
                scenario,
                lateral_threshold_m=args.lateral_threshold_m,
                heading_threshold_deg=args.heading_threshold_deg,
                smoothing_window=args.smoothing_window,
            )
        else:
            timestep_df = scenario_to_timestep_rows_kinematic(
                scenario,
                smoothing_window=args.smoothing_window,
            )
        if timestep_df.empty:
            continue
        if args.matching_method == "lane":
            observations = extract_following_observations(
                timestep_df,
                min_speed_mps=args.min_speed_mps,
                min_spacing_m=args.min_spacing_m,
                max_spacing_m=args.max_spacing_m,
                min_headway_s=args.min_headway_s,
                max_headway_s=args.max_headway_s,
            )
        else:
            observations = extract_following_observations_kinematic(
                timestep_df,
                min_speed_mps=args.min_speed_mps,
                min_spacing_m=args.min_spacing_m,
                max_spacing_m=args.max_spacing_m,
                min_headway_s=args.min_headway_s,
                max_headway_s=args.max_headway_s,
                lateral_threshold_m=args.lateral_threshold_m,
                heading_threshold_deg=args.heading_threshold_deg,
            )
        all_timesteps.append(timestep_df)
        if not observations.empty:
            all_observations.append(observations)
        print(
            f"[{idx}] scenario={scenario.scenario_id} "
            f"tracks={len(scenario.tracks)} observations={len(observations)}"
        )

    if not all_timesteps:
        raise SystemExit("No valid timestep observations extracted.")

    timestep_table = pd.concat(all_timesteps, ignore_index=True)
    timestep_table.to_parquet(output_dir / "timestep_observations.parquet", index=False)

    if not all_observations:
        print("No following observations found. Try relaxing filters or processing more scenarios.")
        return

    following_table = pd.concat(all_observations, ignore_index=True)
    following_table.to_parquet(output_dir / "following_observations.parquet", index=False)

    events = segment_events(
        following_table,
        min_duration_s=args.min_duration_s,
        max_gap_s=args.max_gap_s,
        accel_limit_mps2=args.accel_limit_mps2,
    )
    events.to_csv(output_dir / "following_events.csv", index=False, encoding="utf-8-sig")

    summary = summarize_idm_change(events)
    if not summary.empty:
        summary.to_csv(output_dir / "idm_relative_change_summary.csv", index=False, encoding="utf-8-sig")

    robust_summary = summarize_idm_change(
        events,
        metrics={
            "mean_time_headway": "T",
            "p95_acceleration_smooth": "a",
            "mean_deceleration_smooth": "b",
        },
    )
    if not robust_summary.empty:
        robust_summary.to_csv(
            output_dir / "idm_relative_change_summary_robust.csv",
            index=False,
            encoding="utf-8-sig",
        )

    print("\nExtraction complete")
    print(f"timestep rows: {len(timestep_table)}")
    print(f"following rows: {len(following_table)}")
    print(f"events: {len(events)}")
    if not events.empty:
        print(events["case_type"].value_counts().to_string())


if __name__ == "__main__":
    main()

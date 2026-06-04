"""ROS execution runner for loopback smoke experiments."""

from __future__ import annotations

import json
import math
import os
import signal
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from nav2_playground_eval.commander import CommanderUnavailable
from nav2_playground_eval.metrics.path_length import path_length

LAUNCH_READY_TIMEOUT_S = 45.0
TOTAL_BUDGET_OVERHEAD_S = 90.0
MAX_LAUNCH_RETRIES = 2


def run_ros_navigation(
    root: Path,
    plugin_id: str,
    scenario: dict[str, Any],
    benchmark_id: str,
    seed: int,
    output_dir: Path,
) -> dict[str, Any]:
    """Launch the scenario through Nav2 loopback and write a metrics artifact.

    The function never raises for runtime failures (launch crash, action
    timeout, missing dependencies). It always writes ``metrics.json`` so
    downstream batch reporting can summarise the failure honestly.
    """

    output_dir.mkdir(parents=True, exist_ok=True)
    launch_log = output_dir / "launch.log"

    runtime_timeout = float(scenario.get("runtime", {}).get("timeout_s", 90))
    deadline = time.monotonic() + runtime_timeout + TOTAL_BUDGET_OVERHEAD_S

    params_file: Path | None = None
    process: subprocess.Popen | None = None
    result: dict[str, Any] | None = None

    try:
        params_file = _write_nav2_params(root, plugin_id, scenario, output_dir)
        last_exc: Exception | None = None
        for attempt in range(MAX_LAUNCH_RETRIES + 1):
            try:
                process = _start_loopback_launch(root, scenario, params_file, launch_log)
                ready_budget = min(LAUNCH_READY_TIMEOUT_S, max(1.0, deadline - time.monotonic()))
                _wait_for_nav2_active(process, launch_log, timeout_s=ready_budget)
                last_exc = None
                break
            except (TimeoutError, RuntimeError) as exc:
                last_exc = exc
                if process is not None:
                    _stop_process(process)
                    process = None
                if attempt < MAX_LAUNCH_RETRIES and time.monotonic() < deadline - 30:
                    try:
                        with launch_log.open("a", encoding="utf-8") as handle:
                            handle.write(
                                f"\n[runner] launch attempt {attempt + 1} failed ({exc}); retrying\n"
                            )
                    except OSError:
                        pass
                    time.sleep(3)
                    continue
                raise
        if last_exc is not None:
            raise last_exc
        result = _navigate_with_simple_commander(
            plugin_id, scenario, benchmark_id, seed, deadline=deadline, output_dir=output_dir
        )
    except (TimeoutError, RuntimeError, CommanderUnavailable, FileNotFoundError) as exc:
        result = _failure_result(
            plugin_id, scenario, benchmark_id, seed, _classify_error(exc), str(exc)
        )
    except Exception as exc:  # pragma: no cover - safety net for unexpected failures
        result = _failure_result(
            plugin_id, scenario, benchmark_id, seed, "exception", repr(exc)
        )
    finally:
        if process is not None:
            _stop_process(process)
        _warn_about_residual_processes(launch_log)

    artifacts = result.setdefault("artifacts", {})
    artifacts.setdefault("summary_csv", "summary.csv")
    artifacts.setdefault("report_html", "report.html")
    artifacts.setdefault("report_md", "report.md")
    artifacts.setdefault("run_md", "run.md")
    artifacts["launch_log"] = "launch.log"
    if params_file is not None:
        artifacts["params_file"] = params_file.name

    (output_dir / "metrics.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result


def _write_nav2_params(
    root: Path,
    plugin_id: str,
    scenario: dict[str, Any],
    output_dir: Path,
) -> Path:
    base_path = root / "src" / "nav2_playground_bringup" / "params" / "nav2_base.yaml"
    params = _load_yaml(base_path)

    overlay_path = _plugin_overlay_path(root, plugin_id)
    if overlay_path:
        _deep_update(params, _load_yaml(overlay_path))

    params.setdefault("map_server", {}).setdefault("ros__parameters", {})["yaml_filename"] = str(
        _scenario_map_path(root, scenario)
    )

    params_file = output_dir / "nav2_params.generated.yaml"
    params_file.write_text(yaml.safe_dump(params, sort_keys=False), encoding="utf-8")
    return params_file


def _start_loopback_launch(
    root: Path,
    scenario: dict[str, Any],
    params_file: Path,
    launch_log: Path,
) -> subprocess.Popen:
    start = scenario["task"]["start"]
    sim = scenario["sim"]
    map_path = _scenario_map_path(root, scenario)
    command = [
        "ros2",
        "launch",
        str(sim["launch_package"]),
        str(sim["launch_file"]),
        f"map:={map_path}",
        f"params_file:={params_file}",
        "use_rviz:=false",
        f"initial_x:={float(start['x'])}",
        f"initial_y:={float(start['y'])}",
        f"initial_yaw:={float(start.get('yaw', 0.0))}",
    ]
    handle = launch_log.open("w", encoding="utf-8")
    try:
        process = subprocess.Popen(
            command,
            stdout=handle,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        handle.close()
        return process
    except FileNotFoundError as exc:
        handle.close()
        raise RuntimeError(
            "ros2 command not found; source ROS 2 Jazzy before ROS execution"
        ) from exc


def _wait_for_nav2_active(
    process: subprocess.Popen,
    launch_log: Path,
    timeout_s: float,
) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"loopback launch exited early with code {process.returncode}")
        text = (
            launch_log.read_text(encoding="utf-8", errors="replace")
            if launch_log.exists()
            else ""
        )
        if any(
            "lifecycle_manager_navigation" in line and "Managed nodes are active" in line
            for line in text.splitlines()
        ):
            return
        if "loopback_simulator" in text and "process has died" in text:
            raise RuntimeError(f"loopback simulator died during launch; see {launch_log}")
        if "Failed to bring up all requested nodes" in text:
            raise RuntimeError(
                f"Nav2 lifecycle bringup aborted (TF or activation race); see {launch_log}"
            )
        time.sleep(0.5)
    raise TimeoutError(f"Nav2 did not become active within {timeout_s:.0f}s; see {launch_log}")


def _navigate_with_simple_commander(
    plugin_id: str,
    scenario: dict[str, Any],
    benchmark_id: str,
    seed: int,
    deadline: float,
    output_dir: Path | None = None,
) -> dict[str, Any]:
    try:
        import rclpy
        from geometry_msgs.msg import PoseStamped, Twist
        from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
        from nav_msgs.msg import Odometry
    except ImportError as exc:
        raise CommanderUnavailable("ROS execution requires Nav2 Simple Commander") from exc

    rclpy.init()
    navigator = BasicNavigator()
    odom_points: list[dict[str, float]] = []
    last_odom_pose: dict[str, float] | None = None
    last_feedback_pose: dict[str, float] | None = None
    cmd_speeds: list[float] = []
    cmd_speed_diffs: list[float] = []

    def odom_callback(msg: Odometry) -> None:
        nonlocal last_odom_pose
        pose = msg.pose.pose
        last_odom_pose = {
            "x": float(pose.position.x),
            "y": float(pose.position.y),
            "yaw": _yaw_from_quaternion(pose.orientation),
        }
        if not odom_points or math.hypot(
            last_odom_pose["x"] - odom_points[-1]["x"],
            last_odom_pose["y"] - odom_points[-1]["y"],
        ) > 0.01:
            odom_points.append({"x": last_odom_pose["x"], "y": last_odom_pose["y"]})

    cmd_samples: list[dict[str, float]] = []

    def cmd_vel_callback(msg: Twist) -> None:
        speed = abs(float(msg.linear.x))
        if cmd_speeds:
            cmd_speed_diffs.append(abs(speed - cmd_speeds[-1]))
        cmd_speeds.append(speed)
        cmd_samples.append(
            {
                "t": time.monotonic(),
                "linear_x": float(msg.linear.x),
                "angular_z": float(msg.angular.z),
            }
        )

    navigator.create_subscription(Odometry, "/odom", odom_callback, 20)
    navigator.create_subscription(Twist, "/cmd_vel", cmd_vel_callback, 20)

    scenario_timeout_s = float(scenario.get("runtime", {}).get("timeout_s", 90))
    goals = scenario["task"]["goals"]
    started = 0.0
    timeout = False
    success = True
    error_code: str | None = None
    recovery_count = 0

    try:
        action_wait = max(1.0, min(10.0, deadline - time.monotonic()))
        if not navigator.nav_to_pose_client.wait_for_server(timeout_sec=action_wait):
            raise TimeoutError("NavigateToPose action server was not available")
        started = time.monotonic()
        for goal in goals:
            pose = _pose_stamped(PoseStamped, goal)
            accepted = navigator.goToPose(pose)
            if not accepted:
                success = False
                error_code = "goal_rejected"
                break

            while not navigator.isTaskComplete():
                feedback = navigator.getFeedback()
                if feedback is not None:
                    recovery_count = max(
                        recovery_count,
                        int(getattr(feedback, "number_of_recoveries", 0)),
                    )
                    feedback_pose = _feedback_pose(feedback)
                    if feedback_pose is not None:
                        last_feedback_pose = feedback_pose
                now = time.monotonic()
                if now - started > scenario_timeout_s or now >= deadline:
                    timeout = True
                    success = False
                    error_code = "timeout"
                    navigator.cancelTask()
                    break
                time.sleep(0.2)

            if timeout:
                break
            task_result = navigator.getResult()
            if task_result != TaskResult.SUCCEEDED:
                success = False
                error_code = task_result.name.lower()
                break
    finally:
        navigator.destroy_node()
        rclpy.shutdown()

    elapsed = time.monotonic() - started if started > 0.0 else 0.0
    goal = goals[-1]
    final_pose = last_feedback_pose or last_odom_pose or scenario["task"]["start"]
    distance_m = path_length(odom_points) if len(odom_points) > 1 else path_length(
        [scenario["task"]["start"], *goals]
    )
    final_error = math.hypot(
        float(goal["x"]) - float(final_pose["x"]),
        float(goal["y"]) - float(final_pose["y"]),
    )
    final_yaw_error = _angle_distance(
        float(goal.get("yaw", 0.0)),
        float(final_pose.get("yaw", 0.0)),
    )
    if cmd_speeds:
        mean_speed = sum(cmd_speeds) / len(cmd_speeds)
        max_speed = max(cmd_speeds)
    else:
        mean_speed = distance_m / elapsed if elapsed > 0.0 else 0.0
        max_speed = mean_speed
    smoothness = sum(cmd_speed_diffs) / len(cmd_speed_diffs) if cmd_speed_diffs else 0.0

    artifacts: dict[str, str] = {
        "summary_csv": "summary.csv",
        "report_html": "report.html",
        "report_md": "report.md",
        "run_md": "run.md",
    }

    if output_dir is not None:
        if odom_points:
            traj_path = output_dir / "trajectory.csv"
            with traj_path.open("w", encoding="utf-8") as handle:
                handle.write("x,y\n")
                for point in odom_points:
                    handle.write(f"{point['x']},{point['y']}\n")
            artifacts["trajectory_csv"] = "trajectory.csv"
        if cmd_samples:
            cmd_path = output_dir / "cmd_vel.csv"
            t0 = cmd_samples[0]["t"]
            with cmd_path.open("w", encoding="utf-8") as handle:
                handle.write("t,linear_x,angular_z\n")
                for sample in cmd_samples:
                    handle.write(
                        f"{sample['t'] - t0},{sample['linear_x']},{sample['angular_z']}\n"
                    )
            artifacts["cmd_vel_csv"] = "cmd_vel.csv"

    return {
        "schema_version": 1,
        "run": {
            "plugin_id": plugin_id,
            "scenario_id": scenario["id"],
            "benchmark_id": benchmark_id,
            "seed": seed,
            "ros_distro": os.environ.get("ROS_DISTRO", "jazzy"),
            "execution_mode": "ros",
            "started_at": datetime.now(UTC).isoformat(),
        },
        "outcome": {
            "success": success,
            "timeout": timeout,
            "error_code": error_code,
        },
        "metrics": {
            "time_to_goal_s": round(elapsed, 3),
            "distance_traveled_m": round(distance_m, 3),
            "final_position_error_m": round(final_error, 3),
            "final_yaw_error_rad": round(final_yaw_error, 3),
            "mean_cmd_speed_mps": round(mean_speed, 3),
            "max_cmd_speed_mps": round(max_speed, 3),
            "cmd_vel_smoothness": round(smoothness, 4),
            "recovery_count": recovery_count,
        },
        "artifacts": artifacts,
    }


def _failure_result(
    plugin_id: str,
    scenario: dict[str, Any],
    benchmark_id: str,
    seed: int,
    error_code: str,
    message: str,
) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "run": {
            "plugin_id": plugin_id,
            "scenario_id": scenario.get("id", "unknown"),
            "benchmark_id": benchmark_id,
            "seed": seed,
            "ros_distro": os.environ.get("ROS_DISTRO", "jazzy"),
            "execution_mode": "ros",
            "started_at": datetime.now(UTC).isoformat(),
        },
        "outcome": {
            "success": False,
            "timeout": error_code == "timeout",
            "error_code": error_code,
            "message": message,
        },
        "metrics": {
            "time_to_goal_s": 0.0,
            "distance_traveled_m": 0.0,
            "final_position_error_m": 0.0,
            "final_yaw_error_rad": 0.0,
            "mean_cmd_speed_mps": 0.0,
            "max_cmd_speed_mps": 0.0,
            "cmd_vel_smoothness": 0.0,
            "recovery_count": 0,
        },
        "artifacts": {
            "summary_csv": "summary.csv",
            "report_html": "report.html",
            "report_md": "report.md",
            "run_md": "run.md",
        },
    }


def _classify_error(exc: BaseException) -> str:
    if isinstance(exc, TimeoutError):
        return "timeout"
    if isinstance(exc, CommanderUnavailable):
        return "commander_unavailable"
    if isinstance(exc, FileNotFoundError):
        return "missing_dependency"
    return "launch_failed"


def _pose_stamped(pose_type: type, pose: dict[str, Any]):
    msg = pose_type()
    msg.header.frame_id = "map"
    msg.pose.position.x = float(pose["x"])
    msg.pose.position.y = float(pose["y"])
    qz, qw = _yaw_to_quaternion(float(pose.get("yaw", 0.0)))
    msg.pose.orientation.z = qz
    msg.pose.orientation.w = qw
    return msg


def _feedback_pose(feedback: Any) -> dict[str, float] | None:
    if feedback is None or not hasattr(feedback, "current_pose"):
        return None
    pose = feedback.current_pose.pose
    return {
        "x": float(pose.position.x),
        "y": float(pose.position.y),
        "yaw": _yaw_from_quaternion(pose.orientation),
    }


def _stop_process(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    pgid = _process_group(process)
    if pgid is None:
        return
    _signal_group(pgid, signal.SIGINT)
    try:
        process.wait(timeout=8.0)
        return
    except subprocess.TimeoutExpired:
        _signal_group(pgid, signal.SIGTERM)
    try:
        process.wait(timeout=5.0)
        return
    except subprocess.TimeoutExpired:
        _signal_group(pgid, signal.SIGKILL)
        try:
            process.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            pass


def _process_group(process: subprocess.Popen) -> int | None:
    try:
        return os.getpgid(process.pid)
    except (ProcessLookupError, PermissionError):
        return None


def _signal_group(pgid: int, sig: int) -> None:
    try:
        os.killpg(pgid, sig)
    except ProcessLookupError:
        pass


def _warn_about_residual_processes(launch_log: Path) -> None:
    patterns = (
        "nav2_playground_bringup",
        "loopback_simulator",
        "nav2_container",
    )
    try:
        completed = subprocess.run(
            ["pgrep", "-af", "|".join(patterns)],
            check=False,
            capture_output=True,
            text=True,
            timeout=2.0,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return
    own_pid = os.getpid()
    lines = []
    for line in completed.stdout.splitlines():
        parts = line.split(maxsplit=1)
        if not parts:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        if pid == own_pid:
            continue
        lines.append(line)
    if not lines:
        return
    warning = "WARNING: residual repo-owned processes after ROS run:\n" + "\n".join(lines)
    print(warning)
    try:
        with launch_log.open("a", encoding="utf-8") as handle:
            handle.write("\n" + warning + "\n")
    except OSError:
        pass


def _plugin_overlay_path(root: Path, plugin_id: str) -> Path | None:
    registry = _load_yaml(root / "registry" / "plugins.yaml")
    for plugin in registry.get("plugins", []):
        if plugin.get("id") != plugin_id:
            continue
        overlay = plugin.get("nav2", {}).get("params_overlay")
        if not overlay:
            return None
        overlay_path = root / overlay
        if overlay_path.exists():
            return overlay_path
        manifest = plugin.get("manifest")
        if manifest:
            candidate = root / Path(manifest).parent / overlay
            if candidate.exists():
                return candidate
        raise FileNotFoundError(f"params overlay missing for {plugin_id}: {overlay}")
    raise KeyError(f"unknown plugin id: {plugin_id}")


def _scenario_map_path(root: Path, scenario: dict[str, Any]) -> Path:
    map_info = scenario["map"]
    candidate = Path(map_info["path"])
    if candidate.is_absolute():
        return candidate
    package = map_info["package"]
    source_path = root / "src" / package / candidate
    if source_path.exists():
        return source_path
    install_path = root / "install" / package / "share" / package / candidate
    if install_path.exists():
        return install_path
    return source_path


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must contain a YAML mapping")
    return data


def _deep_update(target: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(target.get(key), dict):
            _deep_update(target[key], value)
        else:
            target[key] = value
    return target


def _yaw_to_quaternion(yaw: float) -> tuple[float, float]:
    half = yaw * 0.5
    return math.sin(half), math.cos(half)


def _yaw_from_quaternion(quaternion: Any) -> float:
    return math.atan2(
        2.0 * (quaternion.w * quaternion.z + quaternion.x * quaternion.y),
        1.0 - 2.0 * (quaternion.y * quaternion.y + quaternion.z * quaternion.z),
    )


def _angle_distance(target: float, actual: float) -> float:
    return abs(math.atan2(math.sin(target - actual), math.cos(target - actual)))

SHELL := /bin/bash

PYTHON ?= python3
ROS_DISTRO ?= jazzy
ROS_DOMAIN_ID ?= 79
BENCHMARK ?= smoke
PLUGIN ?= builtin_navfn_rpp
SCENARIO ?= static/empty_room_goal
RESULTS ?= results/latest
LEADERBOARD_SOURCE ?= results/baselines
LEADERBOARD_OUTPUT ?= results/leaderboard
DIFF_BASELINE ?= results/baselines
DIFF_CANDIDATE ?= results/latest
DIFF_OUTPUT ?= results/diff
LOCAL_ROS_SETUP ?= .local/ros-overlay/setup.bash
PYTHONPATH := src/nav2_playground_eval:src/nav2_playground_viz:$(PYTHONPATH)

VIZ_TARGET ?= results/latest

.PHONY: help setup build test smoke smoke-ros bench bench-ros report leaderboard diff viz list validate launch-loopback check-plugins baselines clean

help:
	@echo "nav2-playground Makefile targets"
	@echo ""
	@echo "  make setup            Install ROS deps where possible; stage .local/ros-overlay fallback."
	@echo "  make build            Run make validate then colcon build --symlink-install."
	@echo "  make test             colcon test (or pytest fallback if colcon is missing)."
	@echo "  make validate         Validate registries, manifests, scenarios, and benchmarks."
	@echo "  make smoke            Metadata-mode smoke benchmark; writes results/latest/."
	@echo "  make smoke-ros        Real-Nav2 smoke benchmark via ROS; needs /opt/ros/jazzy."
	@echo "  make bench            Metadata-mode benchmark (use BENCHMARK=<id> PLUGIN=<id>)."
	@echo "  make bench-ros        Real-Nav2 benchmark (use BENCHMARK=<id> PLUGIN=<id>)."
	@echo "  make launch-loopback  ros2 launch loopback Nav2 for a scenario (SCENARIO=<id>)."
	@echo "  make check-plugins    Confirm pluginlib discovery via ros2 / install share fallback."
	@echo "  make baselines        Regenerate results/baselines/ for the builtin stacks."
	@echo "  make leaderboard      Aggregate results/baselines/ into a cross-plugin comparison."
	@echo "  make diff             Compare a candidate sweep (DIFF_CANDIDATE) against baselines."
	@echo "  make viz              Render trajectory.png / cmd_vel.png under VIZ_TARGET (needs matplotlib)."
	@echo "  make report           Re-render report.html / run.md from results/latest/metrics.json."
	@echo "  make list             List plugins, scenarios, and benchmarks from the registry."
	@echo "  make clean            Remove build/ install/ log/ results/latest/."
	@echo ""
	@echo "Common overrides: BENCHMARK=<id> PLUGIN=<id> SCENARIO=<id> ROS_DOMAIN_ID=<n>."
	@echo "See docs/execution_modes.md for metadata vs ROS mode trade-offs."

setup:
	@if command -v rosdep >/dev/null 2>&1; then \
		bash docker/rosdep.sh || echo "rosdep install did not complete; continuing with local bootstrap."; \
	else \
		echo "rosdep not found; install ROS 2 Jazzy dependencies before ROS builds."; \
	fi
	@bash tools/scripts/bootstrap_loopback_sim.sh

build: validate
	@if command -v colcon >/dev/null 2>&1; then \
		source /opt/ros/$(ROS_DISTRO)/setup.bash 2>/dev/null || true; \
		if [ -f $(LOCAL_ROS_SETUP) ]; then source $(LOCAL_ROS_SETUP); fi; \
		colcon build --symlink-install; \
	else \
		echo "colcon not found; metadata validation passed, ROS build skipped."; \
	fi

test:
	@if command -v colcon >/dev/null 2>&1; then \
		source /opt/ros/$(ROS_DISTRO)/setup.bash 2>/dev/null || true; \
		if [ -f $(LOCAL_ROS_SETUP) ]; then source $(LOCAL_ROS_SETUP); fi; \
		colcon test --event-handlers console_direct+; \
	else \
		PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m pytest -q src/nav2_playground_eval/test; \
	fi

smoke: validate
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli bench \
		--benchmark smoke \
		--plugin $(PLUGIN) \
		--output-dir $(RESULTS) \
		--execution-mode metadata

smoke-ros: build
	source /opt/ros/$(ROS_DISTRO)/setup.bash && \
	if [ -f $(LOCAL_ROS_SETUP) ]; then source $(LOCAL_ROS_SETUP); fi && \
	source install/setup.bash && \
	ROS_DOMAIN_ID=$(ROS_DOMAIN_ID) PYTHONPATH=src/nav2_playground_eval:src/nav2_playground_viz:$${PYTHONPATH:-} $(PYTHON) -m nav2_playground_eval.cli bench \
		--benchmark smoke \
		--plugin $(PLUGIN) \
		--output-dir $(RESULTS) \
		--execution-mode ros

bench: validate
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli bench \
		--benchmark $(BENCHMARK) \
		--plugin $(PLUGIN) \
		--output-dir $(RESULTS) \
		--execution-mode metadata

bench-ros: build
	source /opt/ros/$(ROS_DISTRO)/setup.bash && \
	if [ -f $(LOCAL_ROS_SETUP) ]; then source $(LOCAL_ROS_SETUP); fi && \
	source install/setup.bash && \
	ROS_DOMAIN_ID=$(ROS_DOMAIN_ID) PYTHONPATH=src/nav2_playground_eval:src/nav2_playground_viz:$${PYTHONPATH:-} $(PYTHON) -m nav2_playground_eval.cli bench \
		--benchmark $(BENCHMARK) \
		--plugin $(PLUGIN) \
		--output-dir $(RESULTS) \
		--execution-mode ros

report:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli report $(RESULTS)

list:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli list plugins
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli list scenarios
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli list benchmarks

validate:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli validate

launch-loopback:
	source /opt/ros/$(ROS_DISTRO)/setup.bash && \
	if [ -f $(LOCAL_ROS_SETUP) ]; then source $(LOCAL_ROS_SETUP); fi && \
	source install/setup.bash 2>/dev/null || true && \
	ROS_DOMAIN_ID=$(ROS_DOMAIN_ID) $(PYTHON) tools/scripts/launch_loopback_for_scenario.py $(SCENARIO)

baselines:
	bash tools/scripts/regenerate_baselines.sh $(PYTHON)

leaderboard:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli leaderboard \
		--source-dir $(LEADERBOARD_SOURCE) \
		--output-dir $(LEADERBOARD_OUTPUT)

diff:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli diff \
		--baseline-dir $(DIFF_BASELINE) \
		--candidate-dir $(DIFF_CANDIDATE) \
		--output-dir $(DIFF_OUTPUT)

viz:
	PYTHONPATH=$(PYTHONPATH) $(PYTHON) -m nav2_playground_eval.cli viz $(VIZ_TARGET)

check-plugins:
	@if [ -f /opt/ros/$(ROS_DISTRO)/setup.bash ]; then source /opt/ros/$(ROS_DISTRO)/setup.bash; fi; \
	if [ -f $(LOCAL_ROS_SETUP) ]; then source $(LOCAL_ROS_SETUP); fi; \
	if [ -f install/setup.bash ]; then source install/setup.bash; fi; \
	$(PYTHON) tools/scripts/check_plugin_discovery.py --repo-root .

clean:
	rm -rf build install log results/latest

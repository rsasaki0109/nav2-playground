# nav2_playground_bringup

Launch, params, maps, and RViz assets for nav2-playground experiments.

Common command:

```bash
ros2 launch nav2_playground_bringup loopback_nav2.launch.py
```

The launch files are intentionally thin wrappers over Nav2 bringup. Plugin
selection should happen through params overlays and benchmark metadata rather
than a custom navigation server.


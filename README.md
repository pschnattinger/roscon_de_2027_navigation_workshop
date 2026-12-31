# ROSCon DE 2027 Navigation Workshop

**Focus on new features within the Nav2 Stack**: a half-day, simulation-only
workshop on Nav2 Lyrical, with an emphasis on the MPPI controller and on writing
your own controller plugin.

Workshop documentation (GitHub Pages):
https://pschnattinger.github.io/roscon_de_2027_navigation_workshop/

## Programme

| Time          | Content                                              |
|---------------|------------------------------------------------------|
| 00:00 – 00:15 | Nav2 in a nutshell                                   |
| 00:15 – 00:35 | Dev Container setup and what is new in Nav2 Lyrical  |
| 00:35 – 01:10 | Mapping in the Nav2 minimal simulation (Lichtblick)  |
| 01:10 – 01:50 | Nav2 on your own map                                 |
| 01:50 – 02:05 | Break                                                |
| 02:05 – 03:05 | How MPPI works, tuning and an omnidirectional base   |
| 03:05 – 04:00 | Writing your own controller plugin                   |

## Requirements

- Laptop with Ubuntu, Docker, and VS Code with the Dev Containers extension
- Comfortable with ROS 2 and Nav2; basic Docker knowledge
- No robot hardware; everything runs in Gazebo or the Nav2 loopback simulator

## Repository layout

- `.devcontainer/`: the workshop Dev Container, built on `nav2_docker` Lyrical
  and published to `ghcr.io/pschnattinger/roscon_de_2027_navigation_workshop`
- `scripts/check_setup.sh`: pre-workshop check; run it on your laptop before the event
- `scripts/mppi_scenarios.py`: compares MPPI path-following variants on fixed driving scenarios
- `launch/`: workshop launch files, run with `ros2 launch launch/<file>` (no build needed)
- `config/`: workshop parameter files (e.g. the `slam_toolbox` settings)
- `lichtblick/`: the workshop layout for Lichtblick
- `maps/`: where your own maps are saved during the workshop
- `docs/`: workshop documentation (Sphinx), published to GitHub Pages
- `.github/workflows/`: docs build and deploy, Dev Container image, pre-commit checks

## Building the docs locally

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r docs/requirements.txt
sphinx-build -b html docs docs/_build/html
```

## License

BSD 2-Clause, see [LICENSE](LICENSE). The previous edition is at
[roscon_de_2025_navigation_workshop](https://github.com/pschnattinger/roscon_de_2025_navigation_workshop).

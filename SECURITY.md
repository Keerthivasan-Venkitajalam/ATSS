# Security policy

## What counts

- **The robot on a network:** the WiFi and the phone page of the ESP32 ([`firmware/`](firmware)), and the line between Raspberry Pi and ESP32. For example, a stranger who can start the robot, or a message that makes it ignore an edge.
- **Code that runs on your computer:** the scripts in this repository.

Only the latest version gets fixes. The folders in [`older_versions/`](older_versions) do not.

## Reporting a vulnerability

Please report it **privately** through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue or pull request for it.

Say what you found, how to reproduce it, the version or commit, and what someone could do with it. We aim to:

- acknowledge your report within **3 working days**,
- confirm or rule out the problem and share a plan within **10 working days**,
- publish a fix with a GitHub Security Advisory, and credit you unless you prefer otherwise.

## Danger without an attacker

A robot that falls, a battery or a regulator that gets hot, voltage on the charging pads while the robot is away: please report these in **public**, with the [bug form](https://github.com/Keerthivasan-Venkitajalam/ATSS/issues/new/choose), so that others are warned.

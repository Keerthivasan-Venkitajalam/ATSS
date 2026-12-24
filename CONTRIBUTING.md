# Contributing to ATSS

Thanks for helping. The most useful thing right now is a first build. If you print a part or order the board, please tell us what fits and what does not: use the form [I built or printed something](https://github.com/Keerthivasan-Venkitajalam/ATSS/issues/new/choose). Measured values help more than praise.

## The one rule

**Every part needs a purpose.** This goes for screws, sensors, functions, files and sentences. If something can go and nothing stops working, breaks or gets dangerous, it does not belong in ATSS.

- Adding something? Say in [WHY.md](docs/WHY.md) what fails without it, with a number from the simulator if there is one.
- Removing something? Move the last complete version to [`older_versions/`](older_versions) and add a line to its [README](older_versions/README.md). Do not delete it.

## Check a change

The commands and what they need are in the README under [Check it yourself](README.md#check-it-yourself). Run the ones for what you changed:

| You changed | Run |
|---|---|
| `core/`, `firmware/`, `pi/` | the tests, once without and once with `-DATSS_VACUUM`, then `python sim/bench.py --check` |
| how the robot drives, or the simulator | also `python ml/worlds.py 700`, `python sim/bench.py` and `python sim/edge_cases.py`, which write the published results |
| `ml/` | `python ml/stress.py`, and the two lines above, because the robot drives by what the network sees |
| `hardware/robot/` | `python hardware/robot/build.py`, then `python hardware/robot/check_fit.py` |
| `hardware/electronics/` | `python hardware/electronics/wiring.py`, then `board.py` with the Python of KiCad 10 |
| parts or prices | `python tools/parts_list.py` |
| any result, or the text of README, WHY or WORST_CASES | `python tools/write_docs.py`. Change the text there, not in the pages |

**Publish results that get worse, too.** Seeds from 300000, and painted tables 100 to 299, are for the final benchmark. Do not tune on them.

## Pull requests

- One topic per pull request. If you fix a fault in the code, add a test that fails without the fix.
- Say in plain words what changed and why.
- Say what you measured on hardware, what you simulated and what you assumed. Never mix the three.
- Add a line to [CHANGELOG.md](CHANGELOG.md) if someone who builds the robot would notice the change.
- Sign off every commit (`git commit -s`). By signing off you certify the [Developer Certificate of Origin](https://developercertificate.org/): you wrote the change or have the right to submit it under this project's [licences](LICENSES/README.md): Apache 2.0 for code, CERN-OHL-P 2.0 for hardware, CC BY 4.0 for documents and pictures.

For security problems, do **not** open an issue: see [SECURITY.md](SECURITY.md). This project follows the [Contributor Covenant](CODE_OF_CONDUCT.md).

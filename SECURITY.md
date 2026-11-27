# Security

Report vulnerabilities privately through [GitHub private vulnerability
reporting](https://github.com/intrinsic-labs/kramer-kindle/security/advisories/new).
Do not include credentials or device data in public issues.

Reports may cover the shared relay, the control endpoint on 127.0.0.1, SSH
setup, and deployment scripts. Include the affected commit, reproduction steps
using invented data, and the expected impact. Device helpers run with powerful
permissions; loopback binding does not replace careful input validation.

Pinned Bluetooth downloads, archive validation, ownership receipts, udev rules
and Upstart installation/removal are also in scope. The HID host controls input
hardware and stores pairing keys; backups must remain private. The upstream HID and mapper editor APIs bind to loopback ports 8321 and 8322.
Upstream manager helpers run with device privileges and are separate GPL software.

USB networking and VNC are in scope for installation-policy and exposure reports.
The inspected firmware contains job stubs but lacks their executables and enable
flags; this project neither installs nor enables them. Firmware VNC requests
unauthenticated access without a loopback restriction. Do not enable it as a
project access method. See [tool installation](docs/install.md#bluetooth-and-network-tools).

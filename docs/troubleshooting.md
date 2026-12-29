# Troubleshoot a Coldplate connection

If **Coldplate** is missing from **Add integration**, check the
[installation path](../README.md#install) and Home Assistant version.
Restart Home Assistant after installing the integration. For an existing
entry, check **Settings → System → Repairs** and the
[connection states](monitoring.md#connection-states).

## Network and privacy

Home Assistant opens an outbound IPv4 connection to the PC. Coldplate
uses the web page's port, usually `3184`. The page has a separate switch
and password. The demo uses its own key and port `3194`.

- Keep both systems on a trusted LAN. Limit the PC firewall rule to
  Home Assistant. Avoid router port forwarding and reverse proxies.
- Every IPv4 answer for the host must be private, loopback or link-local.
  Shared address space (`100.64.0.0/10`) and IPv6 are unsupported. The
  client uses a checked numeric address for each session and refuses
  redirects and proxies. Use an IPv4 address to avoid DNS queries.
- The [Coldplate API](https://github.com/sknowledge1/Coldplate/blob/main/docs/04_home-assistant.md)
  signs requests, replies and events over plain HTTP. Others on the
  network can read names, measurements and commands. They can also
  delay or block updates.
  Check remote access, notifications and data exports in Home Assistant
  separately.
- Pair over a trusted connection to Home Assistant. The key is stored
  in Home Assistant's configuration and backups and in Coldplate's
  `accounts.json`. Keep these private. If a key or pairing string was
  exposed, [replace the key](../SECURITY.md) immediately.

## Other pairing options

- **Manual entry** — Choose **Enter the address and key**. Supply the
  PC’s local IPv4 address or host name, port (default `3184`) and key.
- **Discovery** — Enable **Announce Coldplate on this network** on the PC
  and allow mDNS on UDP port 5353. Confirm the discovered address and
  enter the key in Home Assistant. The signed instance must match.
  Discovery is off by default and works only on the PC’s local network.
  If the address changes, use [Reconfigure](#address-or-key-changes).
- **Demo** — Run `coldplate --demo` to simulate an OCTO. Pair with its
  separate key on port `3194`. Close the demo and remove its entry when done.

## Pairing and repairs

| Symptom | What to check |
| --- | --- |
| Invalid pairing string or host | Copy a fresh string. For manual entry, omit the scheme, path and port from the host field. Enter the port (1024–65535) and 32-digit hexadecimal key separately. |
| Cannot connect or monitoring is off | Wake the PC, check the address and firewall, and enable **Remote → Home Assistant → Answer Home Assistant in this network**. |
| Non-local address | Enter the PC's LAN IPv4 address directly. Check all IPv4 answers if using a host name. |
| Network refused | Check the container, VM or VLAN settings below. |
| Cannot find the API | Check the port and confirm that the running Coldplate service supports API v1. |
| Key refused or response could not be verified | Confirm the PC and port, then use the current pairing details from that PC. |
| Busy or expired session | Try again shortly. Existing entries reconnect automatically. |
| Already configured | Open the existing entry and choose **Reconfigure**. |
| Identity changed | Check that the address still belongs to the same PC and that Coldplate has its original account file. Add a replacement instance separately. |

### Containers, VMs and VLANs

On a container bridge, loopback reaches the container itself. Use the
PC's LAN address. A VM behind NAT may have a separate firewall zone.
Check the zone or use a bridged adapter.

For a routed, trusted VLAN, you may need **Answer Home Assistant in other
private networks too**. This widens access to all private networks,
including some VPNs. Restrict access at the firewall first.

### A control is missing or a sensor stops sending

Check [permissions on the PC](monitoring.md#choose-what-home-assistant-can-change).
The selector only appears for manual profile choice. Automatic rules,
safe mode or an older service can leave you with read access only.
When **Unsafe control link** is on, open **Remote** on the PC to see
what needs changing. Repeated commands may be refused. Wait for a
fresh reading before trying again.

For a sensor binding, check its problem entity and **Repairs**. Check
the sensor's unit, range and time since the last report. Even a steady
temperature needs a fresh report. If the unit or destination changed,
remove the old binding and add a new one.

### Address or key changes

Reserve the PC's address or use a local name. After an address or port
change, open **Settings → Devices & services → Coldplate** and choose
**Reconfigure** on the existing entry. Leave **New key** blank to keep
the current key.

After **New Key** in Coldplate, enter the replacement key in
**Reconfigure**. Alternatively, paste a fresh pairing string when Home
Assistant asks you to authenticate again. Repeated key refusals must
persist for at least three minutes before the prompt appears.

## Remove Coldplate

Turn off **Answer Home Assistant in this network** on the PC. Remove the
Coldplate entry under **Settings → Devices & services** to remove its
devices and entities. Uninstall via Marketplace or delete the manually
installed `custom_components/coldplate/` folder. Restart Home Assistant
and close any firewall exception you no longer need.

## Report a problem

For a [public bug report](https://github.com/sknowledge1/Coldplate_HA/issues),
give the integration, Home Assistant and Coldplate versions, installation
method, steps to reproduce, expected and actual behaviour, and whether
you used the demo. Include the states of **Reachable** and **OCTO connected**
if relevant. The integration's diagnostics report counts, API version,
connection status and repair reason.

Review anything you share. Omit keys, pairing strings, account files,
identifiers, addresses and raw logs. Use the
[private reporting route](../SECURITY.md) for security problems.

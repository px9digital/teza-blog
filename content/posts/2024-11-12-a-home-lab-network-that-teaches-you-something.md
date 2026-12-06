---
title: A home lab network that teaches you something
date: 2024-11-12
tags: networking, homelab
---

You don't need expensive gear to learn networking. A second-hand managed switch and a router that allows custom firmware go a long way.

What I'd set up first:

- **VLANs:** separate networks for your own devices, IoT gadgets and guests. Then work out how to let only the traffic you want cross between them.
- **Your own DNS:** a small DNS server that blocks ads and gives your lab machines proper names.
- **A VPN back home:** so you can reach the lab from anywhere, and learn how tunnels and routing really work.
- **Packet captures:** run Wireshark when something breaks. Seeing the actual packets beats guessing every time.

Cloud networking is the same ideas with different names: subnets, route tables, security groups and VPN gateways. The home lab is where it clicks.
